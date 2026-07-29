from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base
from app.models.mixins import TimestampMixin

class MetricsResult(TimestampMixin, Base):
    __tablename__ = "metrics_results"
    
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("upload_tasks.id"), nullable=False, index=True)
    metric_code: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False)
    metric_category: Mapped[str] = mapped_column(String(50), nullable=False)
    metric_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    metric_unit: Mapped[str] = mapped_column(String(20), default="", nullable=False)
    display_value: Mapped[str | None] = mapped_column(String(100), nullable=True)
    previous_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    yoy_change: Mapped[float | None] = mapped_column(Float, nullable=True)
    industry_avg: Mapped[float | None] = mapped_column(Float, nullable=True)
    evaluation_level: Mapped[str] = mapped_column(String(20), default="unknown", nullable=False)
    health_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    evaluation_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    formula_desc: Mapped[str | None] = mapped_column(String(500), nullable=True)
    calculation_status: Mapped[str] = mapped_column(String(20), default="success", nullable=False)
    calc_error_msg: Mapped[str | None] = mapped_column(Text, nullable=True)
    calculation_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_key_metric: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    data_source_info: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    source_statements: Mapped[list | None] = mapped_column(JSON, nullable=True)
    source_items_detail: Mapped[list | None] = mapped_column(JSON, nullable=True)
    calculation_method: Mapped[str | None] = mapped_column(String(200), nullable=True)
    collected_at: Mapped[str | None] = mapped_column(String(50), nullable=True)
    responsible_person: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_quality_level: Mapped[str] = mapped_column(String(20), default="verified", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    verification_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified_at: Mapped[str | None] = mapped_column(String(50), nullable=True)
    verified_by: Mapped[str | None] = mapped_column(String(100), nullable=True)
    data_trace_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    
    task = relationship("UploadTask", back_populates="metrics")
