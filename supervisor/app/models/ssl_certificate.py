import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class SSLCertificateStatus(str, enum.Enum):
    PENDING = "pending"
    ISSUED = "issued"
    EXPIRED = "expired"


class SSLCertificate(TimestampMixin, Base):
    __tablename__ = "ssl_certificates"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[SSLCertificateStatus] = mapped_column(
        Enum(SSLCertificateStatus, name="ssl_certificate_status"),
        default=SSLCertificateStatus.PENDING,
        nullable=False,
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
