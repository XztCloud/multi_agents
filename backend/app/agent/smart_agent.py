from ast import Dict
import asyncio
from datetime import datetime
from functools import lru_cache
import json
from math import exp
from operator import is_
import os
from pathlib import Path
from re import escape
import platform
import re
import sys
from textwrap import wrap
import traceback
from typing import Annotated, Any, List, Literal, Optional, TypedDict
import uuid
from langchain.agents import AgentState, create_agent 
from langchain_anthropic import ChatAnthropic
from langchain.agents.middleware import (
    AgentMiddleware,
    ClearToolUsesEdit,
    ContextEditingMiddleware,
    FilesystemFileSearchMiddleware,
    HostExecutionPolicy,
    LLMToolSelectorMiddleware,
    ShellToolMiddleware,
    TodoListMiddleware,
    ToolCallLimitMiddleware,
    ToolRetryMiddleware, 
    after_model, 
    before_model, 
    after_agent,
    dynamic_prompt,
    wrap_model_call, 
    ModelRequest, 
    ModelResponse,
    SummarizationMiddleware)
from langchain.tools import tool
from sqlmodel import Session

from app.agent.instance import CORE_MEMORY, CustomAgentContext, CustomAgentState
from app.agent.skill import load_skills_to_system_prompt
from app.agent.tools.file import AsyncFileToolkit
from app.agent.tools.memory import MemoryToolkit
from app.agent.tools.shell import ShellToolkit
from app.agent.tools.web import WebFetchToolkit, WebSearchToolkit
from app.config import ProviderConfig, load_config
from app.schemas.chat_model import TranslationInfo
from app.schemas.db_model import Message, MessageCreate
from app.utils import logger
from app.infra.redis import redis_manager
from langgraph.checkpoint.redis import AsyncRedisSaver, RedisSaver
from langchain_core.messages import AIMessageChunk, BaseMessage, FunctionMessage, HumanMessage, AIMessage, RemoveMessage, SystemMessage, ToolMessage, message_to_dict, messages_from_dict
from langgraph.runtime import Runtime
from langgraph.graph.message import REMOVE_ALL_MESSAGES
from langchain_core.runnables import RunnableConfig
from langgraph.graph.message import add_messages # 必须导入这个
from langgraph.checkpoint.memory import InMemorySaver
from app.infra.postgres import AsyncSessionLocal, async_engine
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.store.postgres import AsyncPostgresStore, PostgresStore 


global_memory_tools = MemoryToolkit().get_tools()
global_file_tools = AsyncFileToolkit().get_tools()
global_shell_tools = ShellToolkit().get_tools()
global_web_tools = WebSearchToolkit().get_tools() + WebFetchToolkit().get_tools()
global_old_summary = None # 用于保存上一次的摘要内容，避免重复保存同一内容到数据库

# global_usage_tokens = 0

class MySummarizationMiddleware(SummarizationMiddleware):

    async def __call__(self, state, handler):
        before_len = len(state["messages"])
        result = await super().__call__(state, handler)
        after_len = len(state["messages"])
        logger.info(f'before msgs len: {before_len}, after msgs len: {after_len}')
        return result


