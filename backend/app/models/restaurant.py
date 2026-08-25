import uuid
from datetime import datetime, time

from sqlalchemy import DateTime, Numeric, String, Text, Time, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    tagline: Mapped[str | None] = mapped_column(String(180))
    business_phone: Mapped[str] = mapped_column(String(32), nullable=False)
    whatsapp_account_id: Mapped[str | None] = mapped_column(String(120))
    whatsapp_phone_number_id: Mapped[str | None] = mapped_column(String(120))
    whatsapp_access_token: Mapped[str | None] = mapped_column(Text)
    whatsapp_connected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    logo_object_key: Mapped[str | None] = mapped_column(String(255))
    primary_color: Mapped[str] = mapped_column(String(7), default="#C45C26")
    secondary_color: Mapped[str] = mapped_column(String(7), default="#1F3D2B")
    font_choice: Mapped[str | None] = mapped_column(String(40), default="plus-jakarta")
    custom_domain: Mapped[str | None] = mapped_column(String(255))
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")
    high_spender_threshold: Mapped[float] = mapped_column(Numeric(12, 2), default=5000)
    quiet_hours_start: Mapped[time | None] = mapped_column(Time)
    quiet_hours_end: Mapped[time | None] = mapped_column(Time)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    users: Mapped[list["User"]] = relationship(back_populates="restaurant")  # noqa: F821
    customers: Mapped[list["Customer"]] = relationship(back_populates="restaurant")  # noqa: F821
    campaigns: Mapped[list["Campaign"]] = relationship(back_populates="restaurant")  # noqa: F821
