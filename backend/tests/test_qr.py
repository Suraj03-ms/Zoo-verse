"""Pass validation tests for one-time use and expiry."""

from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Pass, User
from app.services.qr_service import validate_pass


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


def make_pass(db: Session, valid_until: date):
    user = User(full_name="Test Visitor", email=f"{uuid4()}@test.local", password_hash="not-used", role="USER")
    db.add(user)
    db.flush()
    item = Pass(
        user_id=user.id,
        pass_category="MONTHLY_SUB_PASS",
        subscription_id=1,
        valid_until=valid_until,
        qr_token=uuid4(),
    )
    # A pass must have a real parent subscription, so use a booking pass instead.
    item.pass_category = "TICKET_PASS"
    item.subscription_id = None
    item.booking_id = None
    # Build a valid standalone pass via a booking record.
    from app.models import Booking

    booking = Booking(user_id=user.id, booking_type="ENTRY_TICKET", quantity=1, total_amount=Decimal("25.00"), visit_date=valid_until)
    db.add(booking)
    db.flush()
    item.booking_id = booking.id
    db.add(item)
    db.commit()
    return item


def test_pass_can_be_used_only_once(db):
    item = make_pass(db, date.today() + timedelta(days=1))
    token = item.qr_token

    consumed = validate_pass(db, token)
    db.commit()
    assert consumed.is_used is True

    with pytest.raises(HTTPException) as error:
        validate_pass(db, token)
    assert error.value.status_code == 409


def test_expired_pass_is_rejected(db):
    item = make_pass(db, date.today() - timedelta(days=1))
    with pytest.raises(HTTPException) as error:
        validate_pass(db, item.qr_token)
    assert error.value.status_code == 410
