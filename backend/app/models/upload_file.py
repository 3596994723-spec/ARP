from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin

class UploadFile(TimestampMixin, Base):
    __tablename__ = "upload_files"
    
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("upload_tasks.id"), nullable=False, index=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    file_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    statement_type_hint: Mapped[str | None] = mapped_column(String(50), nullable=True)
    parse_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    parse_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    sheet_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, nullable=False)
    
    task = relationship("UploadTask", back_populates="files")
    statements = relationship("Statement", back_populates="file")
