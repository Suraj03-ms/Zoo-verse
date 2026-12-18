"""Administrative zoo management, filtered reports, and pass verification."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import false, func, select, union_all
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.database import get_db
from app.models import Animal, Booking, Pass, RideSlot, Subscription, User
from app.pricing import RIDE_SLOT_BASE_PRICES
from app.schemas import (
    AdminRideBookingOut,
    AdminRideBookingPage,
    AdminSubscriptionOut,
    AdminSubscriptionPage,
    AnimalCreate,
    AnimalOut,
    MetricsOut,
    RideSlotCreate,
    RideSlotOut,
    VerifyRequest,
    VerifyResponse,
)
from app.services.qr_service import validate_pass

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _validate_range(start_date: date | None, end_date: date | None) -> None:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(status_code=422, detail="start_date must be on or before end_date")


def _booking_filters(
    start_date: date | None,
    end_date: date | None,
    status_filter: str | None,
    ride_type: str | None = None,
):
    filters = []
    if start_date:
        filters.append(Booking.visit_date >= start_date)
    if end_date:
        filters.append(Booking.visit_date <= end_date)
    if status_filter:
        filters.append(Booking.status == status_filter if status_filter in {"CONFIRMED", "CANCELLED"} else false())
    if ride_type:
        filters.append(RideSlot.ride_type == ride_type)
    return filters


def _subscription_filters(
    start_date: date | None,
    end_date: date | None,
    animal_id: int | None,
    status_filter: str | None,
):
    filters = []
    if start_date:
        filters.append(Subscription.start_date >= start_date)
    if end_date:
        filters.append(Subscription.start_date <= end_date)
    if animal_id:
        filters.append(Subscription.animal_id == animal_id)
    if status_filter:
        filters.append(Subscription.status == status_filter if status_filter in {"ACTIVE", "CANCELLED"} else false())
    return filters


def _pass_status(pass_item: Pass | None) -> str:
    if pass_item is None:
        return "MISSING"
    if pass_item.is_used:
        return "USED"
    if pass_item.valid_until < date.today():
        return "EXPIRED"
    return "VALID"


@router.post("/animals", response_model=AnimalOut, status_code=status.HTTP_201_CREATED)
def add_animal(data: AnimalCreate, db: Session = Depends(get_db)):
    animal = Animal(**data.model_dump())
    db.add(animal)
    db.commit()
    db.refresh(animal)
    return animal


@router.put("/animals/{animal_id}", response_model=AnimalOut)
def edit_animal(animal_id: int, data: AnimalCreate, db: Session = Depends(get_db)):
    animal = db.get(Animal, animal_id)
    if animal is None:
        raise HTTPException(status_code=404, detail="Animal not found")
    for key, value in data.model_dump().items():
        setattr(animal, key, value)
    db.commit()
    db.refresh(animal)
    return animal


@router.post("/ride-slots", response_model=RideSlotOut, status_code=status.HTTP_201_CREATED)
def add_ride_slot(data: RideSlotCreate, db: Session = Depends(get_db)):
    values = data.model_dump(exclude={"price"})
    slot = RideSlot(**values, price=RIDE_SLOT_BASE_PRICES[data.ride_type], booked_count=0)
    db.add(slot)
    try:
        db.commit()
        db.refresh(slot)
        return slot
    except Exception:
        db.rollback()
        raise HTTPException(status_code=409, detail="A slot already exists for that ride and time") from None


@router.put("/ride-slots/{slot_id}", response_model=RideSlotOut)
def update_ride_slot(slot_id: int, data: RideSlotCreate, db: Session = Depends(get_db)):
    slot = db.get(RideSlot, slot_id)
    if slot is None:
        raise HTTPException(status_code=404, detail="Ride slot not found")
    values = data.model_dump(exclude={"price"})
    if values["max_capacity"] < slot.booked_count:
        raise HTTPException(status_code=409, detail="Capacity cannot be lower than seats already booked")
    for key, value in values.items():
        setattr(slot, key, value)
    slot.price = RIDE_SLOT_BASE_PRICES[data.ride_type]
    try:
        db.commit()
        db.refresh(slot)
        return slot
    except Exception:
        db.rollback()
        raise HTTPException(status_code=409, detail="A slot already exists for that ride and time") from None


@router.post("/verify", response_model=VerifyResponse)
def verify(data: VerifyRequest, db: Session = Depends(get_db)):
    item = validate_pass(db, data.token)
    db.commit()
    return VerifyResponse(
        valid=True,
        message="Pass accepted. Entry recorded.",
        pass_id=item.id,
        pass_category=item.pass_category,
        owner_name=item.user.full_name,
        valid_until=item.valid_until,
    )


@router.get("/metrics", response_model=MetricsOut)
def metrics(
    start_date: date | None = None,
    end_date: date | None = None,
    ride_type: Literal["BUGGY", "ELEPHANT", "CAMEL"] | None = None,
    animal_id: int | None = Query(default=None, gt=0),
    status_filter: Literal["CONFIRMED", "CANCELLED", "ACTIVE"] | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    _validate_range(start_date, end_date)
    ride_filters = _booking_filters(start_date, end_date, status_filter, ride_type)
    entry_filters = _booking_filters(start_date, end_date, status_filter)
    sub_filters = _subscription_filters(start_date, end_date, animal_id, status_filter)

    ride_count = db.scalar(
        select(func.count(Booking.id)).select_from(Booking).outerjoin(RideSlot).where(
            Booking.booking_type == "RIDE", *ride_filters
        )
    ) or 0
    ride_seats = db.scalar(
        select(func.coalesce(func.sum(Booking.quantity), 0)).select_from(Booking).outerjoin(RideSlot).where(
            Booking.booking_type == "RIDE", *ride_filters, Booking.status == "CONFIRMED"
        )
    ) or 0
    ride_revenue = db.scalar(
        select(func.coalesce(func.sum(Booking.total_amount), 0)).select_from(Booking).outerjoin(RideSlot).where(
            Booking.booking_type == "RIDE", *ride_filters, Booking.status == "CONFIRMED"
        )
    ) or 0
    entry_count = db.scalar(
        select(func.count(Booking.id)).where(Booking.booking_type == "ENTRY_TICKET", *entry_filters)
    ) or 0
    entry_tickets = db.scalar(
        select(func.coalesce(func.sum(Booking.quantity), 0)).where(
            Booking.booking_type == "ENTRY_TICKET", *entry_filters, Booking.status == "CONFIRMED"
        )
    ) or 0
    entry_revenue = db.scalar(
        select(func.coalesce(func.sum(Booking.total_amount), 0)).where(
            Booking.booking_type == "ENTRY_TICKET", *entry_filters, Booking.status == "CONFIRMED"
        )
    ) or 0
    active_subscriptions = db.scalar(
        select(func.count(Subscription.id)).where(*sub_filters, Subscription.status == "ACTIVE")
    ) or 0
    monthly_sub_revenue = db.scalar(
        select(func.coalesce(func.sum(Animal.monthly_fee), 0))
        .select_from(Subscription)
        .join(Animal)
        .where(*sub_filters, Subscription.status == "ACTIVE")
    ) or 0

    # Count scans for passes attached to the bookings and subscriptions selected
    # by these same filters, instead of using the current list prices.
    ride_passes = select(Pass.id.label("pass_id")).join(Booking, Pass.booking_id == Booking.id).outerjoin(RideSlot).where(
        Booking.booking_type == "RIDE", *ride_filters
    )
    entry_passes = select(Pass.id.label("pass_id")).join(Booking, Pass.booking_id == Booking.id).where(
        Booking.booking_type == "ENTRY_TICKET", *entry_filters
    )
    subscription_passes = select(Pass.id.label("pass_id")).join(
        Subscription, Pass.subscription_id == Subscription.id
    ).join(Animal).where(*sub_filters)
    matching_passes = union_all(ride_passes, entry_passes, subscription_passes).subquery()
    matching_ids = select(matching_passes.c.pass_id)
    passes_used = db.scalar(
        select(func.count(Pass.id)).where(Pass.id.in_(matching_ids), Pass.is_used.is_(True))
    ) or 0
    passes_unused = db.scalar(
        select(func.count(Pass.id)).where(
            Pass.id.in_(matching_ids), Pass.is_used.is_(False), Pass.valid_until >= date.today()
        )
    ) or 0

    total_booking_revenue = ride_revenue + entry_revenue
    return MetricsOut(
        bookings_count=ride_count + entry_count,
        active_subscriptions=active_subscriptions,
        revenue_total=total_booking_revenue,
        passes_used=passes_used,
        ride_booking_count=ride_count,
        ride_seats_booked=ride_seats,
        ride_revenue=ride_revenue,
        entry_booking_count=entry_count,
        entry_tickets_sold=entry_tickets,
        entry_revenue=entry_revenue,
        monthly_subscription_revenue=monthly_sub_revenue,
        passes_unused=passes_unused,
    )


@router.get("/ride-bookings", response_model=AdminRideBookingPage)
def ride_bookings(
    start_date: date | None = None,
    end_date: date | None = None,
    ride_type: Literal["BUGGY", "ELEPHANT", "CAMEL"] | None = None,
    status_filter: Literal["CONFIRMED", "CANCELLED"] | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    _validate_range(start_date, end_date)
    filters = _booking_filters(start_date, end_date, status_filter, ride_type)
    base = select(Booking).outerjoin(RideSlot).where(Booking.booking_type == "RIDE", *filters)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.execute(
        select(Booking, User, RideSlot, Pass)
        .join(User, Booking.user_id == User.id)
        .outerjoin(RideSlot, Booking.ride_slot_id == RideSlot.id)
        .outerjoin(Pass, Pass.booking_id == Booking.id)
        .where(Booking.booking_type == "RIDE", *filters)
        .order_by(Booking.visit_date.desc(), Booking.created_at.desc(), Booking.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        AdminRideBookingOut(
            id=booking.id,
            visitor_name=user.full_name,
            visitor_email=user.email,
            ride_type=slot.ride_type if slot else None,
            visit_date=booking.visit_date,
            time_window=slot.time_window if slot else None,
            quantity=booking.quantity,
            domestic_adults=booking.domestic_adults,
            domestic_children=booking.domestic_children,
            foreign_visitors=booking.foreign_visitors,
            discount_amount=booking.discount_amount,
            total_amount=booking.total_amount,
            booking_status=booking.status,
            pass_status=_pass_status(pass_item),
            pass_valid_until=pass_item.valid_until if pass_item else None,
            created_at=booking.created_at,
        )
        for booking, user, slot, pass_item in rows
    ]
    return AdminRideBookingPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/animal-subscriptions", response_model=AdminSubscriptionPage)
def animal_subscriptions(
    start_date: date | None = None,
    end_date: date | None = None,
    animal_id: int | None = Query(default=None, gt=0),
    status_filter: Literal["ACTIVE", "CANCELLED"] | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    _validate_range(start_date, end_date)
    filters = _subscription_filters(start_date, end_date, animal_id, status_filter)
    base = select(Subscription).where(*filters)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.execute(
        select(Subscription, User, Animal, Pass)
        .join(User, Subscription.user_id == User.id)
        .join(Animal, Subscription.animal_id == Animal.id)
        .outerjoin(Pass, Pass.subscription_id == Subscription.id)
        .where(*filters)
        .order_by(Subscription.start_date.desc(), Subscription.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        AdminSubscriptionOut(
            id=subscription.id,
            subscriber_name=user.full_name,
            subscriber_email=user.email,
            animal_id=animal.id,
            animal_name=animal.name,
            species=animal.species,
            monthly_fee=animal.monthly_fee,
            start_date=subscription.start_date,
            next_renewal_date=subscription.next_renewal_date,
            pass_expiry_date=pass_item.valid_until if pass_item else None,
            subscription_status=subscription.status,
            pass_status=_pass_status(pass_item),
        )
        for subscription, user, animal, pass_item in rows
    ]
    return AdminSubscriptionPage(items=items, total=total, page=page, page_size=page_size)
