import redis.asyncio as async_redis
import redis as redis
from app.config import load_config


config = load_config()
class RedisManager:
    def __init__(self):
        self.redis_pool: async_redis.Redis = None

    async def connect(self):
        print(f'REDIS_SERVER is {config.REDIS_SERVER}')
        # 创建连接池
        self.redis_pool = async_redis.from_url(
            config.REDIS_SERVER, 
            port=config.REDIS_PORT, 
            decode_responses=False ,    # 保持二进制存储（LangGraph 要求）
            max_connections=config.REDIS_MAX_CONN,
            socket_timeout=5,        # 连接超时时间
            )
    
    async def disconnnect(self):
        if self.redis_pool:
            await self.redis_pool.close()

redis_manager = RedisManager()


# Redis 客户端（用于 Pub/Sub 发布进度）
async_redis_client = async_redis.Redis(
    host='127.0.0.1',
    port=int(config.REDIS_PORT),
    decode_responses=True
)


sync_redis_client = redis.Redis(
    host='127.0.0.1',
    port=int(config.REDIS_PORT),
    decode_responses=True
)