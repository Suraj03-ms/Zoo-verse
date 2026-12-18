"""Ticket price and all-or-nothing three-ride combo coverage."""

from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.models import Base, Booking, Pass, RideSlot, User
from app.pricing import entry_total, ride_total
from app.schemas import RideComboCreate
from app.services.booking_service import create_ride_combo


def test_indian_rupee_ticket_and_ride_prices():
    assert entry_total(1, 1, 1) == Decimal("280.00")
    assert ride_total("BUGGY", 1, 1) == Decimal("480.00")
    assert ride_total("ELEPHANT", 1, 1) == Decimal("320.00")
    assert ride_total("CAMEL", 1, 1) == Decimal("320.00")


def test_three_ride_combo_applies_discount_and_creates_three_passes():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        user = User(full_name="Combo Guest", email="combo@example.test", password_hash="x")
        slots = [
            RideSlot(ride_type=ride, slot_date=date.today(), time_window="10:00 AM", price=price, max_capacity=4)
            for ride, price in (("BUGGY", Decimal("120.00")), ("ELEPHANT", Decimal("80.00")), ("CAMEL", Decimal("80.00")))
        ]
        db.add_all([user, *slots])
        db.flush()
        request = RideComboCreate(
            visit_date=date.today(),
            buggy_slot_id=slots[0].id,
            elephant_slot_id=slots[1].id,
            camel_slot_id=slots[2].id,
            domestic_adults=1,
            foreign_visitors=1,
        )

        bookings = create_ride_combo(db, user, request)

        assert len(bookings) == 3
        assert sum((booking.total_amount for booking in bookings), Decimal("0.00")) == Decimal("952.00")
        assert sum((booking.discount_amount for booking in bookings), Decimal("0.00")) == Decimal("168.00")
        assert {booking.quantity for booking in bookings} == {2}
        assert {slot.booked_count for slot in slots} == {2}
        assert len(db.scalars(select(Pass).where(Pass.user_id == user.id)).all()) == 3
        assert len(db.scalars(select(Booking).where(Booking.user_id == user.id)).all()) == 3

    engine.dispose()


def test_combo_validation_rejects_duplicate_slots():
    with pytest.raises(ValueError, match="different time slot"):
        RideComboCreate(
            visit_date=date.today(),
            buggy_slot_id=1,
            elephant_slot_id=1,
            camel_slot_id=3,
            domestic_adults=1,
        )
