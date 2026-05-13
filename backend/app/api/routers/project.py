from pathlib import Path
from typing import AsyncGenerator, Dict

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel
from app.api.deps import AgentDep, AsyncSessionDep, CurrentUser, SessionDep
from app.schemas.chat_model import TranslationInfo, TranslationResponse
from app.schemas.db_model import ProjectCreate
from app.service.celery_task import ai_processing_task, batch_processing_task, long_running_task
from app.utils import logger
from app.infra.redis import async_redis_client

router = APIRouter(
    prefix="/task",
    tags=["task"],
    )

@router.post("", response_model=TranslationResponse)
async def create_project(current_user: CurrentUser, session: AsyncSessionDep, project_in: ProjectCreate):
    pass