from datetime import datetime
from sqlalchemy import String, Integer, Boolean, Float, Date, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin

class Statement(TimestampMixin, Base):
    __tablename__ = "statements"
    
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("upload_tasks.id"), nullable=False, index=True)
    file_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("upload_files.id"), nullable=True)
    statement_type: Mapped[str] = mapped_column(String(50), nullable=False)
    statement_name: Mapped[str] = mapped_column(String(100), nullable=False)
    period_start: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    period_end: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    period_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    currency_unit: Mapped[str] = mapped_column(String(20), default="元", nullable=False)
    sheet_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_start_row: Mapped[int | None] = mapped_column(Integer, nullable=True)
    data_end_row: Mapped[int | None] = mapped_column(Integer, nullable=True)
    data_start_col: Mapped[int | None] = mapped_column(Integer, nullable=True)
    data_end_col: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_items: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_balanced: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    parse_remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    task = relationship("UploadTask", back_populates="statements")
    file = relationship("UploadFile", back_populates="statements")
    financial_items = relationship("FinancialItem", back_populates="statement")
