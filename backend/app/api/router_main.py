from fastapi import APIRouter
from app.api.routers import agent, chat, login, messages, task, user
from app.api.routers import conversations


api_router = APIRouter()
api_router.include_router(chat.router)
api_router.include_router(conversations.router)
api_router.include_router(user.router)
api_router.include_router(login.router)
api_router.include_router(messages.router)
api_router.include_router(task.router)
api_router.include_router(agent.router)
