"""
Conversation Summarizer - 基于 LangChain / LangGraph 的上下文历史对话总结模块

核心逻辑：
  1. 作为 LangGraph pre_model_hook 使用，在每次模型调用前拦截 state
  2. 计算 state["messages"] 的 token 总数
  3. 当 token 总数达到阈值时，对早期消息进行总结，仅保留最近 n 个 token 的对话
  4. 阈值与保留量均可通过构造参数或环境变量配置

用法：
  - 方式一：作为 create_react_agent 的 pre_model_hook 参数
  - 方式二：作为普通 graph node 手动添加
  - 方式三：手动调用 summarizer.summarize_messages(messages)
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate


# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------

@dataclass
class SummarizerConfig:
    """总结器配置项，所有参数均可通过构造函数或环境变量覆盖。

    环境变量命名规则：CONV_SUMMARIZER_<大写字段名>
    例如 CONV_SUMMARIZER_TOKEN_THRESHOLD=8000
    """

    token_threshold: int = field(
        default_factory=lambda: int(
            os.getenv("CONV_SUMMARIZER_TOKEN_THRESHOLD", "8000")
        )
    )
    """触发总结的 token 阈值。当 messages 总 token 数 >= 该值时开始总结。"""

    keep_recent_tokens: int = field(
        default_factory=lambda: int(
            os.getenv("CONV_SUMMARIZER_KEEP_RECENT_TOKENS", "2000")
        )
    )
    """总结后保留的最近对话 token 数。"""

    summary_system_prompt: str = field(
        default_factory=lambda: os.getenv(
            "CONV_SUMMARIZER_SYSTEM_PROMPT",
            (
                "你是一个对话总结助手。请逐步总结以下对话内容，"
                "保留关键信息、决策和上下文，省略冗余细节。"
                "用简洁的中文输出总结。"
            ),
        )
    )
    """用于生成总结的 system prompt。"""

    summary_tag: str = field(
        default_factory=lambda: os.getenv("CONV_SUMMARIZER_TAG", "conversation_summary")
    )
    """总结消息的 metadata 标记，用于识别已存在的总结消息。"""

    max_summary_tokens: int = field(
        default_factory=lambda: int(
            os.getenv("CONV_SUMMARIZER_MAX_SUMMARY_TOKENS", "500")
        )
    )
    """总结文本自身的最大 token 数，防止总结过长。"""


# ---------------------------------------------------------------------------
# Token 计数工具
# ---------------------------------------------------------------------------

def count_message_tokens(
    message: BaseMessage,
    model: Optional[BaseChatModel] = None,
) -> int:
    """计算单条消息的 token 数。

    优先使用模型自带的 get_num_tokens_from_messages 方法；
    若模型不可用或方法不存在，则退化为字符数 / 4 的粗略估算。
    """
    if model is not None and hasattr(model, "get_num_tokens_from_messages"):
        try:
            return model.get_num_tokens_from_messages([message])
        except Exception:
            pass

    # 退化：按 1 token ≈ 4 字符 估算
    content = message.content if isinstance(message.content, str) else str(message.content)
    return max(1, len(content) // 4)


def count_messages_tokens(
    messages: Sequence[BaseMessage],
    model: Optional[BaseChatModel] = None,
) -> int:
    """计算消息列表的总 token 数。"""
    return sum(count_message_tokens(m, model) for m in messages)


# ---------------------------------------------------------------------------
# 核心类
# ---------------------------------------------------------------------------

class ConversationSummarizer:
    """上下文历史对话总结器。

    用法示例（方式一：作为 create_react_agent 的 pre_model_hook）::

        from langchain_openai import ChatOpenAI
        from langgraph.prebuilt import create_react_agent

        llm = ChatOpenAI(model="gpt-4o-mini")
        summarizer = ConversationSummarizer(llm=llm)

        agent = create_react_agent(
            model=llm,
            tools=tools,
            pre_model_hook=summarizer,  # 注册为 pre_model_hook
        )

    用法示例（方式二：作为普通 graph node）::

        from langgraph.graph import StateGraph
        from langgraph.graph.message import MessagesState

        graph = StateGraph(MessagesState)
        graph.add_node("summarizer", summarizer)
        graph.add_node("agent", agent_node)
        graph.add_edge("summarizer", "agent")
        graph.set_entry_point("summarizer")

    参数:
        llm: LangChain BaseChatModel 实例，用于生成总结。
        config: SummarizerConfig 配置实例，为 None 时使用默认值。
    """

    def __init__(
        self,
        llm: BaseChatModel,
        config: Optional[SummarizerConfig] = None,
    ) -> None:
        self.llm = llm
        self.config = config or SummarizerConfig()
        self._summary_chain = self._build_summary_chain()

    # ------------------------------------------------------------------
    # 使实例可调用，兼容 LangGraph pre_model_hook / node 接口
    # ------------------------------------------------------------------

    def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        """LangGraph pre_model_hook / node 入口。

        当 state["messages"] 的 token 总数 >= token_threshold 时：
          1. 将已有总结消息与早期对话合并后重新总结
          2. 保留最近 keep_recent_tokens 个 token 的对话
          3. 返回更新后的 messages

        Args:
            state: LangGraph MessagesState 字典，必须包含 "messages" 键。

        Returns:
            包含更新后 messages 的状态字典。若未触发总结，返回空字典（不修改状态）。
        """
        messages: list[BaseMessage] = list(state.get("messages", []))

        if not messages:
            return {}

        total_tokens = count_messages_tokens(messages, self.llm)

        # 未达阈值，不做处理
        if total_tokens < self.config.token_threshold:
            return {}

        # ---- 达到阈值，开始总结 ----

        # 1. 提取已有总结（如果存在），将其内容作为对话的一部分重新总结
        existing_summary_idx = self._find_existing_summary_index(messages)
        existing_summary_text = ""
        if existing_summary_idx >= 0:
            existing_summary_msg = messages.pop(existing_summary_idx)
            existing_summary_text = existing_summary_msg.content

        # 2. 按保留 token 数切分消息
        to_summarize, to_keep = self._split_messages_by_tokens(
            messages, self.config.keep_recent_tokens
        )

        if not to_summarize and not existing_summary_text:
            # 没有可总结的内容（理论上不会走到这里，因为已超阈值）
            return {}

        # 3. 生成总结
        #    如果已有旧总结，将其作为上下文前缀传入
        if existing_summary_text:
            summary_prefix = SystemMessage(
                content=f"[之前的对话总结]\n{existing_summary_text}"
            )
            to_summarize = [summary_prefix] + to_summarize

        summary_text = self._generate_summary(to_summarize)
        summary_msg = self._build_summary_message(summary_text)

        # 4. 组装新消息列表：总结 + 保留的近期对话
        new_messages = [summary_msg] + to_keep

        return {"messages": new_messages}

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    def _build_summary_chain(self) -> Callable[[str], str]:
        """构建总结用的 LCEL chain。"""
        prompt = ChatPromptTemplate.from_messages(
            [
                ("system", self.config.summary_system_prompt),
                ("human", "请总结以下对话：\n\n{conversation}"),
            ]
        )
        return prompt | self.llm | StrOutputParser()

    def _find_existing_summary_index(self, messages: list[BaseMessage]) -> int:
        """在消息列表中查找已有的总结消息索引。

        返回第一条匹配 summary_tag 的消息索引，未找到返回 -1。
        """
        for i, msg in enumerate(messages):
            if (
                isinstance(msg, SystemMessage)
                and msg.additional_kwargs.get("tag") == self.config.summary_tag
            ):
                return i
        return -1

    def _split_messages_by_tokens(
        self,
        messages: list[BaseMessage],
        keep_tokens: int,
    ) -> tuple[list[BaseMessage], list[BaseMessage]]:
        """从后往前扫描，将消息分为「待总结」和「保留」两部分。

        保留部分的总 token 数 <= keep_tokens。

        Returns:
            (to_summarize, to_keep) 元组
        """
        to_keep: list[BaseMessage] = []
        kept_tokens = 0
        split_idx = len(messages)

        for i in range(len(messages) - 1, -1, -1):
            msg_tokens = count_message_tokens(messages[i], self.llm)
            if kept_tokens + msg_tokens > keep_tokens:
                split_idx = i + 1
                break
            to_keep.insert(0, messages[i])
            kept_tokens += msg_tokens
        else:
            # 全部消息都在保留范围内
            split_idx = 0

        to_summarize = messages[:split_idx]
        return to_summarize, to_keep

    def _generate_summary(self, messages: list[BaseMessage]) -> str:
        """调用 LLM 生成对话总结。"""
        conversation_text = "\n".join(
            f"[{type(m).__name__}]: {m.content}" for m in messages
        )
        summary_text = self._summary_chain.invoke({"conversation": conversation_text})

        # 截断过长的总结
        max_chars = self.config.max_summary_tokens * 4
        if len(summary_text) > max_chars:
            summary_text = summary_text[:max_chars] + "..."

        return summary_text

    def _build_summary_message(self, summary_text: str) -> SystemMessage:
        """将总结文本包装为 SystemMessage。"""
        return SystemMessage(
            content=f"[历史对话总结]\n{summary_text}",
            additional_kwargs={"tag": self.config.summary_tag},
        )

    # ------------------------------------------------------------------
    # 便捷方法
    # ------------------------------------------------------------------

    def summarize_messages(self, messages: list[BaseMessage]) -> list[BaseMessage]:
        """手动触发总结（不依赖 LangGraph 钩子）。

        适用于非 LangGraph 场景或单元测试。

        Args:
            messages: 待总结的消息列表。

        Returns:
            总结后的消息列表。
        """
        state = {"messages": messages}
        result = self(state)
        if result:
            return result["messages"]
        return messages

    def get_token_count(self, messages: list[BaseMessage]) -> int:
        """获取消息列表的 token 总数（便捷方法）。"""
        return count_messages_tokens(messages, self.llm)
