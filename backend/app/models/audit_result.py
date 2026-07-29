from datetime import datetime
from sqlalchemy import String, Integer, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin

class AuditResult(TimestampMixin, Base):
    __tablename__ = "audit_results"
    
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("upload_tasks.id"), nullable=False, index=True)
    rule_code: Mapped[str] = mapped_column(String(20), nullable=False)
    rule_name: Mapped[str] = mapped_column(String(200), nullable=False)
    rule_category: Mapped[str | None] = mapped_column(String(50), nullable=True)
    check_status: Mapped[str] = mapped_column(String(20), nullable=False)
    severity_level: Mapped[str] = mapped_column(String(20), default="info", nullable=False)
    expected_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    deviation_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    deviation_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    threshold_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    check_formula: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_blocking: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    analysis_conclusion: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggestion: Mapped[str | None] = mapped_column(Text, nullable=True)
    related_items: Mapped[list | None] = mapped_column(JSON, nullable=True)
    checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    
    data_source_info: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    source_statements: Mapped[list | None] = mapped_column(JSON, nullable=True)
    source_items_detail: Mapped[list | None] = mapped_column(JSON, nullable=True)
    check_method: Mapped[str | None] = mapped_column(String(200), nullable=True)
    collected_at: Mapped[str | None] = mapped_column(String(50), nullable=True)
    responsible_person: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_quality_level: Mapped[str] = mapped_column(String(20), default="verified", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    verification_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[str | None] = mapped_column(String(50), nullable=True)
    verified_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_trace_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    
    task = relationship("UploadTask", back_populates="audits")
