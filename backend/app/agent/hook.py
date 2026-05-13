
from typing import Any, Dict, Optional
from langgraph.runtime import Runtime
from langchain_core.messages import AIMessageChunk, BaseMessage, FunctionMessage, HumanMessage, AIMessage, RemoveMessage, SystemMessage, ToolMessage, message_to_dict, messages_from_dict
from app.agent.instance import CustomAgentState
from app.agent.smart_agent import load_short_from_postgres, save_message, save_new_summary
from app.utils import logger
from app.agent.agent_config import Personality
from langchain.agents.middleware import ModelRequest, after_model, before_model, dynamic_prompt
from langgraph.graph.message import REMOVE_ALL_MESSAGES


@dynamic_prompt
async def dynamic_system_prompt(request: ModelRequest) -> str:
    pass


@before_model
async def comm_before_model(state: CustomAgentState, runtime: Runtime) -> dict[str, Any] | None:

    messages = state['messages']
    conversation_id = runtime.context.get('conversation_id', None)
    checkpointer = runtime.context.get("checkpointer")

    logger.info(f'\n\n****************before_model_option begin, messages len: {len(messages)}')
    if len(messages) > 0:
        logger.debug(f'first msg: {messages[0]}')
        logger.info(f'last msg: {messages[-1]}')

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
                merge_messages = [m for m in merge_messages if m is not None]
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
    return {}


@after_model
async def comm_after_model(state: CustomAgentState, runtime: Runtime) -> Optional[Dict]:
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
                logger.info(f'last msg: {messages[-1]}')

            m = messages[-1]
            
            await save_message(m, conversation_id)
            usage_tokens = 'unknow'
            if hasattr(m, 'usage_metadata'):
                usage_tokens = m.usage_metadata.get('total_tokens', 'unknow')
                logger.info(f'useage tokens: {usage_tokens}')

            
    except Exception as e:
        logger.error(e)
    logger.info('****************after_model_option end\n')
    
    return {}

