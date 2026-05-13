from datetime import datetime, timezone
from enum import Enum
from functools import cache
import json
from typing import Any, Dict, List, Literal, Optional, Union
from sqlalchemy import DateTime, String, TypeDecorator
import uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import JSON, Column, SQLModel, Field, Relationship, Text
from pydantic import EmailStr


def get_datetime_utc() -> datetime:
    return datetime.now(timezone.utc)


class JSONEncodedStr(TypeDecorator):
    """将 Python 对象透明地存为数据库中的 String"""
    impl = String

    def process_bind_param(self, value, dialect):
        # 存入数据库前：如果是 list/dict，转为 json 字符串
        if value is not None:
            return json.dumps(value, ensure_ascii=False)
        return value

    def process_result_value(self, value, dialect):
        # 从数据库取出后：如果是 json 字符串，转回 Python 对象
        if value is not None:
            try:
                return json.loads(value)
            except (ValueError, TypeError):
                return value # 如果是普通字符串则原样返回
        return value
    

# **********************************************
# 用户表
# **********************************************
class UserBase(SQLModel):
    email: EmailStr = Field(unique=True, index=True, max_length=255)
    is_active: bool = True
    is_superuser: bool = False
    full_name: str | None = Field(default=None, max_length=255)


class UserCreate(UserBase):
    password: str = Field(min_length=8, max_length=128)


class UserRegister(SQLModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str | None = Field(default=None, max_length=255)


class UserUpdate(UserBase):
    email: EmailStr | None = Field(default=None, max_length=255)  # type: ignore
    password: str | None = Field(default=None, min_length=8, max_length=128)


class UserUpdateMe(SQLModel):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)


