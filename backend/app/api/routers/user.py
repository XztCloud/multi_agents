from typing import Any

from fastapi import APIRouter, HTTPException
from app.memory import crud 
from app.api.deps import AsyncSessionDep
from app.schemas.db_model import UserCreate, UserPublic


router = APIRouter(prefix="/users", tags=["users"])

@router.post("", response_model=UserPublic)
async def create_user(*, session: AsyncSessionDep, user_in: UserCreate) -> Any:
    user = await crud.get_user_by_email(session=session, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this email already exists in the system."
        )
    user = await crud.db_create_user(session=session, user_create=user_in)
    # TODO: email 验证
    return user