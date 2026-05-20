


import json
from pathlib import Path
import platform
from typing import Any, Dict, Literal, Optional
import uuid
from langchain_anthropic import ChatAnthropic
from langgraph.checkpoint.redis import AsyncRedisSaver
from pydantic import BaseModel
from app.agent.hook import comm_after_model, comm_before_model, dynamic_system_prompt
from app.agent.instance import CustomAgentContext, CustomAgentState
from app.agent.skill import load_skills_to_system_prompt
from app.agent.tools.file import AsyncFileToolkit
from app.agent.tools.memory import MemoryToolkit
from app.agent.tools.shell import ShellToolkit
from app.agent.tools.web import WebFetchToolkit, WebSearchToolkit
from app.api.routers import project
from app.config import load_config
from app.schemas.chat_model import TranslationInfo
from app.schemas.db_model import Agent, Conversation
from app.utils import logger
from app.infra.redis import redis_manager
from app.infra.postgres import AsyncSessionLocal
from app.memory import crud
from langchain.agents.middleware import ClearToolUsesEdit, ContextEditingMiddleware, FilesystemFileSearchMiddleware, LLMToolSelectorMiddleware, SummarizationMiddleware, TodoListMiddleware, ToolCallLimitMiddleware, ToolRetryMiddleware, after_model, before_model
from langgraph.store.postgres import AsyncPostgresStore, PostgresStore 
from langchain.agents import create_agent
from langchain_core.messages import AIMessageChunk, BaseMessage, FunctionMessage, HumanMessage, AIMessage, RemoveMessage, SystemMessage, ToolMessage, message_to_dict, messages_from_dict
from langchain_core.runnables import RunnableConfig