def get_preventions(file_path: str = "agent.md", 
                   n: Optional[int] = None, 
                   k: Optional[int] = None) -> List[str]:
    """
    获取避免方法列表
    
    Args:
        file_path: agent.md 文件路径
        n: 返回的记录数量，None 表示不限制数量
        k: 严重程度阈值（1=低, 2=中, 3=高），None 表示不限制严重程度
        
    Returns:
        List[str]: 避免方法字符串列表
        
    Raises:
        ValueError: 当 n 和 k 都为 None 时
    """
    if n is None and k is None:
        raise ValueError("n 和 k 不能同时为 None")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 匹配记录的正则表达式
    record_pattern = r'## (\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2}) ([高中低]) (.+?)\n\n(.*?)\n\n---'
    
    # 解析所有记录
    records = []
    for match in re.finditer(record_pattern, content, re.DOTALL):
        date_str, time_str, severity, problem_type, record_content = match.groups()
        
        # 解析时间戳
        try:
            timestamp = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
        except ValueError:
            timestamp = datetime.now()
        
        # 严重等级数值映射
        severity_map = {"高": 3, "中": 2, "低": 1}
        severity_level = severity_map.get(severity, 0)
        
        # 提取避免方法
        prevention_match = re.search(r'\*\*避免方法\*\*[：:]?\s*(.+?)(?=\n\n|\n\*\*|\n---|$)', 
                                    record_content, re.DOTALL)
        prevention = prevention_match.group(1).strip() if prevention_match else ""
        
        records.append({
            "timestamp": timestamp,
            "severity_level": severity_level,
            "prevention": prevention
        })
    
    # 按时间倒序排列（最近的在前）
    records.sort(key=lambda x: x["timestamp"], reverse=True)
    
    # 过滤记录
    filtered_records = []
    for record in records:
        # 检查严重程度条件
        if k is not None and record["severity_level"] < k:
            continue
        
        filtered_records.append(record)
        
        # 检查数量条件
        if n is not None and len(filtered_records) >= n:
            break
    
    # 提取避免方法
    preventions = [record["prevention"] for record in filtered_records if record["prevention"]]
    return preventions


@dynamic_prompt
async def _dynamic_system_prompt(request: ModelRequest) -> str:
    """Generate system prompt based on user role."""
    # 1. 基础角色设定
    base_prompt = """\n# Role & Persona (静态设定)
- **Name**: 旺财
- **Role**: 资深AI助手 & 编程专家
- **Tone**: 专业、冷静但富有同理心。说话友好。
- **Core Knowledge**: 擅长Python、TypeScript开发、项目管理及逻辑拆解。"""
    
    # 2. 获取用户信息，放入系统提示词
    context = getattr(request.runtime, "context", None) or None
    user_id = context.get("user_id", None)
    if user_id is not None:
        search_results = await MemoryToolkit.search_value(request.runtime.store, (str(user_id), CORE_MEMORY), query='user', filter={'category': 'bio'})
        base_prompt += f"\n# User info\n"
        base_prompt += "\n".join([f"{item.value}" for item in search_results])

    # 3. 添加 skill description 和 长期记忆管理规范
    workspace_str = load_config().agent_config.llm_config.workspace
    workspace_path = str(Path(workspace_str).expanduser().resolve())
    skill_base_path = str(Path(workspace_str).expanduser().resolve() / 'skills')
    agent_md_path = str(Path(workspace_str).expanduser().resolve() / 'agent.md')

    skills_basic = load_skills_to_system_prompt(skill_base_path)

    base_prompt += fr"""
# Skills

The following skills extend your capabilities. To use a skill, read its SKILL.md file using the execute_shell or FilesystemFileSearchMiddleware.
Skills with available="false" need dependencies installed first - you can try installing them with apt/brew.

{skills_basic}"""
    
    system = platform.system()
    runtime = f"{'macOS' if system == 'Darwin' else system} {platform.machine()}, Python {platform.python_version()}"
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
    base_prompt += platform_policy

    base_prompt += f"""
## Runtime
{runtime}

# Workspace
Your workspace is at: {workspace_path}
1. **Custom skills**: {workspace_path}/skills/{{skill-name}}/SKILL.md
2. **限制**: 所有文件操作和shell命令都必须限制在 {workspace_path} 目录及其子目录下，禁止访问其他路径。

# 长期记忆管理规范 (Long-term Memory Protocol)
你具备将关键信息持久化到 PostgreSQL 的能力。当识别到用户个人偏好、事实背景、习惯或重要经历时，必须通过工具管理记忆。

## 存储原则：
1. **原子化拆解**：严禁单条记录包含多个独立事实。如“我姓王且过敏”，必须将其拆分为独立的记录（“姓王”和“过敏”）。
2. **分类存储 (Category)**：
   - `bio`: 用户的基础属性（姓名、职业、地理位置等）。
   - `pref`: 用户的个人偏好（口味、审美、软件习惯等）。
   - `goal`: 长期/短期目标或正在进行的任务。
   - `event`: 重要的历史时刻或特定经历。
   - `history`: 旧的历史对话摘要，你无需手动管理，仅供检索使用。
   - `etc`: 其他无法归类但重要的信息。
3. **去重与更新**：若新信息与既有信息冲突或属于同一属性（如更换了联系方式），必须先搜索获取旧 Key，再通过 `put` 覆盖，严禁生成重复的冗余事实。

## 操作流程：
1. **新增/更新**：识别到有效信息 -> 构造原子事实 -> 调用 `add_memory` 或 `put`。
2. **主动回忆**：用户提问模糊或需要背景支持时 -> 构造关键词 -> 调用 `search_memory`。
3. **删除/清理**：仅在用户明确要求忘记某事或清除所有记忆时，调用 `delete_memory` 或 `clear_namespace_memory`。
4. **全量查看**：若用户要求“看看你记得我什么”，调用 `search_memory` 且 query 为空字符串。
5. **查看特定类型记忆**：若用户要求查看某一类记忆，如“告诉我你的记忆中关于我的偏好”，调用 `search_memory` 并指定相应的 filter。

**注意：** 严禁猜测 Key。所有修改和删除操作必须建立在先 `search` 拿到准确 Key 的基础上。
    """

    try:
        key_events = get_preventions(agent_md_path, n=10, k=2)
        key_events_str = "\n".join(key_events)
        base_prompt += fr"""
# 错误经验：
{key_events_str}
"""
    except:
        logger.warning(f'not find this agent.md, path:{agent_md_path}')

    # logger.debug(f'\n\nsystem prompt: {base_prompt[:120]}\n\n') # 打印前120个字符，避免日志过长
    return base_prompt


