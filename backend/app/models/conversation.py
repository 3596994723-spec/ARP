from datetime import datetime
from sqlalchemy import String, Integer, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin

class Conversation(TimestampMixin, Base):
    __tablename__ = "conversations"
    
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    task_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("upload_tasks.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    messages = relationship("ChatMessage", back_populates="conversation")

class ChatMessage(TimestampMixin, Base):
    __tablename__ = "chat_messages"
    
    conversation_id: Mapped[int] = mapped_column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(String, nullable=False)
    message_type: Mapped[str] = mapped_column(String(20), default="text", nullable=False)
    msg_metadata: Mapped[str | None] = mapped_column(Text, nullable=True)
    msg_citations: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    conversation = relationship("Conversation", back_populates="messages")
