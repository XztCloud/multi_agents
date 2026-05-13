from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.ext.asyncio import async_sessionmaker
from app.config import load_config

engine = create_engine(str(load_config().SQLALCHEMY_DATABASE_URI))

async_engine = create_async_engine(
    str(load_config().SQLALCHEMY_DATABASE_ASYNC_URI),   # 手动转字符串
    pool_pre_ping=True)


# """postgres 的异步连接形式，并发情况下尽量使用它"""
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    expire_on_commit=False,
)