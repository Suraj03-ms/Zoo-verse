"""Admin report aggregation, role protection, and user ownership checks."""

from datetime import date, timedelta
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import create_access_token
from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models import Animal, Booking, Pass, RideSlot, Subscription, User


@pytest.fixture
def report_client():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)
    marker = uuid4().hex[:10]
    with TestSession.begin() as db:
        admin = User(full_name="Report Admin", email=f"admin-{marker}@example.com", password_hash="x", role="ADMIN")
        visitor = User(full_name="Report Visitor", email=f"visitor-{marker}@example.com", password_hash="x", role="USER")
        other = User(full_name="Other Visitor", email=f"other-{marker}@example.com", password_hash="x", role="USER")
        animal = Animal(name="Milo", species="Lion", monthly_fee=Decimal("18.00"), is_active=True)
        slot = RideSlot(
            ride_type="BUGGY", slot_date=date.today() + timedelta(days=2),
            time_window="10:00 AM - 10:30 AM", price=Decimal("8.00"),
            max_capacity=4, booked_count=2,
        )
        db.add_all([admin, visitor, other, animal, slot])
        db.flush()
        ride = Booking(
            user_id=visitor.id, booking_type="RIDE", ride_slot_id=slot.id, quantity=2,
            total_amount=Decimal("16.00"), visit_date=slot.slot_date, status="CONFIRMED",
        )
        entry = Booking(
            user_id=visitor.id, booking_type="ENTRY_TICKET", quantity=3,
            total_amount=Decimal("75.00"), visit_date=slot.slot_date, status="CONFIRMED",
        )
        other_entry = Booking(
            user_id=other.id, booking_type="ENTRY_TICKET", quantity=1,
            total_amount=Decimal("25.00"), visit_date=slot.slot_date, status="CONFIRMED",
        )
        subscription = Subscription(
            user_id=visitor.id, animal_id=animal.id, start_date=date.today(),
            next_renewal_date=date.today() + timedelta(days=30), status="ACTIVE",
        )
        db.add_all([ride, entry, other_entry, subscription])
        db.flush()
        db.add_all([
            Pass(user_id=visitor.id, booking_id=ride.id, pass_category="TICKET_PASS", valid_until=slot.slot_date),
            Pass(user_id=visitor.id, booking_id=entry.id, pass_category="TICKET_PASS", valid_until=slot.slot_date),
            Pass(user_id=other.id, booking_id=other_entry.id, pass_category="TICKET_PASS", valid_until=slot.slot_date),
            Pass(user_id=visitor.id, subscription_id=subscription.id, pass_category="MONTHLY_SUB_PASS", valid_until=date.today() + timedelta(days=30)),
        ])
        ids = {"admin": admin.id, "visitor": visitor.id, "other": other.id, "animal": animal.id}
    admin_token = create_access_token(User(id=ids["admin"], role="ADMIN"))
    user_token = create_access_token(User(id=ids["visitor"], role="USER"))

    def override_get_db():
        with TestSession() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, {"admin": admin_token, "user": user_token}, ids
    app.dependency_overrides.pop(get_db, None)
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_admin_metrics_use_recorded_booking_amounts_and_subscription_fees(report_client):
    client, tokens, _ = report_client
    response = client.get("/api/admin/metrics", headers={"Authorization": f"Bearer {tokens['admin']}"})

    assert response.status_code == 200
    metrics = response.json()
    assert metrics["ride_booking_count"] == 1
    assert metrics["ride_seats_booked"] == 2
    assert Decimal(str(metrics["ride_revenue"])) == Decimal("16.00")
    assert metrics["entry_booking_count"] == 2
    assert metrics["entry_tickets_sold"] == 4
    assert Decimal(str(metrics["entry_revenue"])) == Decimal("100.00")
    assert Decimal(str(metrics["revenue_total"])) == Decimal("116.00")
    assert metrics["active_subscriptions"] == 1
    assert Decimal(str(metrics["monthly_subscription_revenue"])) == Decimal("18.00")
    assert metrics["passes_unused"] == 4


def test_admin_tables_return_detail_and_filters(report_client):
    client, tokens, ids = report_client
    headers = {"Authorization": f"Bearer {tokens['admin']}"}
    rides = client.get("/api/admin/ride-bookings?ride_type=BUGGY&page=1&page_size=5", headers=headers)
    subs = client.get(f"/api/admin/animal-subscriptions?animal_id={ids['animal']}", headers=headers)

    assert rides.status_code == 200
    ride = rides.json()["items"][0]
    assert ride["visitor_name"] == "Report Visitor"
    assert ride["quantity"] == 2
    assert Decimal(str(ride["total_amount"])) == Decimal("16.00")
    assert ride["time_window"] == "10:00 AM - 10:30 AM"
    assert subs.status_code == 200
    subscription = subs.json()["items"][0]
    assert subscription["subscriber_name"] == "Report Visitor"
    assert subscription["animal_name"] == "Milo"
    assert subscription["pass_expiry_date"] == (date.today() + timedelta(days=30)).isoformat()


def test_admin_reports_are_role_protected(report_client):
    client, tokens, _ = report_client
    response = client.get("/api/admin/ride-bookings", headers={"Authorization": f"Bearer {tokens['user']}"})
    assert response.status_code == 403


def test_demo_admin_login_can_be_disabled(report_client, monkeypatch):
    client, _, _ = report_client
    monkeypatch.setattr(settings, "enable_demo_admin", False)

    response = client.post("/api/auth/demo/admin")

    assert response.status_code == 404


def test_user_history_only_returns_their_own_records(report_client):
    client, tokens, _ = report_client
    headers = {"Authorization": f"Bearer {tokens['user']}"}
    bookings = client.get("/api/bookings/mine", headers=headers)
    subscriptions = client.get("/api/subscriptions/mine", headers=headers)

    assert bookings.status_code == 200
    assert len(bookings.json()) == 2
    assert {row["booking_type"] for row in bookings.json()} == {"ENTRY_TICKET", "RIDE"}
    assert all(row["pass_token"] and row["qr_code"].startswith("data:image/png;base64,") for row in bookings.json())
    assert subscriptions.status_code == 200
    assert len(subscriptions.json()) == 1
    assert subscriptions.json()[0]["animal_name"] == "Milo"
    assert subscriptions.json()[0]["pass_expiry_date"] == (date.today() + timedelta(days=30)).isoformat()
