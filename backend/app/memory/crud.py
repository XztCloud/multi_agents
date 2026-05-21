from datetime import datetime
from re import A
from typing import List, Optional, Type, TypeAlias, Union
import uuid
from weakref import ReferenceType
from fastapi import HTTPException
from sqlalchemy import exists, not_
from sqlmodel import col, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import CurrentUser
from app.api.security import get_password_hash, verify_password
from app.schemas.db_model import Agent, AgentCreate, AgentPublic, ConversationCreate, ConversationUpdate, Message, Conversation, MessageCreate, MessageUpdate, User, UserCreate


CommonSupportObj: TypeAlias = Union[Message, Conversation]


async def db_check_obj_exists(session: AsyncSession, cls: Type[CommonSupportObj], target_id: uuid.UUID) -> bool:
    # 构造 exists 查询：SELECT EXISTS (SELECT 1 FROM table WHERE id = :id)
    print(f'target_id is {target_id}')
    stmt = select(exists().where(cls.id == target_id))
    
    # 执行查询
    result = await session.execute(stmt)
    
    # scalar() 会返回第一个字段的值，即布尔值 True/False
    return result.scalar()


async def db_create_common(*, session: AsyncSession, obj: CommonSupportObj):
    if await db_check_obj_exists(session, Type(obj), obj.id):
        return 
    session.add(obj)
    await session.commit()
    await session.refresh(obj)


async def db_get_common(*, session: AsyncSession, cls: Type[CommonSupportObj], id: uuid.UUID) -> Optional[CommonSupportObj]:
    # statement = select(cls).where(cls.id == id)
    # res = session.execute(statement).first()
    return await session.get(cls, id)


async def db_create_user(*, session: AsyncSession, user_create: UserCreate) -> User:
    db_obj = User.model_validate(
        user_create,update={"hashed_password": get_password_hash(user_create.password)})
    session.add(db_obj)
    await session.commit()
    await session.refresh(db_obj)
    return db_obj


async def db_create_conversation(*, session: AsyncSession, cons_create: ConversationCreate, owner_id: uuid.UUID) -> Conversation:
    db_obj = Conversation.model_validate(cons_create, update={"owner_id": owner_id})
    session.add(db_obj)
    await session.commit()
    await session.refresh(db_obj)
    return db_obj


async def db_get_conversations(*, session: AsyncSession, user_id: uuid.UUID, offset: int=0, limit: int=20) -> tuple[List[Conversation], int]:
    count_statement = (
        select(func.count())
        .select_from(Conversation) 
        .where(Conversation.owner_id == user_id)  # TODO 加入user.id做判断
    )
    count = await session.scalar(count_statement) or 0
    # count = content.one()
    statement = (
        select(Conversation)
        .where(Conversation.owner_id == user_id)  # TODO 加入user.id做判断
        .order_by(col(Conversation.updated_at).desc())
        .offset(offset)
        .limit(limit)
    )
    result = await session.execute(statement)
    # 使用 .scalars().all() 确保返回的是 Conversation 实例列表
    cons = list(result.scalars().all())
    return (cons, count)


async def db_update_conversation(*, session: AsyncSession, db_cons: Conversation, cons_in: ConversationUpdate):
    cons_update = cons_in.model_dump(exclude_unset=True)
    db_cons.sqlmodel_update(cons_update)
    session.add(db_cons)
    await session.commit()
    await session.refresh(db_cons)


async def db_delete_conversation(*, session: AsyncSession, id: uuid.UUID, user_id: uuid.UUID) -> bool:
    cons = await session.get(Conversation, id)
    if not cons:
        return False
    if cons.owner_id != user_id:
        return False
    await session.delete(cons)
    await session.commit()
    return True


async def db_create_message(*, session: AsyncSession, msg_in: MessageCreate, owner_id: uuid.UUID) -> Optional[Message]:
    if not await db_check_obj_exists(session, Conversation, owner_id):
        return None
    db_msg = Message.model_validate(msg_in, update={'owner_id': owner_id})
    session.add(db_msg)
    await session.commit()
    await session.refresh(db_msg)
    return db_msg


