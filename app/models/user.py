"""User model."""
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.run import Run


class User(Base):
    """User account for the running platform."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    garmin_key_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    garmin_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    garmin_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    garmin_token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # How far an unfinished import got.
    garmin_next_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Garmin asked us to wait until then.
    garmin_retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    runs: Mapped[list["Run"]] = relationship("Run", back_populates="user", cascade="all, delete-orphan")
