import asyncio
import json
import threading
import uuid
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.api.routes.generation import _STREAM_END, _next_or_end, _validate_stream_event, ndjson_stream_from_sync
from app.database import crud
from app.database.database import SessionLocal, get_db
from app.database.models import User
from app.schemas.conversation_schema import (
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationSummary,
    ConversationUpdateRequest,
    MessageCreateRequest,
    MessageResponse,
)
from app.schemas.generation_schema import GenerationRequest
from app.services.generation_service import generation_service

router = APIRouter(prefix="/conversations", tags=["Conversations"])  # all routes require JWT & scope to current_user


@router.post("", response_model=ConversationSummary, status_code=status.HTTP_201_CREATED)
def create_conversation(request: ConversationCreateRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> ConversationSummary:  # create new chat
    conversation = crud.create_conversation(db, user_id=current_user.id, title=request.title)
    return ConversationSummary(
        id=conversation.id, title=conversation.title,
        created_at=conversation.created_at, updated_at=conversation.updated_at, message_count=0,
    )


@router.get("", response_model=list[ConversationSummary])
def list_conversations(limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0),
                       db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[ConversationSummary]:  # list user's chats
    conversations = crud.get_user_conversations(db, user_id=current_user.id, limit=limit, offset=offset)
    return [
        ConversationSummary(
            id=conv.id, title=conv.title, created_at=conv.created_at,
            updated_at=conv.updated_at, message_count=crud.count_conversation_messages(db, conv.id),
        )
        for conv in conversations
    ]


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(conversation_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> ConversationDetailResponse:  # get chat + messages
    conversation = crud.get_conversation_by_id(db, conversation_id=conversation_id, user_id=current_user.id)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return ConversationDetailResponse.model_validate(conversation)


@router.patch("/{conversation_id}", response_model=ConversationSummary)
def rename_conversation(conversation_id: int, request: ConversationUpdateRequest,
                        db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> ConversationSummary:  # rename owned chat
    conversation = crud.update_conversation_title(db, conversation_id=conversation_id, user_id=current_user.id, new_title=request.title)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return ConversationSummary(
        id=conversation.id, title=conversation.title, created_at=conversation.created_at,
        updated_at=conversation.updated_at, message_count=crud.count_conversation_messages(db, conversation.id),
    )


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> Response:  # delete owned chat + cascade messages
    deleted = crud.delete_conversation(db, conversation_id=conversation_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{conversation_id}/messages", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
def add_message(conversation_id: int, request: MessageCreateRequest,
                db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> MessageResponse:  # save message in owned chat
    conversation = crud.get_conversation_by_id(db, conversation_id=conversation_id, user_id=current_user.id)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")

    serialized_probs = [step.model_dump() for step in request.token_probabilities] if request.token_probabilities is not None else None
    message = crud.create_message(
        db, conversation_id=conversation.id, role=request.role, content=request.content,
        generation_params=request.generation_params, token_probabilities=serialized_probs,
    )
    return MessageResponse.model_validate(message)


@router.post("/{conversation_id}/generate")
async def generate_in_conversation(conversation_id: int, request: GenerationRequest, http_request: Request,
                                   db: Session = Depends(get_db),
                                   current_user: User = Depends(get_current_user)) -> StreamingResponse:  # stream story & auto-save prompt + story (even partial on stop)
    conversation = crud.get_conversation_by_id(db, conversation_id=conversation_id, user_id=current_user.id)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")

    request_id = uuid.uuid4().hex
    stop_event = threading.Event()
    conv_id = conversation.id

    sync_gen = generation_service.stream_story(
        prompt=request.prompt, topic=request.topic, theme=request.theme, style=request.style,
        story_start=request.story_start, max_new_tokens=request.max_new_tokens,
        temperature=request.temperature, top_k=request.top_k, seed=request.seed,
        stop_on_eos=request.stop_on_eos, return_token_probs=request.return_token_probs,
        stop_event=stop_event, request_id=request_id,
    )

    try:
        first_event = await asyncio.to_thread(_next_or_end, sync_gen)
    except RuntimeError as exc:
        sync_gen.close()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ValueError as exc:
        sync_gen.close()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    validated_first = _validate_stream_event(first_event) if first_event is not _STREAM_END else None
    state: dict[str, Any] = {
        "prompt": validated_first["prompt"] if validated_first else "",
        "params": validated_first["parameters"] if validated_first else None,
        "chunks": [],
        "probs": [],
        "saved": False,
    }

    def track_event(ev: dict[str, Any]) -> None:
        if ev.get("type") == "token":
            if ev.get("text"):
                state["chunks"].append(ev["text"])
            if ev.get("token_probability") is not None:
                state["probs"].append(ev["token_probability"])

    def persist_messages() -> None:  # save prompt + generated (or partial stopped) story once stream ends
        if state["saved"] or not state["prompt"]:
            return
        state["saved"] = True
        full_text = state["prompt"] + "".join(state["chunks"])
        token_probs = state["probs"] if request.return_token_probs and state["probs"] else None
        with SessionLocal() as save_db:
            crud.create_message(save_db, conversation_id=conv_id, role="user", content=state["prompt"])
            if state["chunks"]:
                crud.create_message(
                    save_db, conversation_id=conv_id, role="assistant", content=full_text,
                    generation_params=state["params"], token_probabilities=token_probs,
                )

    async def body() -> AsyncIterator[str]:
        if validated_first is not None:
            yield json.dumps(validated_first, ensure_ascii=False) + "\n"
        async for line in ndjson_stream_from_sync(http_request, stop_event, sync_gen, on_event=track_event, on_finish=persist_messages):
            yield line

    return StreamingResponse(body(), media_type="application/x-ndjson", headers={"X-Request-Id": request_id})
