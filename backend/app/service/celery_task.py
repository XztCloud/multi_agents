"""
Celery 任务定义 - 支持 SSE 实时进度推送
"""
import time
import json
import random
from app.service.celery_app import celery_app
from app.infra.redis import sync_redis_client
# from app.service.langgraph import workflow


def publish_progress(task_id: str, data: dict):
    """
    通过 Redis Pub/Sub 发布任务进度
    """
    channel = f"task_progress:{task_id}"
    result = sync_redis_client.publish(channel, json.dumps(data, ensure_ascii=False))
    print(f"DEBUG: publish result is {result}, type: {type(result)}")


@celery_app.task(bind=True)
def ai_processing_task(self, prompt: str, max_steps: int = 5):
    """
    AI 处理任务（带实时进度推送）
    """
    task_id = self.request.id
    
    # 定义处理步骤
    steps = [
        {"step": "analyzing", "message": "正在分析提示词语义..."},
        {"step": "planning", "message": "正在规划处理流程..."},
        {"step": "embedding", "message": "正在生成文本向量..."},
        {"step": "generating", "message": "正在生成回复内容..."},
        {"step": "optimizing", "message": "正在优化输出结果..."},
    ]
    print(f'service get ai_processing_task, prompt: {prompt}  max_steps: {max_steps}')
    
    
    try:
        from app.service.langgraph import workflow
        developmentWorkflow = workflow.DevelopmentWorkflow()
        result = developmentWorkflow.run('写一个登录页面')

        print(f'development result: {result}')
    except Exception as e:
        print(f'error: {e}')



    # 1. 发送任务开始事件
    publish_progress(task_id, {
        "event": "start",
        "prompt": prompt,
        "total_steps": min(max_steps, len(steps)),
        "task_id": task_id
    })
    
    time.sleep(0.3)
    
    results = []
    
    # 2. 逐步处理
    for i, step in enumerate(steps[:max_steps]):
        # 模拟处理耗时
        processing_time = random.uniform(1.0, 3.0)
        
        # 发送步骤开始
        publish_progress(task_id, {
            "event": "progress",
            "step": i + 1,
            "total": min(max_steps, len(steps)),
            "phase": step["step"],
            "message": step["message"],
            "progress": int((i + 1) / min(max_steps, len(steps)) * 100)
        })
        
        # 模拟实际处理
        time.sleep(processing_time)
        
        # 模拟生成的内容
        content = f"[{step['step']}] 已完成: {step['message'].replace('正在', '')}"
        results.append(content)
        
        # 发送步骤完成
        publish_progress(task_id, {
            "event": "content",
            "step": i + 1,
            "phase": step["step"],
            "content": content
        })
        
        time.sleep(0.2)
    
    # 3. 发送完成事件
    final_result = {
        "event": "complete",
        "task_id": task_id,
        "result": f"AI 处理完成！共执行 {min(max_steps, len(steps))} 个步骤。",
        "details": results,
        "metadata": {
            "prompt": prompt,
            "model": "demo-model-v1",
            "tokens": random.randint(200, 800),
            "duration": f"{random.uniform(3.0, 8.0):.2f}s"
        }
    }
    
    publish_progress(task_id, final_result)
    
    
    


    return final_result


@celery_app.task(bind=True)
def long_running_task(self, task_name: str, duration: int):
    """
    长任务（逐秒报告进度）
    """
    task_id = self.request.id
    
    # 发送开始
    publish_progress(task_id, {
        "event": "start",
        "task_name": task_name,
        "duration": duration
    })
    
    # 逐秒报告
    for i in range(duration):
        time.sleep(1)
        
        progress = int((i + 1) / duration * 100)
        detail = f"处理中: 第 {i+1}/{duration} 秒"
        
        publish_progress(task_id, {
            "event": "progress",
            "current": i + 1,
            "total": duration,
            "progress": progress,
            "detail": detail
        })
    
    # 发送完成
    publish_progress(task_id, {
        "event": "complete",
        "task_name": task_name,
        "result": f"任务 '{task_name}' 完成，耗时 {duration} 秒"
    })
    
    return {"status": "success", "duration": duration}


@celery_app.task(bind=True)
def batch_processing_task(self, items: list):
    """
    批量处理任务
    """
    task_id = self.request.id
    total = len(items)
    
    publish_progress(task_id, {
        "event": "start",
        "total_items": total
    })
    
    results = []
    for i, item in enumerate(items):
        # 模拟处理
        time.sleep(random.uniform(0.5, 1.5))
        
        result = f"已处理: {item}"
        results.append(result)
        
        publish_progress(task_id, {
            "event": "progress",
            "current": i + 1,
            "total": total,
            "progress": int((i + 1) / total * 100),
            "item": item,
            "result": result
        })
    
    publish_progress(task_id, {
        "event": "complete",
        "total": total,
        "results": results
    })
    
    return {"processed": total, "results": results}