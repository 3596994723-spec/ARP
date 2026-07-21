from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin

class FinancialItem(TimestampMixin, Base):
    __tablename__ = "financial_items"
    
    statement_id: Mapped[int] = mapped_column(Integer, ForeignKey("statements.id"), nullable=False, index=True)
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("upload_tasks.id"), nullable=False, index=True)
    subject_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    subject_name_raw: Mapped[str] = mapped_column(String(200), nullable=False)
    subject_name_std: Mapped[str | None] = mapped_column(String(200), nullable=True)
    subject_category: Mapped[str | None] = mapped_column(String(50), nullable=True)
    original_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    normalized_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    period_value: Mapped[str] = mapped_column(String(20), default="current", nullable=False)
    row_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    col_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cell_address: Mapped[str | None] = mapped_column(String(20), nullable=True)
    line_no: Mapped[str | None] = mapped_column(String(20), nullable=True)
    mapping_source: Mapped[str] = mapped_column(String(20), default="auto", nullable=False)
    mapping_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_calculated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    formula_expr: Mapped[str | None] = mapped_column(String(500), nullable=True)
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    statement = relationship("Statement", back_populates="financial_items")
    task = relationship("UploadTask", back_populates="financial_items")