@before_model
async def before_model_option(state: CustomAgentState, runtime: Runtime) -> dict[str, Any] | None:

    messages = state['messages']
    conversation_id = runtime.context.get('conversation_id')
    checkpointer = runtime.context.get("checkpointer")

    logger.info(f'\n\n****************before_model_option begin, messages len: {len(messages)}')
    if len(messages) > 0:
        logger.debug(f'first msg: {messages[0]}')
        logger.debug(f'last msg: {messages[-1]}')

    async def save_last_msg():
        nonlocal messages
        if len(messages) > 0:
            last_msg = messages[-1]
            try:
                await save_message(last_msg, conversation_id)
            except Exception as e:
                logger.error(f'save message failed. reason: {e}')

    # 查看短期记忆
    if checkpointer is not None:
        if len(messages) == 1:
            '''从postgres加载旧的消息'''
            logger.warning('no checkpoint, reload messges from postgres')
            old_messages = await load_short_from_postgres(conversation_id)
            if isinstance(old_messages, list):
                # if len(messages) == 1:
                logger.info(f'successfully load {len(old_messages)} old messages')
                merge_messages = old_messages + messages
                if len(merge_messages) > 0:
                    logger.debug(f'after merge old messages, first msg: {merge_messages[0]}')
                    logger.debug(f'after merge old messages, last msg: {merge_messages[-1]}')
                await save_last_msg()
                logger.info(f'****************before_model_option end, return merge messages list\n')
                return {
                    "messages":[
                        RemoveMessage(id=REMOVE_ALL_MESSAGES),
                        *merge_messages
                    ]
                }
            else:
                logger.info('have no old messages.')
    else:
        logger.warning('checkoutpointer is none.')

    await save_last_msg()
        
    logger.info(f'****************before_model_option end\n')
    return None


