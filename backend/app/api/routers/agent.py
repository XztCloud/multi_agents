
from datetime import datetime
from os import access
from typing import List, Optional
import uuid

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from sqlmodel import select
import yaml

from app.api.deps import AsyncSessionDep, CurrentUser
from app.memory import crud
from app.schemas.agent_model import AgentListResponse
from app.schemas.cons_model import MessagesResponse
from app.schemas.db_model import Agent, AgentCreate, AgentPublic


router = APIRouter(
    prefix="/agents",
    tags=["agents"],
    )


@router.get("", response_model=AgentListResponse, summary="获取Agent模板列表")
async def get_agents(
    session: AsyncSessionDep,
    current_user: CurrentUser,
    skip: int = Query(default=0, ge=0, description="跳过记录数"),
    limit: int = Query(default=20, ge=1, le=100, description="返回记录数"),
    name: Optional[str] = Query(None, description="按名称搜索"),
    status: Optional[str] = Query(None, description="按状态筛选"),
    role: Optional[str] = Query(default=None, description="按角色名称筛选"),
    sort_by: str = Query(default="created_at", description="排序字段"),
    sort_order: str = Query(default="desc", description="排序方向: asc/desc")
):
    print(f'get_agents')
    agents = await crud.list_agents(
        session=session, user_id=current_user.id, skip=skip, limit=limit,
        name=name, status=status,
        role=role, sort_by=sort_by, sort_order=sort_order
    )
    print(f'get_agents result is {agents}')
    return AgentListResponse(
        total=int(len(agents) / 20) + 1,
        items=agents
    )


@router.post("", response_model = AgentPublic, summary="创建Agent模板")
async def create_agent(
    agent_create: AgentCreate,
    session: AsyncSessionDep,
    current_user: CurrentUser
):
    print(f'create_agent: {agent_create.model_dump()}')
    if await crud.agent_exist(user_id="82f9f721-8a60-4173-943e-861f9f90a39c", session=session, name=agent_create.name):
         raise HTTPException(status_code=400, detail=f"模板名称 '{agent_create.name}' 已存在")
    

    new_agent = await crud.create_agent(session=session, agent_create=agent_create, user_id=current_user.id)
    return new_agent


# @router.post("sig")