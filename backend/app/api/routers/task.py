import asyncio
from datetime import datetime
import json
from math import e
from celery.result import AsyncResult
from pathlib import Path
from typing import AsyncGenerator, Dict

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel
from app.api.deps import AgentDep, CurrentUser
from app.schemas.chat_model import TranslationInfo, TranslationResponse
from app.service.celery_app import celery_app
from app.service.celery_task import ai_processing_task, batch_processing_task, long_running_task
from app.utils import logger
from app.infra.redis import async_redis_client

router = APIRouter(
    prefix="/task",
    tags=["task"],
    )


# ==================== 请求模型 ====================

class AITaskRequest(BaseModel):
    prompt: str
    max_steps: int = 5


class LongTaskRequest(BaseModel):
    task_name: str
    duration: int = 10


class BatchTaskRequest(BaseModel):
    items: list[str]


# ==================== SSE 工具 ====================

def format_sse(data: dict, event: str = "message") -> str:
    """格式化 SSE 消息"""
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


async def stream_task_progress(task_id: str, timeout: int = 300) -> AsyncGenerator[str, None]:
    """
    通过 Redis Pub/Sub 订阅任务进度，实时推送给客户端
    
    Args:
        task_id: Celery 任务 ID
        timeout: 超时时间（秒），防止无限等待
    """
    channel_name = f"task_progress:{task_id}"
    pubsub = async_redis_client.pubsub()
    await pubsub.subscribe(channel_name)
    
    start_time = asyncio.get_event_loop().time()
    completed = False
    
    try:
        # 先发送连接成功消息
        yield format_sse({
            "event": "connected",
            "task_id": task_id,
            "timestamp": datetime.now().isoformat()
        }, event="connected")
        
        while not completed:
            # 检查超时
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > timeout:
                yield format_sse({
                    "event": "timeout",
                    "message": f"任务超时（{timeout}秒）"
                }, event="error")
                break
            
            # 非阻塞获取消息
            message = await pubsub.get_message(timeout=0.1)
            # print(f'get message from pubsub is {message}')
            
            if message and message["type"] == "message":
                data = json.loads(message["data"])
                event_type = data.get("event", "message")
                
                yield format_sse(data, event=event_type)
                
                # 检查是否完成
                if event_type == "complete":
                    completed = True
            
            # 让出控制权，避免阻塞事件循环
            await asyncio.sleep(0.05)
            
            # 检查任务状态（防止错过完成消息）
            task_result = celery_app.AsyncResult(task_id)
            if task_result.ready() and not completed:
                # 任务已完成但没收到完成消息，补充发送
                yield format_sse({
                    "event": "complete",
                    "task_id": task_id,
                    "result": task_result.result
                }, event="complete")
                completed = True
    
    finally:
        pubsub.unsubscribe(channel_name)
        pubsub.close()



# ==================== API 端点 ====================

@router.get("/")
async def root():
    """返回演示页面"""
    html_file = Path(__file__).parent.parent.parent / "service" / "hybrid.html"
    print(f'html_file: {html_file}')
    if html_file.exists():
        return HTMLResponse(content=html_file.read_text(encoding="utf-8"))
    
    return {
        "message": "FastAPI + Celery + SSE 混合方案",
        "endpoints": {
            "POST /task/ai": "AI 处理任务（SSE 实时进度）",
            "POST /task/long": "长任务（SSE 实时进度）",
            "POST /task/batch": "批量处理任务（SSE 实时进度）",
            "GET /task/{task_id}/stream": "订阅任务进度（SSE）",
            "GET /task/{task_id}/status": "查询任务状态"
        }
    }


@router.post("/ai")
async def create_ai_task(request: AITaskRequest):
    """
    创建 AI 处理任务
    
    返回 task_id，客户端通过 SSE 订阅进度
    """
    print(f'receive /task/ai request:{request.model_dump()}')
    if request.max_steps <= 0 or request.max_steps > 20:
        raise HTTPException(status_code=400, detail="max_steps 必须在 1-20 之间")
    
    # 提交到 Celery
    task = ai_processing_task.delay(request.prompt, request.max_steps)
    
    return {
        "message": "任务已创建",
        "task_id": task.id,
        "stream_url": f"/task/{task.id}/stream",
        "status_url": f"/task/{task.id}/status"
    }


@router.post("/long")
async def create_long_task(request: LongTaskRequest):
    """
    创建长任务
    """
    if request.duration <= 0 or request.duration > 300:
        raise HTTPException(status_code=400, detail="duration 必须在 1-300 之间")
    
    task = long_running_task.delay(request.task_name, request.duration)
    
    return {
        "message": "任务已创建",
        "task_id": task.id,
        "stream_url": f"/task/{task.id}/stream"
    }


@router.post("/batch")
async def create_batch_task(request: BatchTaskRequest):
    """
    创建批量处理任务
    """
    if not request.items or len(request.items) > 100:
        raise HTTPException(status_code=400, detail="items 数量必须在 1-100 之间")
    
    task = batch_processing_task.delay(request.items)
    
    return {
        "message": "批量任务已创建",
        "task_id": task.id,
        "total_items": len(request.items),
        "stream_url": f"/task/{task.id}/stream"
    }


@router.get("/{task_id}/stream")
async def stream_task(task_id: str):
    """
    SSE 流式订阅任务进度
    
    客户端示例:
    ```javascript
    const eventSource = new EventSource('/task/xxx/stream');
    eventSource.addEventListener('progress', (e) => {
        console.log('进度:', JSON.parse(e.data));
    });
    eventSource.addEventListener('complete', (e) => {
        console.log('完成:', JSON.parse(e.data));
        eventSource.close();
    });
    ```
    """
    # 验证任务是否存在
    task_result = celery_app.AsyncResult(task_id)
    
    if task_result.state == "PENDING" and not task_result.ready():
        # 任务可能还没开始，先检查是否存在
        pass
    
    return StreamingResponse(
        stream_task_progress(task_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/{task_id}/status")
async def get_task_status(task_id: str):
    """
    查询任务状态（轮询方式）
    """
    task_result = celery_app.AsyncResult(task_id)
    
    result = {
        "task_id": task_id,
        "status": task_result.state,
        "ready": task_result.ready(),
    }
    
    if task_result.ready():
        if task_result.successful():
            result["result"] = task_result.result
        else:
            result["error"] = str(task_result.result)
    
    return result


@router.delete("/{task_id}")
async def revoke_task(task_id: str):
    """
    撤销任务
    """
    task_result = celery_app.AsyncResult(task_id)
    
    if task_result.ready():
        raise HTTPException(status_code=400, detail="任务已完成，无法撤销")
    
    task_result.revoke(terminate=True)
    
    # 通知客户端任务已撤销
    await async_redis_client.publish(f"task_progress:{task_id}", json.dumps({
        "event": "revoked",
        "message": "任务已被撤销"
    }, ensure_ascii=False))
    
    return {"message": "任务已撤销", "task_id": task_id}

