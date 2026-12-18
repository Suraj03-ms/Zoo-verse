"""Subscription eligibility rules for Indian and foreign visitors."""

from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import User
from app.routers.sub_router import subscribe
from app.schemas import SubscriptionCreate


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()


def test_foreign_visitor_cannot_subscribe(db: Session):
    visitor = User(
        full_name="Foreign Visitor",
        email=f"{uuid4()}@test.local",
        password_hash="not-used",
        role="USER",
        visitor_type="FOREIGN",
    )
    db.add(visitor)
    db.commit()

    with pytest.raises(HTTPException) as error:
        subscribe(SubscriptionCreate(animal_id=1), db=db, user=visitor)

    assert error.value.status_code == 403
    assert error.value.detail == "Animal subscriptions are available to Indian visitors only"
