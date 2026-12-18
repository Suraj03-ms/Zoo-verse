"""PostgreSQL integration test for the last-seat race condition.

Run with TEST_DATABASE_URL=postgresql+psycopg://... pytest backend/tests.
SQLite does not implement SELECT FOR UPDATE, so this integration test is
skipped unless a PostgreSQL test database is explicitly configured.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.models import Base, Booking, RideSlot, User
from app.schemas import BookingCreate
from app.services.booking_service import create_booking


DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not DATABASE_URL or not DATABASE_URL.startswith("postgresql"),
    reason="Set TEST_DATABASE_URL to PostgreSQL to exercise row-level locking",
)


def test_two_users_cannot_book_the_last_seat():
    engine = create_engine(DATABASE_URL, pool_size=5, max_overflow=0)
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, expire_on_commit=False)
    marker = uuid4().hex[:10]
    with sessions.begin() as db:
        users = [
            User(full_name=f"Race {marker} A", email=f"{marker}-a@example.test", password_hash="x"),
            User(full_name=f"Race {marker} B", email=f"{marker}-b@example.test", password_hash="x"),
        ]
        db.add_all(users)
        db.flush()
        user_ids = [user.id for user in users]
        slot = RideSlot(
            ride_type="BUGGY", slot_date=date.today(), time_window=f"{marker}",
            price=Decimal("8.00"), max_capacity=1, booked_count=0,
        )
        db.add(slot)
        db.flush()
        slot_id = slot.id

    gate = Barrier(2)

    def attempt(user_id: int) -> str:
        with sessions() as db:
            user = db.get(User, user_id)
            gate.wait(timeout=5)
            try:
                create_booking(
                    db,
                    user,
                    BookingCreate(booking_type="RIDE", visit_date=date.today(), quantity=1, ride_slot_id=slot_id),
                )
                return "booked"
            except Exception:
                db.rollback()
                return "full"

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(attempt, user_ids))
    with sessions() as db:
        slot = db.get(RideSlot, slot_id)
        count = db.scalar(select(func.count(Booking.id)).where(Booking.ride_slot_id == slot_id))
        assert outcomes.count("booked") == 1
        assert count == 1
        assert slot.booked_count == 1
        db.query(Booking).filter(Booking.ride_slot_id == slot_id).delete(synchronize_session=False)
        db.query(RideSlot).filter(RideSlot.id == slot_id).delete(synchronize_session=False)
        db.query(User).filter(User.id.in_(user_ids)).delete(synchronize_session=False)
        db.commit()
    engine.dispose()
