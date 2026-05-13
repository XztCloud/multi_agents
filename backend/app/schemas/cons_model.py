from typing import List, Literal
from pydantic import BaseModel, Field

from app.schemas.db_model import ConversationPublic, MessagePublic


# class Message(BaseModel):
#   id: str
#   sender: Literal['user', 'ai']
#   content: str
#   time: str


# class Conversation(BaseModel):
#   id: str
#   title: str
#   time: str
#   isActive: bool
#   messages: List[Message]

class BaseResponse(BaseModel):
    status: Literal["success", "failed"] = Field(description="The status of the translation request")
    message: str = Field(description='错误消息')


class ConversationsResponse(BaseResponse):
    conversations: List[ConversationPublic] | None = Field(description="返回选择的历史会话列表")
    num: int = Field(description='所有会话数')
    # track_id: str = Field(description="The unique identifier for the translation request, used for tracking and retrieval of results")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "conversations": [{
                   "id": '97efb698-3876-41fb-8510-1fa26126301e',
                   "title": '文本翻译成文言文',
                   'created_at': '2026-03-16T09:02:39.123Z',
                },
                {
                    "id": '87efb698-9527-383b-64b7-33c861263013',
                    "title": '询问名称',
                    'created_at': '2026-03-16T09:05:40.456Z',
                }],
                "message": "success",
                "num": 2
                # "track_id": "123e4567-e89b-12d3-a456-426614174000"
            }
        }


class MessagesResponse(BaseResponse):
    messages: List[MessagePublic] | None = Field(description="返回历史会话列表")
    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                'messages': [
                    {
                        'id': '37efb698-3876-41fb-8510-1fa26126301b',
                        'sender': 'user',
                        'content': '帮我把下面这段话翻译成文言文， 原文: 今天天气不错，万里无云，适合出去玩。',
                        'created_at': '2026-03-16T09:02:39.123Z',
                    },
                    {
                        'id': '17efb698-3876-41fb-8510-1fa261263012',
                        'sender': 'ai',
                        'content': '且夫今日之景，碧空如洗，纤云不染，诚适适意于外也。',
                        'created_at': '2026-03-16T09:02:40.456Z',
                    }
                ],
                "message": "success",
                # "track_id": "123e4567-e89b-12d3-a456-426614174000"
            }
        }