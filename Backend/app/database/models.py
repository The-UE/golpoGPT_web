from datetime import datetime,timezone
from typing import Optional,Any

from sqlalchemy import Boolean,DateTime,ForeignKey,Integer,JSON,String,Text
from sqlalchemy.orm import Mapped,mapped_column,relationship

from app.database.database import Base



def _utc_now()->datetime: return datetime.now(timezone.utc)


class User(Base):
    __tablename__="users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)


    conversations:Mapped[list["Conversation"]]=relationship(back_populates="user",cascade="all,delete-orphan")


    def __repr__(self)->str:
        return f"<User id={self.id} username={self.username!r}>"
         


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int]=mapped_column(Integer,primary_key=True,autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), default="New Story", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),default=_utc_now,onupdate=_utc_now,nullable=False)
    
    user: Mapped["User"]=relationship(back_populates="conversations")
    messages:Mapped[list["Message"]]=relationship(back_populates="conversation",cascade="all, delete-orphan",order_by="Message.created_at")

    def __repr__(self) ->str:
        return f"<Conversation id={self.id} user_id={self.user_id} title={self.title!r}>"


class Message(Base):
    __tablename__ ="messages"

    id: Mapped[int] = mapped_column(Integer,primary_key=True,autoincrement=True)
    conversation_id: Mapped[int] = mapped_column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), index=True, nullable=False)
    role: Mapped[str] = mapped_column(String(20),nullable=False)
    content: Mapped[str] =mapped_column(Text,nullable=False)
    generation_params: Mapped[Optional[dict[str, Any]]] = mapped_column(JSON, nullable=True)
    token_probabilities: Mapped[Optional[list[dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


    def __repr__(self) -> str:
        return f"<Message id={self.id} conversation_id={self.conversation_id} role={self.role!r}>"