from collections.abc import Generator, AsyncGenerator
from typing import Annotated
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
import jwt
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Session
from app.api.security import ALGORITHM
from app.config import load_config
from app.infra.postgres import AsyncSessionLocal, engine
from app.infra.postgres import async_engine
from app.agent.smart_agent import SmartAgent
from app.infra.redis import redis_manager
import redis.asyncio as redis
from jwt.exceptions import InvalidTokenError
from app.schemas.db_model import TokenPayload, User


def get_db() -> Generator[Session, None, None]:
    """
    每次调用生成一个Session对象，不接受入参（None），也不返回最终值（None）
    每次调用生成一个数据库会话，并在使用后自动关闭
    """
    with Session(engine) as session:
        yield session

# """postgres 的异步连接形式，并发情况下尽量使用它"""
# AsyncSessionLocal = async_sessionmaker(
#     bind=async_engine,
#     expire_on_commit=False,
# )


async def async_get_db() -> AsyncGenerator[AsyncSession, None, None]:
    '''注意agent的hook不可以直接调用该函数'''
    async with AsyncSessionLocal() as session:
        yield session


def get_agent(request: Request) -> SmartAgent:
    return request.app.state.agent


# fastAPI接口使用
async def get_redis(request: Request) ->redis.Redis:
    return request.app.state.redis


# 后台耗时任务使用
async def get_redis_back(): 
    return redis_manager.redis_pool


AsyncSessionDep = Annotated[AsyncSession , Depends(async_get_db)]
SessionDep = Annotated[Session, Depends(get_db)]
AgentDep = Annotated[SmartAgent, Depends(get_agent)]
RedisDep = Annotated[redis.Redis, Depends(get_redis)]

reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"{load_config().API_V1_STR}/login/access-token"
)

TokenDep = Annotated[str, Depends(reusable_oauth2)]

async def get_current_user(session: AsyncSessionDep, token: TokenDep) -> User:
    try:
        payload = jwt.decode(
            token, load_config().SECRET_KEY, algorithms=[ALGORITHM]
        )
        token_data = TokenPayload(**payload)
    except (InvalidTokenError, ValidationError):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Could not validate credentials",
        )
    user = await session.get(User, token_data.sub)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]