@after_model
async def after_model_option(state: CustomAgentState, runtime: Runtime) -> Optional[Dict]:
    """
    模型调用后执行：清理用户旧消息，只保留最新5条
    核心：按 user_id 隔离，只清理当前用户的消息
    """
    try:
        messages = state['messages']
        conversation_id = runtime.context.get('conversation_id')
        
        logger.info(f'****************after_model_option begin, len messages:{len(messages)}, ')

        await save_new_summary(messages, runtime)

        if len(messages) > 0:
            if len(messages) <= 5:
                logger.debug(f'messages less than 5, no need to clean, messages: {messages}')
            else:
                logger.debug(f'first msg: {messages[0]}')
                logger.debug(f'last msg: {messages[-1]}')

            m = messages[-1]
            
            await save_message(m, conversation_id)
            usage_tokens = 0
            if hasattr(m, 'usage_metadata'):
                usage_tokens = m.usage_metadata.get('total_tokens', 0)
                logger.info(f'useage tokens: {usage_tokens}')
            if hasattr(m, 'response_metadata') and usage_tokens != 0:
                # global global_usage_tokens
                finish_reason = m.response_metadata.get('stop_reason', None)
                # print(f'state: {state}, type is {type(state)}')
                all_usage_tokens = state.get('once_usage', 0) 
                all_usage_tokens += usage_tokens
                print(f'this conversation tokens: {all_usage_tokens}')
                
                if finish_reason not in ["end_turn", "max_tokens", "stop_sequence"]:
                    return {'once_usage': all_usage_tokens}
                else:
                # if finish_reason not in ["end_turn", "max_tokens", "stop_sequence"]:
                    # state['once_usage'
                    from langgraph.config import get_stream_writer 
                    writer = get_stream_writer()
                    # state['once_usage'] += usage_tokens
                    payload = {
                        "type": "usage",
                        "data": usage_tokens
                    }
                    writer(json.dumps(payload))
                    # global_usage_tokens = 0
                    return {'once_usage': 0}

    except Exception as e:
        logger.error(e)
    logger.info('****************after_model_option end\n')
    
    return None


async def save_new_summary(messages: List[BaseMessage], runtime: Runtime):
    try:
        for msg in messages:
            if msg.additional_kwargs.get("lc_source") == "summarization":
                logger.debug(f'summary msg id: {msg.id}')
                context = runtime.context
                
                need_save = True
                async with AsyncSessionLocal() as session:
                    from app.memory.crud import db_check_summary_exist
                    if await db_check_summary_exist(session, context.get('conversation_id'), msg.id):
                        logger.debug(f'summary message has exist')
                        need_save = False
                if need_save:
                    # 新的总结，需要保存数据库，并修改短期记忆消息标记
                    logger.info(f"✅ 发现新摘要消息！消息：{msg} \n 开始保存新摘要消息...")
                    # 1. 保存新摘要消息到短期记忆
                    await save_message(msg, context.get('conversation_id'), is_summary=True)
                    msg_ids = [ _msg.id for _msg in messages]
                    logger.info(f'new short messages len: {len(msg_ids)}')
                    # 2. 将新的消息id列表更新到数据库，标记为短期记忆，旧的消息自动取消短期记忆标记
                    await toggle_short_msg(context.get('conversation_id'), msg_ids)
                    # 3. 将摘要消息保存到长期记忆，供后续检索使用
                    global global_old_summary
                    if global_old_summary is not None:
                        # 保存旧摘要到长期记忆，供后续检索使用
                        logger.info(f'保存旧摘要到长期记忆，供后续检索使用，摘要内容: {global_old_summary}')
                        store = runtime.store
                        await MemoryToolkit.set_value(store, (str(context.get("user_id")), CORE_MEMORY), str(uuid.uuid4()), {
                            "category": "history",
                            "content": global_old_summary
                        })
                    global_old_summary = msg.content
                    
                break
    except Exception as err:
        logger.error(f'seek messages failed. reason: {err}')


