import asyncio
from contextlib import asynccontextmanager
import logging
import logging.config
from math import log
import os
import selectors
import sys
from ascii_colors import ASCIIColors
from dotenv import load_dotenv
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import uvicorn
from app.agent.smart_agent import SmartAgent, get_preventions
from app.api.__init__ import __api_version__
from fastapi import FastAPI, Request
from starlette.middleware.cors import CORSMiddleware
from app.api.router_main import api_router
from app.config import Config, load_config
from app.infra import postgres
from app.infra.redis import redis_manager
from app.service.celery_app import celery_app
from app.utils import (
    DEFAULT_LOG_BACKUP_COUNT, 
    DEFAULT_LOG_FILENAME, 
    DEFAULT_LOG_MAX_BYTES, 
    check_env_file, 
    get_env_value, 
    logger,
    show_startup_message,
)
from langgraph.store.postgres import AsyncPostgresStore, PostgresStore 
from langchain_community.embeddings import DashScopeEmbeddings


def configure_logging(log_enabled: bool):
    for logger_name in ["uvicorn", "uvicorn.access", "uvicorn.error", "sqlalchemy", "smarttr"]:
        logger = logging.getLogger(logger_name)
        logger.setLevel(logging.DEBUG if log_enabled else logging.CRITICAL)

    log_dir = load_config().LOG_DIR
    log_file_path = os.path.abspath(os.path.join(log_dir, DEFAULT_LOG_FILENAME))
    sql_log_path = os.path.abspath(os.path.join(log_dir, "sql.log"))

    os.makedirs(log_dir, exist_ok=True)
    log_max_bytes = get_env_value("LOG_MAX_BYTES", DEFAULT_LOG_MAX_BYTES, int)
    log_backup_count = get_env_value("LOG_BACKUP_COUNT", DEFAULT_LOG_BACKUP_COUNT, int)

    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(levelname)s: %(message)s",
                },
                "detailed": {
                    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                },
            },
            "handlers": {
                "console": {
                    "formatter": "default",
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stderr",
                },
                "file": {
                    "formatter": "detailed",
                    "class": "logging.handlers.RotatingFileHandler",
                    "filename": log_file_path,
                    "maxBytes": log_max_bytes,
                    "backupCount": log_backup_count,
                    "encoding": "utf-8",
                },
                "file_sql": {
                    "formatter": "detailed",
                    "class": "logging.handlers.RotatingFileHandler",
                    "filename": sql_log_path,
                    "maxBytes": log_max_bytes,
                    "backupCount": log_backup_count,
                    "encoding": "utf-8",
                },
            },
            "loggers": {
                # Configure all uvicorn related loggers
                "uvicorn": {
                    "handlers": ["console", "file"],
                    "level": "INFO",
                    "propagate": False,
                },
                "sqlalchemy": {
                    "handlers": ["console", "file_sql"],
                    "level": "INFO",
                    "propagate": False,
                },
                "smarttr": {
                    "handlers": ["console", "file"],
                    "level": "INFO",
                    "propagate": False,
                },
            }
        }
    )


def init():
    # 创建配置文件
    load_config(reload=True)
    # 创建memory md文件
    pass


async def create_db(store_uri: str) -> AsyncPostgresStore:
    embed = DashScopeEmbeddings(
        model="text-embedding-v4",
        dashscope_api_key="sk-e4fd134777684340b5d1602b46408171",
    )
    if sys.platform == 'win32':
        store_manager = PostgresStore.from_conn_string(
            store_uri,
            index={
                "dims": 1024,        # 向量维度
                "embed": embed,      # 你的 embedding 模型
                "fields": ["$"]      # 对整个内容生成向量（默认即可）
            }
        )
        store = store_manager.__enter__()
        # 长期记忆
        store.setup()
        logger.info("store Running in Windows (Sync Mode)")
        return store, store_manager
    
    else:
        store_manager  = AsyncPostgresStore.from_conn_string(store_uri)
        store = await store_manager.__aenter__()
        # 长期记忆
        await store.setup()
        # await store.keys()
        logger.info("Running in Linux (Async Mode)")
        return store, store_manager


