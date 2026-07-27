from datetime import datetime
from sqlalchemy import String, Integer, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin

class Report(TimestampMixin, Base):
    __tablename__ = "reports"
    
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("upload_tasks.id"), nullable=False, index=True)
    report_no: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    report_title: Mapped[str] = mapped_column(String(300), nullable=False)
    report_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    report_type: Mapped[str] = mapped_column(String(20), default="standard", nullable=False)
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    file_format: Mapped[str] = mapped_column(String(20), default="docx", nullable=False)
    total_words: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_citations: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    generation_status: Mapped[str] = mapped_column(String(20), default="completed", nullable=False)
    is_llm_polished: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    llm_model_used: Mapped[str | None] = mapped_column(String(50), nullable=True)
    generation_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    quality_issues: Mapped[list | None] = mapped_column(JSON, nullable=True)
    report_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    report_content: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    generated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    downloaded_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_downloaded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    
    task = relationship("UploadTask", back_populates="reports")
