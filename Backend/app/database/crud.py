from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import Conversation, Message, User

VALID_MESSAGE_ROLES = {"user", "assistant"}


# ---------------- User CRUD ----------------

def create_user(db: Session, username: str, email: str, hashed_password: str) -> User:  # insert new user row
    clean_username = username.strip()
    clean_email = email.strip().lower()
    if not clean_username or not clean_email or not hashed_password:
        raise ValueError("username, email, and hashed_password must not be empty.")

    user = User(username=clean_username, email=clean_email, hashed_password=hashed_password)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:  # lookup user by primary key (used by JWT auth)
    return db.get(User, user_id)


def get_user_by_username(db: Session, username: str) -> Optional[User]:  # lookup user by username
    stmt = select(User).where(User.username == username.strip())
    return db.scalar(stmt)


def get_user_by_email(db: Session, email: str) -> Optional[User]:  # lookup user by email (case-insensitive)
    stmt = select(User).where(User.email == email.strip().lower())
    return db.scalar(stmt)


# ---------------- Conversation CRUD ----------------

def create_conversation(db: Session, user_id: int, title: str = "New Story") -> Conversation:  # create chat for user
    clean_title = title.strip() or "New Story"
    conversation = Conversation(user_id=user_id, title=clean_title)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


def get_conversation_by_id(db: Session, conversation_id: int, user_id: int) -> Optional[Conversation]:  # fetch user's own chat
    stmt = select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id)
    return db.scalar(stmt)


def get_user_conversations(db: Session, user_id: int, limit: int = 50, offset: int = 0) -> list[Conversation]:  # list user's chats (newest first)
    limit = max(1, min(limit, 500))
    offset = max(0, offset)
    stmt = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


def update_conversation_title(db: Session, conversation_id: int, user_id: int, new_title: str) -> Optional[Conversation]:  # rename user's own chat
    conversation = get_conversation_by_id(db, conversation_id=conversation_id, user_id=user_id)
    if conversation is None:
        return None

    conversation.title = new_title.strip() or "New Story"
    conversation.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(conversation)
    return conversation


def delete_conversation(db: Session, conversation_id: int, user_id: int) -> bool:  # delete user's own chat + cascade messages
    conversation = get_conversation_by_id(db, conversation_id=conversation_id, user_id=user_id)
    if conversation is None:
        return False

    db.delete(conversation)
    db.commit()
    return True


# ---------------- Message CRUD ----------------

def create_message(
    db: Session,
    conversation_id: int,
    role: str,
    content: str,
    generation_params: Optional[dict[str, Any]] = None,
    token_probabilities: Optional[list[dict[str, Any]]] = None,
) -> Message:  # save user/assistant message & bump parent chat updated_at
    if role not in VALID_MESSAGE_ROLES:
        raise ValueError(f"Invalid role {role!r}. Must be one of {sorted(VALID_MESSAGE_ROLES)}.")
    if not content or not content.strip():
        raise ValueError("Message content cannot be empty.")

    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        generation_params=generation_params,
        token_probabilities=token_probabilities,
    )
    db.add(message)

    parent = db.get(Conversation, conversation_id)
    if parent is not None:
        parent.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(message)
    return message


def get_conversation_messages(db: Session, conversation_id: int, limit: int = 200, offset: int = 0) -> list[Message]:  # fetch chat messages (oldest first)
    limit = max(1, min(limit, 500))
    offset = max(0, offset)
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
        .limit(limit)
        .offset(offset)
    )
    return list(db.scalars(stmt).all())


def count_conversation_messages(db: Session, conversation_id: int) -> int:  # total message count for a chat
    stmt = select(func.count(Message.id)).where(Message.conversation_id == conversation_id)
    return int(db.scalar(stmt) or 0)