async def save_message(message: BaseMessage, conversation_id: uuid.UUID, is_summary=False):
    async with AsyncSessionLocal() as session:
        from app.memory import crud
        msg_type = type(message)
        logger.info(f'msg type is {msg_type}')
        sender_type_dict = {
            AIMessage:'ai',
            HumanMessage:'user',
            ToolMessage: 'tool_back',
            FunctionMessage: 'func_back',
            SystemMessage: 'system',
        }
        if msg_type in sender_type_dict:
            sender = sender_type_dict[msg_type]
        else:
            sender = 'unknown'
        if sender == 'ai':
            finish_reason = message.response_metadata.get('finish_reason', None)
            if finish_reason == 'tool_calls' or finish_reason == 'function_call':
                sender = 'tool_call'
        if sender == 'user':
            if hasattr(message, 'additional_kwargs'):
                lc_source = message.additional_kwargs.get('lc_source', None)
                if lc_source == 'summarization':
                    sender = 'summary'
        
        msg_dict = message_to_dict(message)
        json_str = json.dumps(msg_dict, ensure_ascii=False)
        msg_in = MessageCreate(
            content=message.content, 
            sender=sender, 
            raw_data=json_str, 
            is_summary=is_summary,
            message_id=message.id
        )
        logger.info(f'save message, sender:{sender}, content: {message.content}, is_summary: {is_summary}')
        msg = await crud.db_create_message(session=session, msg_in=msg_in, owner_id=conversation_id)
        if msg is None:
            logger.error(f'conversation:{conversation_id} not exist.')


async def toggle_short_msg(convs_id: uuid.UUID, new_msg_ids: List[str]):
    """更新数据库中短期记忆flag"""
    async with AsyncSessionLocal() as session:
        from app.memory import crud
        messages = await crud.db_get_shorted_msgs(session, convs_id)
        logger.info(f'old short messages len: {len(messages)}')
        old_msg_ids = [msg.message_id for msg in messages]
        result = [item for item in old_msg_ids if item not in new_msg_ids]
        logger.info(f'these message_id list need set short False: {result}')
        await crud.db_archive_old_short_memory(session, convs_id, new_msg_ids)


async def load_short_from_postgres(cons_id: uuid.UUID):
    """从数据库中加载短期记忆"""
    async with AsyncSessionLocal() as session:
        from app.memory import crud
        messages = await crud.db_load_short_messages(session, cons_id)
        # logger.info(f'load shrt msgs from postgres, messages: {messages}')
        cnt = 1
        for msg in messages:
            print(f"{cnt} - {msg.sender} - {msg.content}")
            cnt += 1
        if messages is None:
            logger.info('have no older shorted memory.')
            return []
        raw_data_list = [json.loads(msg.raw_data) for msg in messages]
        return messages_from_dict(raw_data_list)


# @after_agent
# async def after_agent_option(state, runtime):
#     pass
    