async def db_update_message(session: AsyncSession,  db_message: Message, msg_in: MessageUpdate):
    msg_data = msg_in.model_dump(exclude_unset=True) # 将为None字段排除，不转dict
    db_message.sqlmodel_update(msg_data)
    session.add(db_message)
    await session.commit()
    await session.refresh(db_message)


async def db_load_short_messages(session: AsyncSession, conversation_id: uuid.UUID):
    # 1️⃣ 先查 summary（如果你有）
    summary_stmt = (
        select(Message)
        .where(Message.owner_id == conversation_id)
        .where(Message.is_summary == True)
        .order_by(Message.created_at.desc())
        .limit(1)
    )
    summary_row = (await session.execute(summary_stmt)).scalars().first()
    print(f'summary_row: {summary_row}')

    # 2️⃣ 再查 recent messages
    stmt = (
        select(Message)
        .where(Message.owner_id == conversation_id)
        .where(Message.short_saved == True)
        .where(Message.is_summary == False)
    )
    stmt = stmt.order_by(Message.created_at.asc())

    result = await session.execute(stmt)
    
    message_rows = list(result.scalars().all())

    all_rows = ([summary_row] if summary_row else []) + message_rows
    return all_rows


async def db_get_messages_older(
        session: AsyncSession, 
        cur_owner_id: uuid.UUID, 
        limit: int, 
        last_timestamp: Optional[datetime] = None
) -> List[Message]:
    """
    异步获取历史对话,由旧到新
    """
    # 1. 构建基础查询
    statement = (
        select(Message)
        .where(Message.owner_id == cur_owner_id)
    )
    # 2. 如果提供了时间戳，只取该时间之后的消息（向上/向下翻页逻辑）
    if last_timestamp:
        # 假设是加载更多更旧的消息：.where(Message.created_at < last_timestamp)
        # 假设是从旧到新流式获取：.where(Message.created_at > last_timestamp)
        statement = statement.where(Message.created_at > last_timestamp)
    # 3. 排序并限制数量 (按时间升序，方便喂给 LLM)
    statement = statement.order_by(Message.created_at.asc()).limit(limit)
    # 4. 异步执行
    result = await session.execute(statement)
    # 5. 返回模型对象列表
    return result.scalar().all()


async def db_get_messages_new(
        session: AsyncSession, 
        cur_owner_id: uuid.UUID, 
        limit: int, 
        last_timestamp: Optional[datetime] = None
) -> List[Message]:
    """
    异步获取历史对话,由新到旧
    """
     # 1. 构建基础查询
    statement = (
        select(Message)
        .where(Message.owner_id == cur_owner_id)
        .where(Message.sender.in_(['user', 'ai']))
    )
    # 2. 如果提供了时间戳，只取该时间之后的消息（向上/向下翻页逻辑）
    if last_timestamp:
        # 假设是加载更多更旧的消息：.where(Message.created_at < last_timestamp)
        # 假设是从旧到新流式获取：.where(Message.created_at > last_timestamp)
        statement = statement.where(Message.created_at > last_timestamp)
    # 3. 排序并限制数量 (按时间降序，方便喂给 前端)
    statement = statement.order_by(Message.created_at.desc()).limit(limit)
    # 4. 异步执行
    result = await session.execute(statement)
    # 5. 返回模型对象列表
    messages =  list(result.scalars().all())
    # messages =  list(result.scalars().all())
    # 6. 【重要】因为是倒序取的，最后要把列表反转回来，让它符合人类阅读习惯（旧 -> 新）
    messages.reverse()
    return messages



async def db_get_shorted_msgs(
        session: AsyncSession, conversation_id: uuid.UUID
):
    statement = (
        select(Message)
        .where(Message.owner_id == conversation_id)
        .where(Message.short_saved == True)
    )
    result = await session.execute(statement)
    messages =  list(result.scalars().all())
    return messages


