


# ============ 分页响应 ============
from typing import List

from pydantic import BaseModel

from app.schemas.db_model import Agent, AgentPublic


class AgentListResponse(BaseModel):
    total: int
    items: List[Agent]