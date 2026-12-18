from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Card(Base):
    """One scanned business card."""

    __tablename__ = "cards"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str | None] = mapped_column(String(200), index=True)
    job_title: Mapped[str | None] = mapped_column(String(200))
    company: Mapped[str | None] = mapped_column(String(200), index=True)
    department: Mapped[str | None] = mapped_column(String(200))
    address: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    # Anything on the card that has no dedicated column: {"Registration No": "123", "NTN": "..."}
    extra: Mapped[dict] = mapped_column(JSON, default=dict)
    raw_text: Mapped[str | None] = mapped_column(Text)
    image_path: Mapped[str] = mapped_column(String(300))
    image_hash: Mapped[str] = mapped_column(String(64), index=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    extractor: Mapped[str] = mapped_column(String(80), default="unknown")
    # things a human should double-check (blurry values, invalid phone, ...)
    review: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    contacts: Mapped[list["ContactPoint"]] = relationship(
        back_populates="card", cascade="all, delete-orphan", order_by="ContactPoint.id"
    )

    @property
    def image_url(self) -> str:
        return f"/uploads/{self.image_path}"


class ContactPoint(Base):
    """Email / phone / website / social. One row per value, so a card can hold any number of them."""

    __tablename__ = "contact_points"
    __table_args__ = (Index("ix_contact_norm", "normalized"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("cards.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(20))  # email | phone | website | social
    label: Mapped[str | None] = mapped_column(String(60))  # mobile, office, fax, whatsapp, linkedin ...
    value: Mapped[str] = mapped_column(String(300))  # as shown to the user
    normalized: Mapped[str | None] = mapped_column(String(300))  # canonical form, used for duplicate detection

    card: Mapped[Card] = relationship(back_populates="contacts")
