import json
from math import e

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from app.api.deps import AgentDep, CurrentUser
from app.schemas.chat_model import TranslationInfo, TranslationResponse
from app.utils import logger

router = APIRouter(
    prefix="/chat",
    tags=["chat"],
    )


@router.post("", response_model=TranslationResponse)
async def chat(question_info: TranslationInfo, smart_agent: AgentDep, current_user: CurrentUser):
    logger.info(f'create_translation params: {question_info.model_dump()}')
    
    async def generate():
        # 假设 agent.astream 返回的是 LangGraph 的 chunk (dict)
        try:
            async for chunk in smart_agent.chat(
                question_info=question_info, 
                user_id=current_user.id,
                stream_mode='messages'):
                yield chunk
        except Exception as e:
            logger.exception("Error in create_translation:") 
            yield json.dumps({"error": str(e)})  # 返回错误信息给前端
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )
    


