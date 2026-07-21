from datetime import datetime
from sqlalchemy import String, Integer, DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin

class RiskReport(TimestampMixin, Base):
    __tablename__ = "risk_reports"
    
    task_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("upload_tasks.id"), nullable=True)
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    report_no: Mapped[str | None] = mapped_column(String(50), nullable=True)
    report_title: Mapped[str | None] = mapped_column(String(300), nullable=True)
    company_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    report_period: Mapped[str | None] = mapped_column(String(50), nullable=True)
    industry_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    overall_risk_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    total_risks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    high_risk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    medium_risk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    low_risk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    generated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    
    categories = relationship("RiskCategory", back_populates="report")
    items = relationship("RiskItem", back_populates="report")

class RiskCategory(TimestampMixin, Base):
    __tablename__ = "risk_categories"
    
    report_id: Mapped[int] = mapped_column(Integer, ForeignKey("risk_reports.id"), nullable=False, index=True)
    parent_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("risk_categories.id"), nullable=True)
    category_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    category_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    risk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    report = relationship("RiskReport", back_populates="categories")
    children = relationship("RiskCategory", backref="parent", remote_side="RiskCategory.id")

class RiskItem(TimestampMixin, Base):
    __tablename__ = "risk_items"
    
    report_id: Mapped[int] = mapped_column(Integer, ForeignKey("risk_reports.id"), nullable=False, index=True)
    category_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("risk_categories.id"), nullable=True)
    item_code: Mapped[str | None] = mapped_column(String(50), nullable=True)
    item_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(20), nullable=True)
    risk_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    data_table: Mapped[dict | list | None] = mapped_column(Text, nullable=True)
    analysis_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggestion: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_citations: Mapped[list | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    report = relationship("RiskReport", back_populates="items")