async def clear_db(store_manager):
    if sys.platform == 'win32':
        store_manager.__exit__(None, None, None)
    else:
        await store_manager.__aexit__(None, None, None) # 手动关闭
    


def create_app(config: Config) -> FastAPI:
    
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        """管理 fastAPI 开始和结束 生命周期"""

        # 长期记忆保存地址
        _config = load_config()
        store_uri = f"postgresql://{_config.POSTGRES_USER}:{_config.POSTGRES_PASSWORD}@{_config.POSTGRES_SERVER}:{_config.POSTGRES_PORT}/{_config.POSTGRES_DB}?sslmode=disable"
        store_manager = None
        try:
            # TODO: 需要初始化的资源和处理函数，多进程会自动fork
            store, store_manager = await create_db(store_uri)
            app.state.store = store

            await redis_manager.connect()
            app.state.redis = redis_manager

            agent = SmartAgent()
            await agent.init(app.state.store)
            app.state.agent = agent
            

            ASCIIColors.green("\nServer is ready to accept connections! 🚀\n")
            logger.info('Server is ready to accept connections!')

            yield
        
        finally:
            # TODO: 清理初始化的资源
            if redis_manager:
                await redis_manager.disconnnect()
            if store_manager:
                await clear_db(store_manager)
            logger.info('Server stop!')

    app_kwargs = {
        'title': config.PROJECT_NAME,
        'version': __api_version__,
        'lifespan': lifespan,
        'openapi_url': f'{config.API_V1_STR}/openapi.json',
        'root_path': '/app/v1/task'
    }

    app = FastAPI(**app_kwargs)

    if config.all_cors:
        app.add_middleware(
        CORSMiddleware,
        allow_origins=config.all_cors,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
        
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        # Check if this is a request to /query/data endpoint
        if request.url.path.endswith("/query/data"):
            # Extract error details
            error_details = []
            for error in exc.errors():
                field_path = " -> ".join(str(loc) for loc in error["loc"])
                error_details.append(f"{field_path}: {error['msg']}")

            error_message = "; ".join(error_details)

            # Return in the expected format for /query/data
            return JSONResponse(
                status_code=400,
                content={
                    "status": "failure",
                    "message": f"Validation error: {error_message}",
                    "data": {},
                    "metadata": {},
                },
            )
        else:
            logger.info(f"Validation error on {request.url.path}: {exc.errors()}")
            # For other endpoints, return the default FastAPI validation error
            return JSONResponse(status_code=422, content={"detail": exc.errors()})

    app.include_router(api_router, prefix=config.API_V1_STR)
    return app


# def make_selector_loop():
#     # 强制创建一个使用 Selector 的事件循环
#     selector = selectors.SelectSelector()
#     return asyncio.SelectorEventLoop(selector)


def main():
    # 初始化配置
    config = load_config()
    # 检查环境文件
    if not check_env_file():
        sys.exit(1)
    # 配置日志
    configure_logging(config.LOG_ENABLED)
    logger.setLevel(config.LOG_LEVEL)
    if config.LOG_ENABLED:
        logger.disabled = False
    else:
        logger.disabled = True
    logger.info("Logging is configured. Starting the server...")
    # 显示启动信息
    show_startup_message(config)

    app = create_app(config)
    uvicorn_config = {
        "app": app,  # Pass application instance directly instead of string path
        "host": config.HOST,
        "port": config.PORT,
        "log_config": None,
    }
    logger.info(f'uvicorn_config: {uvicorn_config}')
    uvicorn.run(**uvicorn_config)


def multi_agent():
    from app.service import celery_task
    args = ['worker', '--loglevel=info',  '-P', 'solo'] 
    celery_app.worker_main(argv=args)
    
    # main()


def test():
    load_config()
    result = get_preventions(r'C:\Users\XztCloud\.smarttr\workspace\agent.md', n=10, k=2)
    print(f'result: {result}')
    

if __name__ == "__main__":
    main()