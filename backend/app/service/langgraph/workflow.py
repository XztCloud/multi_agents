import asyncio
from dataclasses import dataclass, field
import json
import operator
from pathlib import Path
from re import S
import sys
# from turtle import st
from typing import Annotated, Any, Dict, List, Optional, TypedDict
# from typing_extensions import TypedDict
import uuid
from venv import logger
from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langgraph.store.postgres import AsyncPostgresStore, PostgresStore 
from app.agent.base_agent import BaseAgent
from langchain_community.embeddings import DashScopeEmbeddings
from langgraph.types import interrupt
from app.agent.instance import AnalysisResult, ArchitectResult, BackendResult, ClarificationResult, TestBackendResult
from langgraph.checkpoint.memory import InMemorySaver
import os
import subprocess
from app.config import load_config

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

class GraphState(ClarificationResult):
    # 1. 必填或最基础的字段放在前面（如果没有默认值）
    user_id: uuid.UUID
    project_id: uuid.UUID
    requirements: str

    project_name: str = 'parse_video'
    cur_task_idx: int = -1

class Context(TypedDict):
    max_circle_num: int
    clarification_conversation_id: str


class DevelopmentWorkflow:
    def __init__(self):
        self.clarification: BaseAgent | None = None
        self.developer: BaseAgent | None = None

        self.graph = StateGraph(GraphState, context_schema=Context)
        self.store_manager = None
        self.store = None
        # self._init_store()
        # self._setup_workflow()

    async def _init_store(self):
        try:
            embed = DashScopeEmbeddings(
                model="text-embedding-v4",
                dashscope_api_key="sk-e4fd134777684340b5d1602b46408171",
            )
            _config = load_config()
            store_uri = f"postgresql://{_config.POSTGRES_USER}:{_config.POSTGRES_PASSWORD}@{_config.POSTGRES_SERVER}:{_config.POSTGRES_PORT}/{_config.POSTGRES_DB}?sslmode=disable"
            if sys.platform == 'win32':
                self.store_manager = PostgresStore.from_conn_string(
                    store_uri,
                    index={
                        "dims": 1024,        # 向量维度
                        "embed": embed,      # 你的 embedding 模型
                        "fields": ["$"]      # 对整个内容生成向量（默认即可）
                    }
                )
                self.store = self.store_manager.__enter__()
                # 长期记忆
                self.store.setup()
                logger.info("store Running in Windows (Sync Mode)")
            else:
                self.store_manager  = AsyncPostgresStore.from_conn_string(
                    store_uri,
                    index={
                        "dims": 1024,        # 向量维度
                        "embed": embed,      # 你的 embedding 模型
                        "fields": ["$"]      # 对整个内容生成向量（默认即可）
                    }
                )
                self.store = await self.store_manager.__aenter__()
                # 长期记忆
                await self.store.setup()
                # await store.keys()
                logger.info("Running in Linux (Async Mode)")
                # return store, store_manager
        except Exception as e:
            logger.error(f"Failed to initialize planner: {e}")
            raise e


    def _setup_workflow(self):
        """设置工作流"""
        # 添加节点
        self.graph.add_node("requirement_clarification", self._requirement_clarification)
        self.graph.add_node("human_intervention", self._human_intervention)
        self.graph.add_node("seek_task_router", self._seek_task_router)
        self.graph.add_node('develop', self._develop)
        
        # 添加边
        self.graph.add_edge(START, "requirement_clarification")
        
        self.graph.add_conditional_edges(
            "requirement_clarification",
            self._need_human_intervention,
            {
                "human_intervention": "human_intervention",
                "develop": "seek_task_router"
            }
        )
        self.graph.add_edge("human_intervention", "requirement_clarification")

        # self.graph.add_edge(START, "seek_task_router")
        self.graph.add_conditional_edges(
            "seek_task_router",
            self._seek_cur_task,
            {
                "end": END,
                "develop": "develop"
            }
        )
        self.graph.add_edge("develop", "seek_task_router")


    async def _requirement_clarification(self, state: GraphState, runtime: Runtime[Context]) -> GraphState:
        """需求澄清节点，等待用户回答问题后继续工作流"""
        # 这里可以设计一个机制，比如发送通知给用户，等待用户通过界面回答问题后继续
        if self.clarification is None:
            conversation_id = (runtime.context or {}).get('clarification_conversation_id', None)
            self.clarification = BaseAgent(name="雪梨", user_id=state.user_id, project_name=state.project_name, conversation_id=conversation_id)
            await self.clarification.init(store=self.store)
        
        continue_idx = 0
        MAX_CNT = 3
        while continue_idx < MAX_CNT:
            analysis_result = await self.clarification.run(state.requirements, context={"project_id": state.project_id, "user_id": state.user_id})
            logger.info(f'analysis_result: {analysis_result}, type: {type(analysis_result)}')

            continue_idx += 1
            try:
                result =  json.loads(analysis_result)
                break
            except json.JSONDecodeError as e:
                # 捕获 JSON 语法错误（如：多了逗号、少了引号、包含非 JSON 字符等）
                print(f"JSON 格式错误: {e.msg} (行: {e.lineno}, 列: {e.colno})")
                await self.clarification.run(f"JSON 格式错误: {e.msg} (行: {e.lineno}, 列: {e.colno})", context={"project_id": state.project_id, "user_id": state.user_id})
            except TypeError as e:
                # 捕获输入类型错误（如：raw_data 不是字符串或 bytes）
                print(f"输入类型错误: {e}")
                await self.clarification.run(f"输出格式json.loads报错：{e}，请修改输出格式", context={"project_id": state.project_id, "user_id": state.user_id})
            except Exception as e:
                # 捕获其他不可预知的异常
                logger.error(f'其他异常: {e}')
                return {
                    "need_human_intervention": True,
                    "clarification_question": "异常错误，中断执行"
                }
        # logger.error(f'输出格式错误')
        if continue_idx == MAX_CNT:
            return {
                "need_human_intervention": True,
                "clarification_question": "异常错误，中断执行"
            }
        question = result.get('question', '')
        interrupt = True if question != '' else False
        specs_path = result.get('specs_path', '')
        plans_path = result.get('plans_path', '')
        all_tasks = result.get('all_tasks', '')

        return {
            "need_human_intervention": interrupt,
            "clarification_question": question,
            "specs_path": specs_path,
            "plans_path": plans_path,
            "all_tasks": all_tasks
        }


    def _need_human_intervention(self, state: GraphState) -> bool:
        """判断是否需要人工干预"""
        if state.need_human_intervention:
            print('需要人工干预，暂停执行工作流')
            return "human_intervention"
        return "develop"
    
    
    def _human_intervention(self, state: GraphState) -> GraphState:
        """人工干预节点，等待用户确认后继续工作流"""
        # 这里可以设计一个机制，比如发送通知给用户，等待用户通过界面点击确认后继续
        print('等待用户确认中...')
        user_input =interrupt({
            "clarification_question": state.clarification_question
        })
        print(f"收到用户回复: {user_input}")
        
        return {
            "requirements": user_input,
            # "some_other_field": user_input 
        }


    async def _seek_task_router(self, state: GraphState):
        cur_task_idx = state.cur_task_idx
        cur_task_idx += 1
        return {
            'cur_task_idx': cur_task_idx,
            "specs_path": "docs/superpowers/specs/2025-07-11-frontend-fix-design.md",
            "plans_path": "docs/superpowers/plans/2025-07-11-frontend-fix.md",
            "all_tasks": [
                "Task 1: 优化globals.css样式",
                "Task 2: 清理docker-compose.yml和更新启动脚本",
                "Task 3: 验证前端构建"
            ]
        }
    

    async def _seek_cur_task(self, state: GraphState):
        all_tasks = state.all_tasks
        if len(all_tasks) == 0:
            logger.info('all task is empty.')
            return 'end'
        cur_task_idx = state.cur_task_idx
        if cur_task_idx >= len(all_tasks):
            logger.info('all task finished.')
            return 'end'
        return 'develop'    
        

    async def _develop(self, state: GraphState, runtime: Runtime[Context]):
        cur_task = state.all_tasks[state.cur_task_idx]
        if self.developer is None:
            conversation_id = (runtime.context or {}).get('clarification_conversation_id', None)
            self.developer = BaseAgent(name="编码大师", user_id=state.user_id, project_name=state.project_name, conversation_id=conversation_id)
            
            extra_system_prompt = f"""
# 项目文档
## 设计文档
文档路径：{state.specs_path}

## 项目计划文档
文档路径：{state.plans_path}
"""
# ## 当前任务
# {cur_task}，任务详情请查阅计划文档
            await self.developer.init(store=self.store, extra_system_prompt=extra_system_prompt)
        continue_idx = 0
        MAX_CNT = 3
        while continue_idx < MAX_CNT:
            continue_idx += 1
            try:
                result = await self.developer.run(f'执行任务：{cur_task}，任务详情请查阅计划文档', context={"project_id": state.project_id, "user_id": state.user_id})
                print(f'result:{result}, type is {type(result)}')
                break
            except Exception as e:
                logger.error(f'error is {e}')
                await asyncio.sleep(1)
        

    
    def run(self, requirements: str) -> GraphState:
        """运行工作流"""
        initial_state = {
            "user_id": uuid.UUID("82f9f721-8a60-4173-943e-861f9f90a39c"),
            "project_id": uuid.UUID("00000000-0000-0000-0000-000000000000"),
            "requirements": requirements
        }
        
        # 编译工作流
        compiled_graph = self.graph.compile()
        
        # 执行工作流
        result = compiled_graph.invoke(initial_state)
        return result
    

async def main():
    _dev_workflow = DevelopmentWorkflow()
    await _dev_workflow._init_store()
    _dev_workflow._init_store()
    _dev_workflow._setup_workflow()
    graph = _dev_workflow.graph.compile(name="New Graph")
    return graph

# _dev_workflow = DevelopmentWorkflow()
# asyncio.run(_dev_workflow._init_store)
# _dev_workflow._setup_workflow()
# graph =(_dev_workflow.graph.compile(name="New Graph"))

graph = asyncio.run(main())