import uuid
from langchain_core.messages import BaseMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from typing import Annotated, Any, Dict, List, Literal, Optional, TypedDict
from langchain_core.runnables import RunnableConfig
from langgraph.graph import add_messages
from pydantic import BaseModel, Field


CORE_MEMORY = "core_memory"
HISTORY_MEMORY = "history_memory"


class CustomAgentContext(TypedDict, total=False):
    user_id: str # 用户id
    checkpointer: Optional[BaseCheckpointSaver] = None
    expect_style: Optional[str] = None
    conversation_id: Optional[uuid.UUID] = None # 会话id 
    project_id: Optional[uuid.UUID] = None # 项目id
    agent_id: Optional[uuid.UUID] = None # agent id


class CustomAgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages] 
    once_usage: int


class ClarificationResult(BaseModel):
    need_human_intervention: bool = Field(default=False, description="是否需要用户回答需求相关问题")
    clarification_question: str = Field(default_factory=str, description="需要澄清的新问题")
    specs_path: str = Field(default='', description='生成的specs文档路径')
    plans_path: str = Field(default='', description='生成的plans文档路径')
    all_tasks: List[str] = Field(default_factory=list, description='plans文档中的任务列表')
    saved_qa: List[Dict[str, str]] = Field(default_factory=list, description="已保存的问答列表，包含用户的回答和对应的问题")


# 1. 定义你要求的返回格式
class AnalysisResult(BaseModel):
    # need_human_intervention: bool = Field(default=False, description="是否需要用户回答需求相关问题")
    # clarification_question: List[str] = Field(default_factory=list, description="需要澄清的问题列表")
    frontend_tasks: List[str] = Field(description="前端任务列表")
    backend_tasks: List[str] = Field(description="后端任务列表")
    # api_specs: Dict = Field(default_factory=dict, description="API 规范")
    priorities: Dict = Field(default_factory=dict, description="任务优先级")
    workload_estimates: Dict = Field(default_factory=dict, description="工作量预估")
    other_documents: Dict = Field(default_factory=dict, description="其他相关文档，分析过程中产生的文档")
    

class ArchitectResult(BaseModel):
    openapi_json: Dict = Field(default_factory=dict, description="根据需求分析结果设计的OpenAPI规范")
    architecture_design: str = Field(default='', description="系统架构设计方案，以md格式呈现")
    other_documents: Dict = Field(default_factory=dict, description="其他相关文档，分析过程中产生的文档")
    # detail_frontend_tasks: Dict[str, Any]= Field(default_factory=dict, description="前端任务列表，包含每个任务的详细信息，包含对应api接口设计等")
    # detail_backend_tasks: Dict[str, Any] = Field(default_factory=dict, description="后端任务列表，包含每个任务的详细信息，包含对应api接口设计，数据库设计等")


class CodeFile(BaseModel):
    path: str = Field(description='代码文件路径')
    content: str = Field(description='简述代码修改点')


class ApiChange(BaseModel):
    path: str = Field(description='API请求路径')
    method: str = Field(description='请求方法 POST、GET、DELETE、PATCH等')
    description: str = Field(description='简述修改点')


class SelfCheck(BaseModel):
    path: str = Field(description='测试用例路径')
    result: str = Field(description='测试结果，SUCCESS or Fail')
    

class QuestionInfo(BaseModel):
    question_type: str = Field(description='问题类型，例如：信息缺失(NEED_CLARIFICATION)、设计冲突(DESIGN_CONFLICT)、其他(OTHER)')
    content: str = Field(description='问题内容')


class BackendResult(BaseModel):
    pr_title: str = Field(description="PR标题")
    pr_description: str = Field(description="PR描述")
    api_changes: List[ApiChange] = Field(description="api修改点")
    files: List[CodeFile] = Field(description="代码变更设计，包含修改的文件路径和修改内容")
    self_check: List[SelfCheck] = Field(description="针对修改点的自测结果")
    questions: List[QuestionInfo] | None = Field(default=None, description='开发过程中的问题')
    other_documents: Dict = Field(default_factory=dict, description="其他相关文档，开发过程中产生的文档")
    
class TestBackendResult(BaseModel):
    test_backend_result: Literal["SUCCESS", "FAIL"] = Field(default='FAIL', description="测试结果")  
    test_backend_questions: List[str] | None = Field(default=None, description='测试发现的问题')


class AnalysisResult_(BaseModel):
    question: str = Field(default='', description='用户原始需求不充分，需要确认的问题')
    specs_path: str = Field(default='', description='生成的specs文档的路径')
    plans_path: str = Field(default='', description='生成的plans文档的路径')
    