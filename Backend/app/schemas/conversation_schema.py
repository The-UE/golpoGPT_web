from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.inference_schema import TokenProbabilityStep


class ConversationCreateRequest(BaseModel):  # POST /conversations (create new chat)
    title: str = Field(default="New Story", min_length=1, max_length=200)


class ConversationUpdateRequest(BaseModel):  # PATCH /conversations/{id} (rename chat)
    title: str = Field(..., min_length=1, max_length=200)


class MessageCreateRequest(BaseModel):  # POST /conversations/{id}/messages (save a message)
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1)
    generation_params: Optional[dict[str, Any]] = None
    token_probabilities: Optional[list[TokenProbabilityStep]] = None


class MessageResponse(BaseModel):  # single saved chat message returned from SQLite
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    role: str
    content: str
    generation_params: Optional[dict[str, Any]] = None
    token_probabilities: Optional[list[TokenProbabilityStep]] = None
    created_at: datetime


class ConversationSummary(BaseModel):  # lightweight item for GET /conversations sidebar list
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class ConversationDetailResponse(BaseModel):  # GET /conversations/{id} full chat with all messages
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageResponse] = []