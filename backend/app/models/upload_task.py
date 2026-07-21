from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin

class UploadTask(TimestampMixin, Base):
    __tablename__ = "upload_tasks"
    
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    task_no: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    task_name: Mapped[str] = mapped_column(String(200), nullable=False)
    report_period: Mapped[str | None] = mapped_column(String(50), nullable=True)
    company_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    industry_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    task_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    current_stage: Mapped[str | None] = mapped_column(String(50), nullable=True)
    progress_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    
    files = relationship("UploadFile", back_populates="task")
    statements = relationship("Statement", back_populates="task")
    financial_items = relationship("FinancialItem", back_populates="task")
    metrics = relationship("MetricsResult", back_populates="task")
    audits = relationship("AuditResult", back_populates="task")
    conflicts = relationship("ConflictItem", back_populates="task")
    reports = relationship("Report", back_populates="task")
