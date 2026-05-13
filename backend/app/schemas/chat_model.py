from typing import Literal, Optional
from pydantic import BaseModel, Field


class TranslationResponse(BaseModel):
    status: Literal["success", "error"] = Field(description="The status of the translation request")
    message: Optional[str] = Field(description="An optional message providing additional information about the translation result")
    track_id: str = Field(description="The unique identifier for the translation request, used for tracking and retrieval of results")

    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "message": "Translation request received and is being processed.",
                "track_id": "123e4567-e89b-12d3-a456-426614174000"
            }
        }


class TranslationInfo(BaseModel):
    conversation_id: str
    pre_fix: Optional[str] = Field(default='chat_user:')
    original_text: str = Field(description="The original text that was submitted for translation")
    target_style: Optional[str] = Field(description="The style or tone that the translation should adhere to, if applicable")
