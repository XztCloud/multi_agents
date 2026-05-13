import asyncio
import sys
from typing import Any, Dict, List, Literal, Optional, cast
from unittest.mock import Base
from langgraph.prebuilt import ToolRuntime
from pydantic import BaseModel, Field
from typing_extensions import TypedDict
from langchain_core.tools import BaseToolkit, StructuredTool
from langchain.tools import ToolRuntime, tool
from uuid_utils import uuid4
from app.agent.instance import CORE_MEMORY, CustomAgentContext
from app.agent.tools.file import WriteFileInput
from app.utils import logger
from langgraph.store.base import BaseStore, SearchItem  
from langchain_core.runnables import run_in_executor

# ------------------------------
# 参数校验模型（增强稳定性）
# ------------------------------
class AddMemoryInput(BaseModel):
    content: dict[str, Any] = Field(
        ..., 
        min_items=1,
        description="Memory content in dictionary format, e.g., {'user_name': 'Kimi'}")
    category: Literal["bio", "pref", "goal", "event", "etc"] = Field(
        ...,
        description="Must be one of: bio（基础属性）, pref（个人偏好）, goal（目标）, event（事件）, etc（其他）"
    )


class GetMemoryInput(BaseModel):
    key: str = Field(..., description="Unique key of the memory item")

class SearchMemoryInput(BaseModel):
    query: Optional[str] = Field(None, description="Natural language query for semantic search. If not provided, returns all memories for the user.")
    filter: Optional[Dict[str, Any]] = Field(None, description="Filter conditions for memory fields. For example, {'category': 'bio'} to filter by category. ")

class DeleteMemoryInput(BaseModel):
    key: str = Field(..., description="Key of the memory to delete")