class BaseAgent:
    def __init__(self, name: str, user_id: uuid.UUID, project_name: str = "unknown_project", conversation_id: Optional[uuid.UUID] = None):
        self.name = name
        self.user_id = user_id
        self.agent_info: Optional[Agent] = None
        self.base_model = None
        self.select_tool_model = None
        self.summary_model = None
        self.agent = None
        self.checkpointer = None
        self.project_name = project_name
        self.conversation_id = conversation_id
    
    
    async def init(self, store: AsyncPostgresStore | PostgresStore, response_format: type[BaseModel] | None=None, extra_system_prompt: str='', dev_role: str='') -> bool:
        async with AsyncSessionLocal() as session:
             # 1. 构建模型
            agent = await crud.get_agent_by_name(session, self.user_id, self.name)
            if not agent:
               logger.error(f'not find this agent by name:{self.name}, please create it')
               return False
            conversation_in = crud.ConversationCreate(title=f'{self.project_name}-{self.name}')
            conversation = None
            if self.conversation_id is None or not isinstance(self.conversation_id, uuid.UUID) or not await crud.db_check_obj_exists(session=session, cls=Conversation, target_id=self.conversation_id):
                conversation = await crud.db_create_conversation(session=session, cons_create=conversation_in, owner_id=self.user_id)
                self.conversation_id = conversation.id
                print(f'create conversation_id: {self.conversation_id}')
        self.agent_info = agent
        print(f'agent_info: {self.agent_info}')
        kwrags = self.check_llm_params()
        self.base_model = ChatAnthropic(**kwrags)
        # 2. 构建短期记忆redis
        ttl_config = {
            "default_ttl": 60,        # 分钟
            "refresh_on_read": True   # 读取刷新 TTL
        }
        await redis_manager.connect()
        self.checkpointer = AsyncRedisSaver(
            redis_client=redis_manager.redis_pool,
            ttl=ttl_config,
        )
        await self.checkpointer.asetup()

        # 3. 文件搜索中间件的工作目录
        workspace_str = load_config().agent_config.llm_config.workspace
        workspace = Path(workspace_str).expanduser().resolve()
        if not workspace.exists():
            logger.info(f'root_path not exists.....')
            workspace.mkdir(parents=True, exist_ok=True)
        
        global_retry = ToolCallLimitMiddleware(
            run_limit=self.agent_info.max_iterations, 
            exit_behavior='error'
        )
        shell_retry = ToolRetryMiddleware(
            tools="shell",
            max_retries=2,
            on_failure="return_message"
        )
        
        # 4. 记载系统提示词
        workspace_path = str(Path(workspace_str).expanduser().resolve())
        skill_base_path = str(Path(workspace_str).expanduser().resolve() / 'skills')

        try:
            use_skills = json.loads(self.agent_info.skills)
        except Exception as e:
            logger.error(f'json loads failed. {e}')
            use_skills = []
        logger.info(f'use skills is {use_skills}')
        skills_basic = load_skills_to_system_prompt(base_path=skill_base_path, skills=use_skills)

        project_path = f'{workspace_path}/{self.project_name}'
        if dev_role == 'backend_dev':
            project_path = f'{workspace_path}/{self.project_name}/backend'
        elif dev_role == 'frontend_dev':
            project_path = f'{workspace_path}/{self.project_name}/frontend'

        base_system_prompt = f"""
---
name:{self.agent_info.name}
role:{self.agent_info.role}
description:{self.agent_info.description}
---

{extra_system_prompt}

{self.agent_info.system_prompt}

# Skills

The following skills extend your capabilities. To use a skill, read its SKILL.md file using the execute_shell or FilesystemFileSearchMiddleware.
Skills with available="false" need dependencies installed first - you can try installing them with apt/brew.

{skills_basic}
"""
        system = platform.system()
        if system == "Windows":
            platform_policy = """
# Platform Policy (Windows)
- You are running on Windows. Do not assume GNU tools like `grep`, `sed`, or `awk` exist.
- Prefer Windows-native commands or file tools when they are more reliable.
- If terminal output is garbled, retry with UTF-8 output enabled.
"""
        else:
            platform_policy = """
# Platform Policy (POSIX)
- You are running on a POSIX system. Prefer UTF-8 and standard shell tools.
- Use file tools when they are simpler or more reliable than shell commands.
"""
        base_system_prompt += platform_policy

        runtime = f"{'macOS' if system == 'Darwin' else system} {platform.machine()}, Python {platform.python_version()}"
        base_system_prompt += f"""
## Runtime
{runtime}

## Workspace
Your workspace is at: {workspace_path}
Your project path is at: {project_path}
1. **Custom skills**: {workspace_path}/skills/{{skill-name}}/SKILL.md
2. **限制**: 所有文件操作和shell命令都必须限制在 {workspace_path} 目录及其子目录下，禁止访问其他路径。

## 长期记忆管理规范 (Long-term Memory Protocol)
你具备将关键信息持久化到 PostgreSQL 的能力。

"""
        print(f'base_system_prompt: {base_system_prompt}')
        self.agent = create_agent(
            self.base_model, 
            system_prompt=base_system_prompt,
            tools=MemoryToolkit().get_tools() + ShellToolkit().get_tools() + AsyncFileToolkit().get_tools() + WebSearchToolkit().get_tools() + WebFetchToolkit().get_tools(),
            middleware=[
                # dynamic_system_prompt,
                comm_before_model,
                ContextEditingMiddleware(
                    edits=[
                        ClearToolUsesEdit(
                            trigger=int(load_config().agent_config.llm_config.trigger_summary_tokens * 0.3),
                            keep=3,
                            placeholder="[Tool output omitted for brevity]",
                            # exclude_tools='read_file'
                        ),
                    ],
                ),
                SummarizationMiddleware(
                    model=self.summary_model,
                    trigger=("tokens",load_config().agent_config.llm_config.trigger_summary_tokens),
                    keep= ("tokens", load_config().agent_config.llm_config.keep_summary_tokens),
                ),
                FilesystemFileSearchMiddleware(
                    root_path=str(workspace),
                    use_ripgrep=True,
                ),
                global_retry, 
                # shell_retry,
                TodoListMiddleware(),
                comm_after_model,
                # LLMToolSelectorMiddleware(
                #     model=self.select_tool_model,
                #     max_tools=8,
                #     always_include=["search_memory"],
                # ),
            ],
            store=store,
            context_schema=CustomAgentContext,
            checkpointer=self.checkpointer,
            state_schema=CustomAgentState,
            response_format={
                # "type": "json_object"
                "type": "object"
            }
            # response_format=response_format
        )
        print(f'agent initialized successfully, agent: {self.agent}, response_format: {response_format}')
        return True
    

    def check_llm_params(self) -> Dict:
        kwargs = {
            "model":self.agent_info.model_name,
            "temperature":self.agent_info.temperature,
            "max_tokens":self.agent_info.max_context_length,
            "base_url":self.agent_info.api_endpoint,
            "api_key":self.agent_info.api_key,
            'stream_usage':True,
            # 'response_format':{
            #     "type": "json_object"
            # },
            'extra_body': {
                "thinking": {
                    "type": "enabled"  # 开启深度思考模式
                }
            },
        }

        
        self.select_tool_model = ChatAnthropic(
            model=self.agent_info.model_name,
            temperature=1.0,
            base_url=self.agent_info.api_endpoint,
            api_key=self.agent_info.api_key,
            disable_streaming=True
        )
        self.select_tool_model.bind(response_format={"type": "json_object"})
        self.summary_model = ChatAnthropic(
            model='deepseek-v4-pro',
            base_url='https://api.deepseek.com/anthropic',
            api_key='sk-b4cec12f1e2b4923b5513110cd3bdbb9',
            extra_body={
                "thinking": {
                    "type": "enabled"  # 开启深度思考模式
                }
            },
        )
        return kwargs


    def get_text_content(self, response):
        
        content = response.content
        print(f'content is {content}')
        # 情况 A: content 是列表 [{think}, {text}]
        if isinstance(content, list):
            return "".join([block.get("text", "") for block in content if isinstance(block, dict) and block.get("type") == "text"])
        # 情况 B: content 直接是字符串
        return str(content)
    

    async def run(self, input: str, context: Optional[Dict[str, Any]] = None) -> str:
        if self.agent is None:
            raise Exception("Agent未初始化")
        if context is None or context.get("user_id") is None or context.get("project_id") is None:
            raise Exception("缺少必要参数，请在上下文中提供 user_id、project_id")
        user_id = context.get("user_id") or self.user_id
        project_id = context.get("project_id")
        agent_id = self.agent_info.id


        thread_id = str(user_id) + "_" + str(project_id) + "_" + str(agent_id) + "_" + str(self.conversation_id)
        logger.info(f'thread_id: {thread_id}')

        run_config = RunnableConfig(
            configurable={"thread_id": thread_id}
        )

        runtime_context = {
            'checkpointer': self.checkpointer,
            'user_id': user_id,
            'project_id': project_id,
            'agent_id': agent_id,
            'conversation_id': self.conversation_id,
        }

        try:
            response = await self.agent.ainvoke(
                {
                    "messages":[HumanMessage(content=input)]
                },
                context=runtime_context,
                config=run_config,
            )

            if response.get('structured_response', None) is not None:
                return response['structured_response']
            answer = response['messages'][-1]
            if isinstance(answer, AIMessage):
                return self.get_text_content(answer)

            return ""
        except Exception as e:
            logger.error(f'Agent运行出错: {e}')
            raise e
        
    
    async def chat(self, 
            question_info: TranslationInfo, 
            user_id: uuid.UUID,
            stream_mode: Literal['updates', 'messages']='updates',
            ):
        agent_id = self.agent_info.id
        thread_id = question_info.pre_fix + str(user_id) + "_" + str(agent_id) + "_"  + str(question_info.conversation_id) 
        logger.info(f'thread_id: {thread_id}')

        run_config = RunnableConfig(
            configurable={"thread_id": thread_id}
        )
        try:
            async for item in self.agent.astream(
                {
                    "messages":[HumanMessage(content=question_info.original_text)],
                },
                stream_mode=[stream_mode, 'custom'],
                context={
                    'expect_style': question_info.target_style,
                    'checkpointer': self.checkpointer,
                    'conversation_id': question_info.conversation_id,
                    'user_id': user_id,
                },
                config=run_config,
                version="v2", # v2 降级，防止Type is not msgpack serializable: Send
            ):
                # print(f'item is {item}, type is {type(item)}')
                
                event_type = item.get('type')
                if event_type == 'updates':
                    pass
                elif event_type == 'messages':
                    data = item.get("data")
                    if isinstance(data, tuple) and len(data) > 0:
                        chunk = data[0]
                        if isinstance(chunk, AIMessageChunk):
                            content = chunk.content
                            if isinstance(content, str):
                                yield content

                            elif isinstance(content, list):
                                for part in content:
                                    if isinstance(part, dict):
                                        text = part.get("text")
                                        if text:
                                            yield text

                            else:
                                yield ''
                        else:
                            logger.warning(f'chunk is not AIMessageChunk, check it.')
                elif event_type == 'custom':
                    custom_data = item.get("data")
                    print(f'custom_data: {custom_data}')
                    yield f"\n{custom_data}"
                yield ''
        except Exception as e:
            logger.error(f"Execution Error: {e}") # 这里会显示具体的错误信息，如 "Access Denied" 或 "File not found"
            raise e