

from email.policy import default
from pathlib import Path
from typing import Any, List, Literal

from pydantic import BaseModel, Field

from app.config import LLMConfig, ProvidersConfig, load_config


class Personality(BaseModel):
    name: str
    role: Literal['analyze', 'backend', 'frontend', 'tester']
    description: str


class AgentConfig(BaseModel):
    providers: ProvidersConfig = Field(default = load_config().agent_config.providers)
    support_llms: List[LLMConfig] = Field(default=[])
    real_workspace: Path = Field(default=Path("~/.smarttr/workspace"))
    tools: List[str] = Field(default=[])
    sub_agent_tools: List[str] = Field(default=[])
    skills_path: Path = Field(default=Path("~/.smarttr/workspace/skills"))
    
