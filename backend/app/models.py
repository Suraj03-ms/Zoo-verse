"""SQLAlchemy models for Zoo-Verse persistence."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('USER', 'ADMIN')", name="ck_users_role"),
        CheckConstraint("visitor_type IN ('INDIAN', 'FOREIGN')", name="ck_users_visitor_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'USER'"))
    visitor_type: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'INDIAN'"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    bookings: Mapped[list[Booking]] = relationship(back_populates="user", cascade="all, delete-orphan")
    subscriptions: Mapped[list[Subscription]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    passes: Mapped[list[Pass]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Animal(Base):
    __tablename__ = "animals"
    __table_args__ = (
        CheckConstraint("monthly_fee > 0", name="ck_animals_monthly_fee_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    species: Mapped[str] = mapped_column(String(100), nullable=False)
    monthly_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    image_url: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("TRUE"))

    subscriptions: Mapped[list[Subscription]] = relationship(back_populates="animal")


class RideSlot(Base):
    __tablename__ = "ride_slots"
    __table_args__ = (
        CheckConstraint("ride_type IN ('BUGGY', 'ELEPHANT', 'CAMEL')", name="ck_ride_slots_type"),
        CheckConstraint("price >= 0", name="ck_ride_slots_price_nonnegative"),
        CheckConstraint("max_capacity > 0", name="ck_ride_slots_capacity_positive"),
        CheckConstraint(
            "booked_count >= 0 AND booked_count <= max_capacity",
            name="ck_ride_slots_booked_count_within_capacity",
        ),
        UniqueConstraint("ride_type", "slot_date", "time_window", name="uq_ride_slots_ride_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ride_type: Mapped[str] = mapped_column(String(30), nullable=False)
    slot_date: Mapped[date] = mapped_column(Date, nullable=False)
    time_window: Mapped[str] = mapped_column(String(30), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    max_capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    booked_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))

    bookings: Mapped[list[Booking]] = relationship(back_populates="ride_slot")


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint(
            "booking_type IN ('ENTRY_TICKET', 'RIDE')", name="ck_bookings_type"
        ),
        CheckConstraint("quantity > 0", name="ck_bookings_quantity_positive"),
        CheckConstraint("domestic_adults >= 0 AND domestic_children >= 0 AND foreign_visitors >= 0", name="ck_bookings_party_counts_nonnegative"),
        CheckConstraint("total_amount >= 0", name="ck_bookings_total_nonnegative"),
        CheckConstraint("status IN ('CONFIRMED', 'CANCELLED')", name="ck_bookings_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    booking_type: Mapped[str] = mapped_column(String(30), nullable=False)
    ride_slot_id: Mapped[int | None] = mapped_column(
        ForeignKey("ride_slots.id", ondelete="SET NULL"), index=True
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    domestic_adults: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    domestic_children: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    foreign_visitors: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, server_default=text("0"))
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    visit_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'CONFIRMED'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="bookings")
    ride_slot: Mapped[RideSlot | None] = relationship(back_populates="bookings")
    passes: Mapped[list[Pass]] = relationship(back_populates="booking", cascade="all, delete-orphan")


class Subscription(Base):
    __tablename__ = "subscriptions"
    __table_args__ = (
        CheckConstraint("status IN ('ACTIVE', 'CANCELLED')", name="ck_subscriptions_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    animal_id: Mapped[int] = mapped_column(
        ForeignKey("animals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False, server_default=func.current_date())
    next_renewal_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default=text("'ACTIVE'")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="subscriptions")
    animal: Mapped[Animal] = relationship(back_populates="subscriptions")
    passes: Mapped[list[Pass]] = relationship(
        back_populates="subscription", cascade="all, delete-orphan"
    )


class Pass(Base):
    __tablename__ = "passes"
    __table_args__ = (
        CheckConstraint(
            "pass_category IN ('TICKET_PASS', 'MONTHLY_SUB_PASS')",
            name="ck_passes_category",
        ),
        CheckConstraint(
            "(booking_id IS NOT NULL AND subscription_id IS NULL AND pass_category = 'TICKET_PASS') OR "
            "(booking_id IS NULL AND subscription_id IS NOT NULL AND pass_category = 'MONTHLY_SUB_PASS')",
            name="ck_passes_parent_matches_category",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    booking_id: Mapped[int | None] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"), index=True
    )
    subscription_id: Mapped[int | None] = mapped_column(
        ForeignKey("subscriptions.id", ondelete="CASCADE"), index=True
    )
    pass_category: Mapped[str] = mapped_column(String(30), nullable=False)
    qr_token: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False, unique=True, default=uuid.uuid4
    )
    valid_until: Mapped[date] = mapped_column(Date, nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("FALSE"))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="passes")
    booking: Mapped[Booking | None] = relationship(back_populates="passes")
    subscription: Mapped[Subscription | None] = relationship(back_populates="passes")
