from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database import crud
from app.database.database import get_db
from app.database.models import User
from app.schemas.conversation_schema import (
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationSummary,
    ConversationUpdateRequest,
    MessageCreateRequest,
    MessageResponse,
)
from app.schemas.generation_schema import GenerationRequest, GenerationResponse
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


@router.post("/{conversation_id}/generate", response_model=GenerationResponse)
def generate_in_conversation(conversation_id: int, request: GenerationRequest,
                             db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> GenerationResponse:  # generate & auto-save prompt + story
    conversation = crud.get_conversation_by_id(db, conversation_id=conversation_id, user_id=current_user.id)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")

    try:
        result = generation_service.generate_story(
            prompt=request.prompt, topic=request.topic, theme=request.theme, style=request.style,
            story_start=request.story_start, max_new_tokens=request.max_new_tokens,
            temperature=request.temperature, top_k=request.top_k, seed=request.seed,
            stop_on_eos=request.stop_on_eos, return_token_probs=request.return_token_probs,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    crud.create_message(db, conversation_id=conversation.id, role="user", content=result["prompt"])
    crud.create_message(
        db, conversation_id=conversation.id, role="assistant", content=result["generated_text"],
        generation_params=result["parameters"], token_probabilities=result["token_probabilities"],
    )
    return GenerationResponse(**result)
