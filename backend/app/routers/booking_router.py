"""Zoo entry and timed ride booking routes."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import Booking, Pass, RideSlot, User
from app.schemas import BookingCreate, BookingOut, MyBookingOut, PassOut, RideComboCreate, RideSlotOut
from app.services.booking_service import create_booking, create_ride_combo
from app.services.qr_service import make_qr_data_url

router = APIRouter(prefix="/api", tags=["bookings"])


@router.get("/ride-slots", response_model=list[RideSlotOut])
def list_ride_slots(slot_date: date | None = None, db: Session = Depends(get_db)):
    statement = select(RideSlot)
    if slot_date is None:
        statement = statement.where(RideSlot.slot_date >= date.today())
    else:
        statement = statement.where(RideSlot.slot_date == slot_date)
    return list(db.scalars(statement.order_by(RideSlot.slot_date, RideSlot.time_window)))


@router.post("/bookings", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def book(data: BookingCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    booking, _ = create_booking(db, user, data)
    return booking


@router.post("/bookings/ride-combo", response_model=list[BookingOut], status_code=status.HTTP_201_CREATED)
def book_ride_combo(
    data: RideComboCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return create_ride_combo(db, user, data)


@router.get("/bookings/mine", response_model=list[MyBookingOut])
def my_bookings(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    bookings = db.scalars(
        select(Booking)
        .options(selectinload(Booking.ride_slot), selectinload(Booking.passes))
        .where(Booking.user_id == user.id)
        .order_by(Booking.created_at.desc())
        .limit(100)
    ).all()
    results = []
    today = date.today()
    for booking in bookings:
        pass_item = booking.passes[0] if booking.passes else None
        if pass_item is None:
            pass_status = "MISSING"
        elif pass_item.is_used:
            pass_status = "USED"
        elif pass_item.valid_until < today:
            pass_status = "EXPIRED"
        else:
            pass_status = "VALID"
        result = MyBookingOut.model_validate(booking).model_copy(update={
            "ride_type": booking.ride_slot.ride_type if booking.ride_slot else None,
            "time_window": booking.ride_slot.time_window if booking.ride_slot else None,
            "pass_token": pass_item.qr_token if pass_item else None,
            "pass_valid_until": pass_item.valid_until if pass_item else None,
            "pass_is_used": pass_item.is_used if pass_item else False,
            "pass_status": pass_status,
            "qr_code": make_qr_data_url(pass_item.qr_token) if pass_item else None,
        })
        results.append(result)
    return results


@router.get("/passes/mine", response_model=list[PassOut])
def my_passes(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    passes = db.scalars(select(Pass).where(Pass.user_id == user.id).order_by(Pass.created_at.desc())).all()
    return [PassOut.model_validate(item).model_copy(update={"qr_code": make_qr_data_url(item.qr_token)}) for item in passes]

