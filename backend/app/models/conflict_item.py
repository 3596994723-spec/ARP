from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, Text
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
    
    task = relationship("UploadTask", back_populates="conflicts")
