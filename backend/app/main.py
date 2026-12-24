"""FastAPI application entry point."""

import secrets
from contextlib import asynccontextmanager
from datetime import date, timedelta
from decimal import Decimal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, select, text

from app import models
from app.auth import hash_password
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.routers import admin_router, auth_router, booking_router, sub_router


def seed_demo_data() -> None:
    """Create demo accounts, featured animals, and sample ride slots."""
    with SessionLocal() as db:
        defaults = [("Demo Visitor", "demo-user@zooverse.com", "USER")]
        if settings.enable_demo_admin:
            defaults.append(("Demo Admin", "demo-admin@zooverse.com", "ADMIN"))
        for full_name, email, role in defaults:
            user = db.scalar(select(models.User).where(models.User.email == email))
            if user is None:
                db.add(models.User(
                    full_name=full_name,
                    email=email,
                    role=role,
                    password_hash=hash_password("ZooVerseDemo!2026"),
                ))
        if not settings.enable_demo_admin:
            public_demo_admin = db.scalar(
                select(models.User).where(models.User.email == "demo-admin@zooverse.com")
            )
            if public_demo_admin is not None and public_demo_admin.role == "ADMIN":
                public_demo_admin.role = "USER"
                public_demo_admin.password_hash = hash_password(secrets.token_urlsafe(32))
        if settings.initial_admin_email and settings.initial_admin_password:
            admin = db.scalar(select(models.User).where(models.User.email == settings.initial_admin_email))
            if admin is None:
                db.add(models.User(
                    full_name="Zoo-Verse Administrator",
                    email=settings.initial_admin_email,
                    role="ADMIN",
                    password_hash=hash_password(settings.initial_admin_password.get_secret_value()),
                ))
            elif admin.role != "ADMIN":
                raise RuntimeError("INITIAL_ADMIN_EMAIL belongs to a non-admin account; choose another email")
        animals = db.scalars(select(models.Animal)).all()
        for animal_name, fee, description in (
            ("Giraffe", "2000.00", "Support the giraffe's care, habitat, and enrichment."),
            ("Gorilla", "2500.00", "Support the gorilla's care, habitat, and enrichment."),
            ("Lion", "2800.00", "Support the lion's care, habitat, and enrichment."),
        ):
            matches = [animal for animal in animals if animal_name.casefold() in animal.name.casefold() or animal_name.casefold() in animal.species.casefold()]
            matches.sort(key=lambda animal: (animal.name.casefold() != animal_name.casefold(), animal.id))
            animal = matches[0] if matches else models.Animal(name=animal_name, species=animal_name, monthly_fee=Decimal(fee), description=description)
            if not matches:
                db.add(animal)
                animals.append(animal)
            animal.name = animal_name
            animal.species = animal_name
            animal.monthly_fee = Decimal(fee)
            animal.description = description
            animal.is_active = True
            for duplicate in matches[1:]:
                duplicate.is_active = False
        # Retain historical subscriptions while removing the previous demo animals from the catalogue.
        for animal in animals:
            if animal.name.casefold() in {"tala", "kiki"}:
                animal.is_active = False
        if db.scalar(select(models.RideSlot.id).limit(1)) is None:
            today = date.today()
            for day_offset in range(7):
                visit_day = today + timedelta(days=day_offset)
                for ride, price, capacity in (("BUGGY", "120.00", 12), ("ELEPHANT", "80.00", 6), ("CAMEL", "80.00", 8)):
                    for time_window in ("10:00 AM - 10:30 AM", "11:00 AM - 11:30 AM", "02:00 PM - 02:30 PM"):
                        db.add(models.RideSlot(
                            ride_type=ride,
                            slot_date=visit_day,
                            time_window=time_window,
                            price=Decimal(price),
                            max_capacity=capacity,
                            booked_count=0,
                        ))
        db.commit()


def migrate_booking_pricing_schema() -> None:
    """Add party/discount columns and bring existing ride slots to base rupee rates."""
    if engine.dialect.name == "sqlite":
        with engine.begin() as connection:
            if "users" in inspect(connection).get_table_names():
                columns = {column["name"] for column in inspect(connection).get_columns("users")}
                if "visitor_type" not in columns:
                    connection.execute(text("ALTER TABLE users ADD COLUMN visitor_type VARCHAR(20) NOT NULL DEFAULT 'INDIAN'"))
        return
    if engine.dialect.name != "postgresql":
        return
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS visitor_type VARCHAR(20) NOT NULL DEFAULT 'INDIAN'"))
        connection.execute(text("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS domestic_adults INTEGER NOT NULL DEFAULT 0"))
        connection.execute(text("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS domestic_children INTEGER NOT NULL DEFAULT 0"))
        connection.execute(text("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS foreign_visitors INTEGER NOT NULL DEFAULT 0"))
        connection.execute(text("ALTER TABLE bookings ADD COLUMN IF NOT EXISTS discount_amount NUMERIC(10, 2) NOT NULL DEFAULT 0"))
        connection.execute(text("UPDATE bookings SET domestic_adults = quantity WHERE domestic_adults = 0 AND domestic_children = 0 AND foreign_visitors = 0"))
        connection.execute(text("UPDATE ride_slots SET price = CASE ride_type WHEN 'BUGGY' THEN 120.00 ELSE 80.00 END"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Production schema changes and seeding run separately from request instances.
    if settings.environment.lower() not in {"production", "prod"}:
        Base.metadata.create_all(bind=engine)
        migrate_booking_pricing_schema()
        seed_demo_data()
    try:
        yield
    finally:
        engine.dispose()


app = FastAPI(
    title=settings.app_name,
    description="Zoo tickets, timed rides, animal subscriptions, and single-use gate passes.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth_router.router)
app.include_router(booking_router.router)
app.include_router(sub_router.router)
app.include_router(admin_router.router)


@app.get("/", tags=["health"])
def root():
    return {"service": "Zoo-Verse API", "status": "ok", "docs": "/docs"}


@app.get("/health", tags=["health"])
def health():
    return {"status": "healthy"}
