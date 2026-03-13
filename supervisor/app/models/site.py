import enum

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class SiteStatus(str, enum.Enum):
    PROVISIONING = "provisioning"
    ACTIVE = "active"
    FAILED = "failed"


class SiteMetaStatus(str, enum.Enum):
    PENDING = "pending"
    READY = "ready"


class Site(TimestampMixin, Base):
    __tablename__ = "sites"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), nullable=False, index=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("nodes.id"), nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    status: Mapped[SiteStatus] = mapped_column(
        Enum(SiteStatus, name="site_status"), default=SiteStatus.PROVISIONING, nullable=False
    )
    dns_status: Mapped[SiteMetaStatus] = mapped_column(
        Enum(SiteMetaStatus, name="site_meta_status"),
        default=SiteMetaStatus.PENDING,
        nullable=False,
    )
    ssl_status: Mapped[SiteMetaStatus] = mapped_column(
        Enum(SiteMetaStatus, name="site_meta_status"),
        default=SiteMetaStatus.PENDING,
        nullable=False,
    )
    monitoring_status: Mapped[SiteMetaStatus] = mapped_column(
        Enum(SiteMetaStatus, name="site_meta_status"),
        default=SiteMetaStatus.PENDING,
        nullable=False,
    )
    backups_status: Mapped[SiteMetaStatus] = mapped_column(
        Enum(SiteMetaStatus, name="site_meta_status"),
        default=SiteMetaStatus.PENDING,
        nullable=False,
    )