class UpdatePassword(SQLModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class User(UserBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    hashed_password: str
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    cons: list["Conversation"] = Relationship(back_populates="owner", cascade_delete=True)
    # agents: list["Agent"] = Relationship(back_populates="owner", cascade_delete=True)
    projects: list["Project"] = Relationship(back_populates="owner", cascade_delete=True)


class UserPublic(UserBase):
    id: uuid.UUID
    created_at: datetime | None = None


class UsersPublic(SQLModel):
    data: list[UserPublic]
    count: int


# **********************************************
# 会话表
# **********************************************
class ConversationBase(SQLModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)


class ConversationCreate(ConversationBase):
    pass


class ConversationPublic(ConversationBase):
    id: uuid.UUID
    created_at: datetime | None = None


class ConversationUpdate(ConversationBase):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    updated_at: datetime | None = None
    

class Conversation(ConversationBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    updated_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="cons")
    messages: list["Message"] = Relationship(back_populates="owner", cascade_delete=True)


# **********************************************
# 消息表
# **********************************************
class MessageBase(SQLModel):
    # 定义混合类型：可以是字符串，也可以是包含字符串或字典的列表
    # 在 PG 中这都会被存为 JSONB 格式
    content: Optional[Union[str, List[Any]]] = Field(
        default=None,
        sa_column=Column(JSONB)
    )
    sender: Literal['user', 'ai', 'tool_call', 'tool_back', 'func_back', 'system', 'summary', 'unknown'] = Field(default='unknown', sa_type=String)


class MessageCreate(MessageBase):
    is_summary: bool = Field(default=False)
    short_saved: bool = Field(default=True, description='本条message是否在short memory中')
    raw_data: str|None = Field(default=None, description='原始数据')
    message_id: str|None = Field(default=None, description='langchain BaseMessage 的 id')

class MessageUpdate(MessageBase):
    short_saved: bool = Field(default=False, description='本条message是否在short memory中')


class MessagePublic(MessageBase):
    id: uuid.UUID
    created_at: Optional[datetime]
    

class Message(MessageBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    raw_data: str|None = Field(default=None, description='原始数据')
    message_id: str|None = Field(default=None, description='langchain BaseMessage 的 id')
    is_summary: bool = Field(default=False)
    short_saved: bool = Field(default=True, description='本条message是否在short memory中')
    created_at: Optional[datetime] = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    owner_id: uuid.UUID = Field(
        foreign_key="conversation.id", nullable=False, ondelete="CASCADE"
    )
    owner: Optional[Conversation] = Relationship(back_populates='messages')


# **********************************************
# 注册验证表
# **********************************************
class Token(SQLModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(SQLModel):
    sub: str | None = None


# **********************************************
# Agent核心记忆表
# **********************************************
class AgentStatus(str, Enum):
    # --- 基础态 ---
    IDLE = "idle"               # 待命：随时可以接活
    WORK = "work"               # 工作中


class PermissionLevel(str, Enum):
    READ_ONLY = "read_only"
    STANDARD = "standard"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


class DialogueStyle(str, Enum):
    FORMAL = "formal"
    CASUAL = "casual"
    TECHNICAL = "technical"
    FRIENDLY = "friendly"
    CONCISE = "concise"


class AgentBase(SQLModel):
    name: str = Field(max_length=128, index=True, description="Agent名称")
    avatar_url: Optional[str] = Field( default=None,  max_length=512, description="Agent头像URL")
    description: Optional[str] = Field( default=None,  max_length=512, description="Agent描述")
    role: str = Field(default="ai assistant", max_length=64, description="角色职业，例如产品经理")
    expertise_domain: Optional[str] = Field(default=None, max_length=200, description="专业领域")
    dialogue_style: DialogueStyle = Field(default=DialogueStyle.FORMAL, description="对话风格")
    color: str
    emoji: str
    vibe: str = Field(description='氛围')


class AgentCreate(AgentBase):
    tools: Optional[str] = Field(default="[]", max_length=2000, description="支持的工具列表(JSON)")
    skills: Optional[str] = Field(default="[]", max_length=2000, description="支持的工具列表(JSON)")
    status: AgentStatus = Field(  default=AgentStatus.IDLE, description="Agent状态")
    model_name: str = Field(default="gpt-3.5-turbo", max_length=100, description="模型名称")
    api_endpoint: Optional[str] = Field(default=None, max_length=500, description="API端点")
    api_key: Optional[str] = Field(default=None, max_length=500, description="API密钥")
    max_context_length: int = Field(default=8192, description="最大上下文长度")
    temperature: float = Field(default=0.1, ge=0.0, le=2.0, description="温度参数")

    max_iterations: int = Field(default=40, ge=1, le=100, description="最大迭代次数")
    timeout_seconds: int = Field(default=300, ge=10, le=3600, description="超时时间(秒)")
    retry_count: int = Field(default=3, ge=0, le=10, description="重试次数")

    system_prompt: str = Field(max_length=50000, description="系统提示词")


class AgentPublic(AgentBase):
    id: uuid.UUID 
    created_at: datetime
    updated_at: datetime
    tools: Optional[str] = Field(default="[]", max_length=2000, description="支持的工具列表(JSON)")
    skills: Optional[str] = Field(default="[]", max_length=2000, description="支持的工具列表(JSON)")
    status: AgentStatus = Field(  default=AgentStatus.IDLE, description="Agent状态")
    model_name: str = Field(default="gpt-3.5-turbo", max_length=100, description="模型名称")
    max_context_length: int = Field(default=8192, description="最大上下文长度")
    temperature: float = Field(default=0.1, ge=0.0, le=2.0, description="温度参数")

    max_iterations: int = Field(default=40, ge=1, le=100, description="最大迭代次数")
    timeout_seconds: int = Field(default=300, ge=10, le=3600, description="超时时间(秒)")
    retry_count: int = Field(default=2, ge=0, le=10, description="重试次数")


class AgentUpdate(AgentCreate):
    updated_at: datetime | None = None


class Agent(AgentBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    updated_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    tools: Optional[str] = Field(default="[]", max_length=2000, description="支持的工具列表(JSON)")
    skills: Optional[str] = Field(default="[]", max_length=2000, description="支持的skill列表(JSON)")
    status: AgentStatus = Field(  default=AgentStatus.IDLE, description="Agent状态")
    system_prompt: str = Field(sa_column=Column(Text), max_length=50000, description="系统提示词")
    
    model_name: str = Field(default="gpt-3.5-turbo", max_length=100, description="模型名称")
    api_endpoint: Optional[str] = Field(default=None, max_length=500, description="API端点")
    api_key: Optional[str] = Field(default=None, max_length=500, description="API密钥")
    max_context_length: int = Field(default=8192, description="最大上下文长度")
    temperature: float = Field(default=0.1, ge=0.0, le=2.0, description="温度参数")
    trigger_tokens: int = Field(default=20480, description="触发自动总结")
    keep_tokens: int = Field(default=4096, description="不需要总结的保留部分")

    max_iterations: int = Field(default=40, ge=1, le=100, description="最大迭代次数")
    timeout_seconds: int = Field(default=300, ge=10, le=3600, description="超时时间(秒)")
    retry_count: int = Field(default=3, ge=0, le=10, description="重试次数")

    # owner_id: uuid.UUID = Field(
    #     foreign_key="user.id", nullable=False, ondelete="CASCADE"
    # )
    # owner: User | None = Relationship(back_populates="agents")


    def get_tools_list(self) -> List[str]:
        if self.tools:
            try:
                return json.loads(self.tools)
            except json.JSONDecodeError:
                return []
        return []
    
    def set_tools_list(self, tools: List[Any]):
        self.tools = json.dumps(tools, ensure_ascii=False)

    def get_skills_list(self) -> List[str]:
        if self.skills:
            try:
                return json.loads(self.skills)
            except json.JSONDecodeError:
                return []
        return []
    
    def set_skills_list(self, skills: List[Any]):
        self.skills = json.dumps(skills, ensure_ascii=False)


class ProjectBase(SQLModel):
    name: str = Field(max_length=128, index=True, description="项目名称")
    description: Optional[str] = Field( default=None,  max_length=512, description="项目描述")
    agents_info: Optional[str] = Field(default="[]", max_length=20000, description='项目中agent的信息列表(JSON) [{"agent_id": "xxx", "conversation_id": "yyy"}, ...]')


class ProjectCreate(ProjectBase):
    pass

class ProjectPublic(ProjectBase):
    id: uuid.UUID 
    created_at: datetime
    updated_at: datetime


class ProjectUpdate(ProjectBase):
    updated_at: datetime | None = None
    
class Project(ProjectBase, table=True):
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    created_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    updated_at: datetime | None = Field(
        default_factory=get_datetime_utc,
        sa_type=DateTime(timezone=True),  # type: ignore
    )
    owner_id: uuid.UUID = Field(
        foreign_key="user.id", nullable=False, ondelete="CASCADE"
    )
    owner: User | None = Relationship(back_populates="projects")

    def get_agents_info_list(self) -> List[Dict[str, Any]]:
        if self.agents_info:
            try:
                return json.loads(self.agents_info)
            except json.JSONDecodeError:
                return []
        return []
    
    def set_agents_info_list(self, agents_info: List[Dict[str, Any]]):
        self.agents_info = json.dumps(agents_info, ensure_ascii=False)