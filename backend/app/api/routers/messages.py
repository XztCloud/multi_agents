from datetime import datetime
from typing import Optional
import uuid
from fastapi import APIRouter
from app.api.deps import AsyncSessionDep, CurrentUser
from app.memory import crud
from app.schemas.cons_model import MessagesResponse


router = APIRouter(
    prefix="/messages",
    tags=["messages"],
    )


@router.get("", response_model=MessagesResponse)
async def get_messages(cons_id: uuid.UUID, limit: int, session: AsyncSessionDep, current_user: CurrentUser, last_created_time: Optional[datetime]=None):
    
    messages = await crud.db_get_messages_new(session, cons_id, limit, last_created_time)
    # print(f'\n cons_id:{cons_id} \nmessages: {messages}')
    if messages is None:
        messages=[]
    return MessagesResponse(status='success', message='', messages=messages)

    # 1. 获取定义的字典
    extra = MessagesResponse.model_config.get("json_schema_extra")
    print(f'response data: {extra["example"]}')
    return extra["example"]


@router.post("")
async def create_message(cons_id: uuid.UUID, current_user: CurrentUser):
    pass