class MemoryToolkit(BaseToolkit):
    # 定义你的工具列表
    def get_tools(self) -> List[StructuredTool]:
        """返回异步工具列表，使用 LangChain 的 coroutine 参数直接支持异步函数"""
        return [
            StructuredTool.from_function(
                name="add_memory",
                description="Add a new long-term memory.",
                args_schema=AddMemoryInput,
                validate_input=True,
                func=None, # 明确设为 None
                coroutine=self.add_memory  # 直接指定异步函数
            ),
            StructuredTool.from_function(
                name="get_memory",
                description="Retrieve a single memory by key. Returns the memory content or a not found message.",
                args_schema=GetMemoryInput,
                validate_input=True,
                coroutine=self.get_memory  # 直接指定异步函数
            ),
            StructuredTool.from_function(
                name="search_memory",
                description="对内存进行语义搜索。filter 用于过滤特定类型的记忆，例如：filter={'category': 'bio'}。将 query 和 filter留空，即可获取命名空间中的所有内存。",
                args_schema=SearchMemoryInput,
                validate_input=True,
                coroutine=self.search_memory  # 直接指定异步函数
            ),
            StructuredTool.from_function(
                name="delete_memory",
                description="Delete a memory by key.",
                args_schema=DeleteMemoryInput,
                validate_input=True,
                coroutine=self.delete_memory  # 直接指定异步函数
            ),
            StructuredTool.from_function(
                name="clear_core_memory",
                description="Clear all memories in the long_term memoryspace. Use with caution, as this will permanently delete all core memories for the user.",
                validate_input=True,
                coroutine=self.clear_core_memory  # 直接指定异步函数
            ),
            StructuredTool.from_function(
                name="get_all_keys",
                description="Get all keys in the memory namespace.",
                validate_input=True,
                coroutine=self.get_all_keys  # 直接指定异步函数
            ),
        ]
    

    @staticmethod
    async def get_value(store: BaseStore, ori_tuple: tuple, key: str) -> Any:
        """由于windows下psycopg不兼容ProactorEventLoop,改为同步"""
        if sys.platform == 'win32':
            return await run_in_executor(None, store.get, ori_tuple, key)
            # return store.get((ori,), key)
        else:
            return await store.aget(ori_tuple, key)


    @staticmethod
    async def set_value(store: BaseStore, ori_tuple: tuple, key: str, val: Any) -> Any:
        if sys.platform == 'win32':
            await run_in_executor(None, store.put, ori_tuple, key, val)
            # store.put(ori_tuple, key, val)
        else:
            await store.aput(ori_tuple, key, val)
    

    @staticmethod
    async def search_value(store: BaseStore, ori_tuple: tuple, query: Optional[str], filter: Optional[Dict[str, Any]]) -> List[SearchItem]:
        if sys.platform == 'win32':
            return await run_in_executor(None, store.search, ori_tuple, query=query, filter=filter)
        else:
            return await store.asearch(ori_tuple, query=query, filter=filter)


    async def _delete_value(self, store: BaseStore, ori_tuple: tuple, key: str) -> Any:
        if sys.platform == 'win32':
            await run_in_executor(None, store.delete, ori_tuple, key)
            # store.delete(ori_tuple, key)
        else:
            await store.adelete(ori_tuple, key)


    async def _search_in_tags(self, store: BaseStore, ori_tuple: tuple, query: Optional[str]) -> List[Dict[str, Any]]:
        if sys.platform == 'win32':
            if query is None:
                return await run_in_executor(None, store.search, namespace_prefix=ori_tuple)
            return await run_in_executor(None, store.search, namespace_prefix=ori_tuple, query=query)
            # return store.search(ori_tuple, key_pattern)
        else:
            if query is None:
                return await store.asearch(ori_tuple)
            return await store.asearch(ori_tuple, key_pattern)
        

    @staticmethod
    async def list_namespaces_startwith(store: BaseStore, prefix: str) -> list[tuple[str, ...]]:
        '''列出所有以prefix开头的namespace'''
        if sys.platform == 'win32':
            all_namespaces = await run_in_executor(None, store.list_namespaces, prefix=prefix)
        else:
            all_namespaces = await store.alist_namespaces(prefix=prefix)
        return all_namespaces


    async def add_memory(self, content: dict[str, Any],  category:str,  runtime: ToolRuntime[CustomAgentContext]) -> str:
        """
        新增一条长期记忆，自动生成唯一key，永远不会覆盖旧记忆。
        用于保存用户偏好、事实、规则、重要任务等。
        
        Args:
            content: 记忆内容，字典格式 {"name": "Alice"}，会被保存为一条新的记忆记录，key由系统自动生成。
            memory_type: 记忆类型，用于分类存储。
            runtime: 工具运行时上下文，包含store等信息。
        """
        logger.info('开始保存记忆...')
        if isinstance(content, list):
            logger.error('Content should be a dictionary, but a list was provided.')
            return "Error: content should be a dictionary, but a list was provided."
    
        if not content:
            logger.error('Content is empty.')
            return "Error: content is empty."
        try:
            if runtime.store is None:
                return "长期记忆数据库未设置"
            new_content = {**content, "category": category}
            if runtime.context.get("agent_id") is None:
                logger.info('agent_id is not set in context, using default value "unknown_agent" for namespacing.')
                await self.set_value(runtime.store, (str(runtime.context.get("user_id")), CORE_MEMORY), str(uuid4()), new_content)
            else:
                # 多Agent共用一个长期记忆空间，key中包含agent_id以区分不同Agent的记忆
                await self.set_value(runtime.store, (str(runtime.context.get("user_id")), (str(runtime.context.get("agent_id"))), CORE_MEMORY), str(uuid4()), new_content)
            logger.info(f'保存记忆完成，新记忆信息: {new_content}')
            return "Successfully saved memory."
        except Exception as e:
            logger.error(f'save memory tool failed. {e}')
            return "保存失败"

    async def get_memory(self, key: str, runtime: ToolRuntime[CustomAgentContext]) -> Any:
        """从长期记忆中读取信息"""
        try:
            logger.info('开始读取记忆...')
            if runtime.store is None:
                return "长期记忆数据库未设置"
            if runtime.context.get("agent_id") is None:
                logger.info('agent_id is not set in context, using default value "unknown_agent" for namespacing.')
                memory_info = await self.get_value(runtime.store, (str(runtime.context.get("user_id")), CORE_MEMORY), key)
            else:
                memory_info = await self.get_value(runtime.store, (str(runtime.context.get("user_id")), (str(runtime.context.get("agent_id"))), CORE_MEMORY), key)
            result = memory_info.value if memory_info else "未找到该记忆"
            logger.info(f'记忆信息读取完成：{result}')
        except Exception as e:
            logger.error(f'get memory tool failed. {e}')
            return f"not found message. {e}"
        return result

    
    async def search_memory(self, runtime: ToolRuntime[CustomAgentContext], query: Optional[str] = None, filter: Optional[Dict[str, Any]] = None) -> Any:
        """
        语义搜索长期记忆
        如果不传 query 和 filter，会返回该用户该所有核心记忆
        """
        logger.info('开始搜索记忆...')
        if runtime.store is None:
            return "长期记忆数据库未设置"
        if runtime.context.get("agent_id") is None:
            logger.info('agent_id is not set in context, using default value "unknown_agent" for namespacing.')
            items = await self.search_value(runtime.store, (str(runtime.context.get("user_id")), CORE_MEMORY), query, filter)
        else:
            items = await self.search_value(runtime.store, (str(runtime.context.get("user_id")), (str(runtime.context.get("agent_id"))), CORE_MEMORY), query, filter)
        return [
            {"key": i.key, "value": i.value, "score": getattr(i, "score", None)}
            for i in items
        ]
    

    async def delete_memory(self, runtime: ToolRuntime[CustomAgentContext], key: str) -> str:
        """删除单条记忆"""
        logger.info('开始删除记忆...')
        try:
            if runtime.store is None:
                return "长期记忆数据库未设置"
            
            if runtime.context.get("agent_id") is None:
                logger.info('agent_id is not set in context, using default value "unknown_agent" for namespacing.')
                await self._delete_value(runtime.store, (str(runtime.context.get("user_id")), CORE_MEMORY), key)
            else:
                await self._delete_value(runtime.store, (str(runtime.context.get("user_id")), (str(runtime.context.get("agent_id"))), CORE_MEMORY), key)
        except Exception as e:
            logger.error(f'delete memory tool failed. {e}')
            return f"删除失败 {e}"
        return "删除成功"


    async def clear_core_memory(self, runtime: ToolRuntime[CustomAgentContext]) -> str:
        """清空核心记忆"""
        logger.info('开始清空核心记忆...')
        try:
            if runtime.store is None:
                return "长期记忆数据库未设置"
            if runtime.context.get("agent_id") is None:
                all_items = await self.search_value(runtime.store, (str(runtime.context.get("user_id")), CORE_MEMORY), query=None, filter=None)
                for item in all_items:
                    await self._delete_value(runtime.store, (str(runtime.context.get("user_id")), CORE_MEMORY), item.key)
            else:
                all_items = await self.search_value(runtime.store, (str(runtime.context.get("user_id")), (str(runtime.context.get("agent_id"))), CORE_MEMORY), query=None, filter=None)
                for item in all_items:
                    await self._delete_value(runtime.store, (str(runtime.context.get("user_id")), (str(runtime.context.get("agent_id"))), CORE_MEMORY), item.key)

        except Exception as e:
            logger.error(f'clear core memory tool failed. {e}')
            return f"清空失败 {e}"
        return "清空成功"
    

    async def get_all_keys(self, runtime: ToolRuntime[CustomAgentContext]) -> List[str]:
        """获取所有记忆的key"""
        logger.info('开始获取所有记忆的key...')
        if runtime.store is None:
            return "长期记忆数据库未设置"
        if runtime.context.get("agent_id") is None:
            logger.info('agent_id is not set in context, using default value "unknown_agent" for namespacing.')
            items = await self.search_value(runtime.store, (str(runtime.context.get("user_id")), CORE_MEMORY), query=None, filter=None)
        else:
            items = await self.search_value(runtime.store, (str(runtime.context.get("user_id")), (str(runtime.context.get("agent_id"))), CORE_MEMORY), query=None, filter=None)
        keys = [i.key for i in items]
        logger.info(f'获取所有记忆的key完成，keys: {keys}')
        return keys

