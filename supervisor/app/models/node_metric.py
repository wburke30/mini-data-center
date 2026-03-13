from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class NodeMetric(TimestampMixin, Base):
    __tablename__ = "node_metrics"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id"), nullable=False, index=True)
    metric_name: Mapped[str] = mapped_column(String(100), nullable=False)
    metric_value: Mapped[float] = mapped_column(Float, nullable=False)
    metric_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    service_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