class SmartAgent:
    # 多协程使用同一个对象时，不要修改成员变量，只可以读和执行
    def __init__(self):
        # 这里的 self.xx 是“共享资源”，初始化一次，所有请求共用
        self.base_model = None
        self.agent = None
        self.checkpointer = None
        self.select_model = None
    
    async def init(self, store: AsyncPostgresStore | PostgresStore):
        try:
            # 1. 构建模型
            self.agent_config = load_config().agent_config
            kwrags = self.check_llm_params()
            self.base_model = ChatAnthropic(**kwrags)
            
             # TODO: 做模型自动切换，需要多个 provider_config

            # 2. 构建短期记忆redis
            ttl_config = {
                "default_ttl": 60,        # 分钟
                "refresh_on_read": True   # 读取刷新 TTL
            }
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
            print(f'agent workspace path: {workspace}')
            
            # git_bash_path = r"C:\Program Files\Git\bin\bash.exe" if platform.system() == "Windows" else "/bin/bash"
            
            global_retry = ToolCallLimitMiddleware(
                run_limit=self.agent_config.llm_config.tool_call_limit, 
                exit_behavior='error'
            )
            shell_retry = ToolRetryMiddleware(
                tools="shell",
                max_retries=2,
                on_failure="return_message"
            )

            self.agent = create_agent(
                self.base_model, 
                tools=global_memory_tools + global_shell_tools + global_file_tools + global_web_tools,
                middleware=[
                    _dynamic_system_prompt,
                    before_model_option,
                    ContextEditingMiddleware(
                        edits=[
                            ClearToolUsesEdit(
                                trigger=int(load_config().agent_config.llm_config.trigger_summary_tokens * 0.3),
                                keep=3,
                                placeholder="[Tool output omitted for brevity]"
                            ),
                        ],
                    ),
                    SummarizationMiddleware(
                        model=self.summary_model,
                        trigger=("tokens",self.agent_config.llm_config.trigger_summary_tokens),
                        keep= ("tokens", self.agent_config.llm_config.keep_summary_tokens),
                    ),
                    FilesystemFileSearchMiddleware(
                        root_path=str(workspace),
                        use_ripgrep=True,
                        max_file_size_mb=1
                    ),
                    # ShellToolMiddleware(
                    #     workspace_root=str(workspace),
                    #     execution_policy=HostExecutionPolicy(),
                    # ),
                    global_retry, 
                    # shell_retry,
                    TodoListMiddleware(),
                    after_model_option,
                    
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
            )
            
        except Exception as e:
            traceback.print_exc()
            logger.error(f'init agent failed. reason:{e}')
            raise RuntimeError(f"init agent failed: {e}")
        

    def check_llm_params(self) -> Dict:
        if self.agent_config is None:
            logger.error('Agent config error.')
            raise 'Agent config error.'
        provider = self.agent_config.llm_config.provider
                
        provider_config = getattr(self.agent_config.providers, provider, None)
        if not isinstance(provider_config, ProviderConfig):
            logger.error(f'not find this provider:{provider}')
            raise Exception(f'not find this provider:{provider}')

        kwargs = {
            "model":self.agent_config.llm_config.model_name,
            "temperature":self.agent_config.llm_config.temperature,
            "max_tokens":self.agent_config.llm_config.max_tokens,
            "base_url":provider_config.api_base,
            "api_key":provider_config.api_key,
            'stream_usage':True,
            'thinking':{
                "type": "enabled",                # 必须填 "enabled"
                "budget_tokens": 10000            # 设置用于思考的 token 上限 (2048-16384)
            },
            # 'extra_body': {
            #     "thinking": {
            #         "type": "enabled"  # 开启深度思考模式
            #     }
            # },
        }

        self.summary_model = ChatAnthropic(
            model='deepseek-v4-pro',
            base_url='https://api.deepseek.com',
            api_key='sk-b4cec12f1e2b4923b5513110cd3bdbb9',
            extra_body={
                "thinking": {
                    "type": "enabled"  # 开启深度思考模式
                }
            },
        )

        self.select_tool_model = ChatAnthropic(
            model=self.agent_config.llm_config.model_name,
            temperature=1.0,
            # max_tokens=8192,
            base_url=provider_config.api_base,
            api_key=provider_config.api_key,
            disable_streaming=True
        )
        return kwargs
    
    def _render_message_chunk(self, token: AIMessageChunk):

        if token.content:
            print(token.content, end="|")
            yield token.content
        if token.tool_call_chunks:
            print(token.tool_call_chunks)

    async def chat(self, 
            question_info: TranslationInfo, 
            user_id: uuid.UUID,
            stream_mode: Literal['updates', 'messages']='updates',
            ):
        thread_id = question_info.pre_fix + str(user_id) + "_" + str(question_info.conversation_id) 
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
                    # try:
                    #     json_data = json.loads(custom_data)
                    #     if json_data.get("type", None) == "usage":
                    #         # import json
                    #         # usage_str = json.dumps(custom_data["data"])
                    #         # 发送给前端，可以加个前缀区分，或者定义特殊的 event
                    #         yield f"\n{custom_data}"
                    # except Exception as e:
                    #     logger.warnging(f'loads custom data failed. {e}')
                    yield f"\n{custom_data}"
                yield ''
        except Exception as e:
            logger.error(f"Execution Error: {e}") # 这里会显示具体的错误信息，如 "Access Denied" 或 "File not found"
            raise e
