from sqlalchemy import String, Integer, Text, ForeignKey, Boolean, Float, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin


class UserProfile(TimestampMixin, Base):
    """用户画像模型 - 存储用户的行业、角色、分析偏好等信息"""
    
    __tablename__ = "user_profiles"
    
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True)
    
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    role: Mapped[str | None] = mapped_column(String(50), nullable=True)
    company_size: Mapped[str | None] = mapped_column(String(50), nullable=True)
    
    analysis_preferences: Mapped[str | None] = mapped_column(JSON, nullable=True)
    
    communication_style: Mapped[str | None] = mapped_column(String(20), default="professional", nullable=True)
    detail_level: Mapped[str | None] = mapped_column(String(20), default="balanced", nullable=True)
    
    frequently_used_metrics: Mapped[str | None] = mapped_column(JSON, nullable=True)
    
    total_conversations: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_reports_generated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_tools_called: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    last_active_at: Mapped[str | None] = mapped_column(String(50), nullable=True)
    
    preferences_updated_at: Mapped[str | None] = mapped_column(String(50), nullable=True)
    
    user = relationship("User", back_populates="profile")


class UserMemory(TimestampMixin, Base):
    """用户长期记忆模型 - 存储跨会话的用户记忆"""
    
    __tablename__ = "user_memories"
    
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    memory_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    source_conversation_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("conversations.id"), nullable=True)
    
    importance: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    
    tags: Mapped[str | None] = mapped_column(JSON, nullable=True)
    
    embedding: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    access_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_accessed_at: Mapped[str | None] = mapped_column(String(50), nullable=True)
    
    mem_metadata: Mapped[str | None] = mapped_column("mem_metadata", JSON, nullable=True)
    
    user = relationship("User", back_populates="memories")


class UserConversationSummary(TimestampMixin, Base):
    """会话摘要模型 - 存储每个会话的摘要，用于长期记忆检索"""
    
    __tablename__ = "user_conversation_summaries"
    
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    conversation_id: Mapped[int] = mapped_column(Integer, ForeignKey("conversations.id"), nullable=False, unique=True, index=True)
    
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    
    key_topics: Mapped[str | None] = mapped_column(JSON, nullable=True)
    
    key_findings: Mapped[str | None] = mapped_column(JSON, nullable=True)
    
    user_intent: Mapped[str | None] = mapped_column(String(200), nullable=True)
    
    embedding: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    message_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    
    user = relationship("User", back_populates="conversation_summaries")
