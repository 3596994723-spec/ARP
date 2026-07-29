from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin

class ConflictItem(TimestampMixin, Base):
    __tablename__ = "conflict_items"
    
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("upload_tasks.id"), nullable=False, index=True)
    statement_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("statements.id"), nullable=True)
    conflict_type: Mapped[str] = mapped_column(String(50), nullable=False)
    severity_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    subject_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    expected_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    deviation_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    data_source_info: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    source_statements: Mapped[list | None] = mapped_column(JSON, nullable=True)
    source_items_detail: Mapped[list | None] = mapped_column(JSON, nullable=True)
    detection_method: Mapped[str | None] = mapped_column(String(200), nullable=True)
    collected_at: Mapped[str | None] = mapped_column(String(50), nullable=True)
    responsible_person: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_quality_level: Mapped[str] = mapped_column(String(20), default="verified", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    verification_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[str | None] = mapped_column(String(50), nullable=True)
    verified_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_trace_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    
    task = relationship("UploadTask", back_populates="conflicts")
