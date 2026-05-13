"""
Celery 应用配置
"""
from celery import Celery
from app.config import load_config
from app.utils import logger

config = load_config()

# 创建 Celery 应用
celery_app = Celery(
    "smart_tr",
    broker=config.REDIS_SERVER + ":" + str(config.REDIS_PORT) + "/0",
    backend=config.REDIS_SERVER + ":" + str(config.REDIS_PORT) + "/1",
    include=["app.service.celery_task"]
)

# Celery 配置
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 任务最长执行时间 30 分钟
    worker_prefetch_multiplier=1,  # 每次只取一个任务
)

def main():
    args = ['worker', '--loglevel=info',  '-P', 'solo'] 
    celery_app.worker_main(argv=args)

if __name__ == "__main__":
    main()
