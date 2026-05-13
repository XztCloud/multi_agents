from ipaddress import ip_address
from typing import Any
import uuid

from fastapi import APIRouter, HTTPException
from app.utils import logger
from app.api.deps import AsyncSessionDep, CurrentUser
from app.memory import crud
from app.schemas.cons_model import BaseResponse, ConversationsResponse, MessagesResponse
from app.schemas.db_model import ConversationCreate, ConversationPublic


router = APIRouter(
    prefix="/conversations",
    tags=["conversations"],
    )

@router.get("", response_model=ConversationsResponse)
async def get_coversations(offset: int, limit: int, session: AsyncSessionDep, current_user: CurrentUser):
    try:
        ret_tuple = await crud.db_get_conversations(
            session=session, 
            user_id=current_user.id,
            offset=offset,
            limit=limit
        )
    except BaseException as err:
        logger.error(f'occur err: {err}')
        raise HTTPException(
            status_code=401,
            detail=f"read db failed, {err}"
        )

    conversations, num = ret_tuple
    logger.info(f'get conversations num: {num}')
    return ConversationsResponse(status='success', conversations=conversations, message='success', num=num)


@router.post("", response_model=ConversationPublic)
async def create_conversation(conversation_in: ConversationCreate, session: AsyncSessionDep, current_user: CurrentUser) -> Any:
    # print(f'current_user: {current_user}, this type: {type(current_user)}')
    cons = await crud.db_create_conversation(session=session, cons_create=conversation_in, owner_id=current_user.id)
    # cons_pub = ConversationPublic.model_validate(cons, )
    print(f'cuns is {cons}')
    return cons


@router.delete("", response_model=BaseResponse)
async def delete_conversation(conversation_id: uuid.UUID, session: AsyncSessionDep, current_user: CurrentUser):
    del_completed = await crud.db_delete_conversation(session=session, id=conversation_id, user_id=current_user.id)
    if del_completed:
        return BaseResponse(status='success', message='')
    return BaseResponse(status='failed', message='delete failed.')