async def db_check_summary_exist(
        session: AsyncSession, conversation_id: uuid.UUID, summary_msg_id: str
):
    stmt = select(exists().where(
        Message.owner_id == conversation_id,
        Message.message_id == summary_msg_id
    ))
    
    is_exists = await session.scalar(stmt) 
    return is_exists
    # result = await session.execute(statement)


async def db_archive_old_short_memory(
        session: AsyncSession, conversation_id: uuid.UUID, new_short_ids: list[str]):
    """
    将表中 short_saved 为 True 且 ID 不在 new_short_ids 列表中的记录，
    全部更新为 short_saved = False。
    """
    statement = (
        update(Message)
        .where(Message.owner_id == conversation_id) # 条件 1： 当前会话下
        .where(Message.short_saved == True)       # 条件 2：当前是 True
        .where(not_(Message.message_id.in_(new_short_ids)))  # 条件 3：ID 不在新的列表中
        .values(short_saved=False)                # 动作：设为 False
    )
    
    await session.execute(statement)
    await session.commit()


async def get_user_by_email(*, session: AsyncSession, email: str) -> User | None:
    statement = select(User).where(User.email == email)
    _session_user = await session.execute(statement)
    session_user = _session_user.scalars().first() 
    return session_user


DUMMY_HASH = "$argon2id$v=19$m=65536,t=3,p=4$MjQyZWE1MzBjYjJlZTI0Yw$YTU4NGM5ZTZmYjE2NzZlZjY0ZWY3ZGRkY2U2OWFjNjk"

async def authenticate(*, session: AsyncSession, email: str, password: str) -> User | None:
    db_user = await get_user_by_email(session=session, email=email)
    if not db_user:
        # Prevent timing attacks by running password verification even when user doesn't exist
        # This ensures the response time is similar whether or not the email exists
        verify_password(password, DUMMY_HASH)
        return None
    verified, updated_password_hash = verify_password(password, db_user.hashed_password)
    if not verified:
        return None
    if updated_password_hash:
        db_user.hashed_password = updated_password_hash
        session.add(db_user)
        session.commit()
        session.refresh(db_user)
    return db_user


async def agent_exist(user_id: uuid.UUID, session: AsyncSession, name:str) -> bool:
    stmt = select(exists().where(
        Agent.name == name
    ))
    
    is_exists = await session.scalar(stmt) 
    return is_exists


async def create_agent(session: AsyncSession, agent_create: AgentCreate, user_id: uuid.UUID) -> Agent:
    new_agent = Agent.model_validate(agent_create, update={"owner_id": user_id})
    session.add(new_agent)
    await session.commit()
    await session.refresh(new_agent)
    return new_agent


async def list_agents(
        session: AsyncSession,
        user_id: uuid.UUID, skip: int, limit: int, 
        name: Optional[str], status: Optional[str],
        role: Optional[str], sort_by: str, sort_order: str
) -> List:
    query = select(Agent).where(Agent.owner_id == user_id)
    if name:
        query = query.where(Agent.name.contains(name))
        count_query = count_query.where(Agent.name.contains(name))
    if status:
        query = query.where(Agent.status == status)
        count_query = count_query.where(Agent.status == status)
    if role is not None:
        query = query.where(Agent.role == role)

    sort_column = getattr(Agent, sort_by, None)
    if sort_column is None:
        raise HTTPException(status_code=400, detail=f"无效的排序字段: {sort_by}")
    
    if sort_order.lower() == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    query = query.offset(skip).limit(limit)
    result = await session.execute(query)
    agents =  list(result.scalars().all())
    # return [AgentPublic(**agent.model_dump()) for agent in agents]
    return agents

async def get_agent_by_name(
        session: AsyncSession,
        user_id: uuid.UUID,
        name: str
) -> Optional[Agent]:
    # if not await agent_exist(user_id, session, name):
    #     return None
    statement = (
        select(Agent)
        .where(Agent.name == name)
    )
    result = await session.execute(statement)
    agent = result.scalars().first()
    return agent
