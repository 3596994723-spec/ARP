from sqlalchemy import String, Integer, Float, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.mixins import TimestampMixin

class Citation(TimestampMixin, Base):
    __tablename__ = "citations"
    
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("upload_tasks.id"), nullable=False, index=True)
    report_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("reports.id"), nullable=True)
    citation_no: Mapped[str] = mapped_column(String(20), nullable=False)
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)
    target_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    chapter_no: Mapped[str | None] = mapped_column(String(20), nullable=True)
    source_item_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_metric_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_audit_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    context_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    confidence_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_chain: Mapped[list | None] = mapped_column(Text, nullable=True)
