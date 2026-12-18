"""Transactional booking operations, fixed pricing, and seat capacity enforcement."""

from datetime import date
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Booking, Pass, RideSlot, User
from app.pricing import COMBO_DISCOUNT_RATE, entry_total, ride_total, round_money
from app.schemas import BookingCreate, RideComboCreate


def _booking_values(user: User, visit_date: date, quantity: int, adults: int, children: int, foreign: int):
    return {
        "user_id": user.id,
        "quantity": quantity,
        "domestic_adults": adults,
        "domestic_children": children,
        "foreign_visitors": foreign,
        "visit_date": visit_date,
        "status": "CONFIRMED",
    }


def _add_ticket_pass(db: Session, user: User, booking: Booking, visit_date: date) -> Pass:
    item = Pass(
        user_id=user.id,
        booking_id=booking.id,
        pass_category="TICKET_PASS",
        valid_until=visit_date,
    )
    db.add(item)
    return item


def create_booking(db: Session, user: User, data: BookingCreate) -> tuple[Booking, Pass]:
    """Create one entry or ride booking using server-calculated rupee prices."""
    if data.visit_date < date.today():
        raise HTTPException(status_code=422, detail="Visit date must be today or later")

    adults = data.domestic_adults
    children = data.domestic_children
    foreign = data.foreign_visitors
    quantity = data.quantity or 1
    try:
        slot = None
        if data.booking_type == "RIDE":
            if data.ride_slot_id is None:
                raise HTTPException(status_code=422, detail="A ride slot is required for ride bookings")
            slot = db.scalar(
                select(RideSlot).where(RideSlot.id == data.ride_slot_id).with_for_update()
            )
            if slot is None:
                raise HTTPException(status_code=404, detail="Ride slot not found")
            if slot.slot_date != data.visit_date:
                raise HTTPException(status_code=422, detail="Ride slot date must match visit date")
            if slot.booked_count + quantity > slot.max_capacity:
                raise HTTPException(status_code=409, detail="Not enough seats remain in this slot")
            slot.booked_count += quantity
            amount = ride_total(slot.ride_type, adults + children, foreign)
        else:
            if data.ride_slot_id is not None:
                raise HTTPException(status_code=422, detail="Entry tickets cannot include a ride slot")
            amount = entry_total(adults, children, foreign)

        booking = Booking(
            **_booking_values(user, data.visit_date, quantity, adults, children, foreign),
            booking_type=data.booking_type,
            ride_slot_id=slot.id if slot else None,
            total_amount=amount,
        )
        db.add(booking)
        db.flush()
        pass_item = _add_ticket_pass(db, user, booking, data.visit_date)
        db.commit()
        db.refresh(booking)
        db.refresh(pass_item)
        return booking, pass_item
    except Exception:
        db.rollback()
        raise


def create_ride_combo(db: Session, user: User, data: RideComboCreate) -> list[Booking]:
    """Atomically reserve one slot per ride for the same party and apply 15% off."""
    if data.visit_date < date.today():
        raise HTTPException(status_code=422, detail="Visit date must be today or later")

    expected_slots = {
        data.buggy_slot_id: "BUGGY",
        data.elephant_slot_id: "ELEPHANT",
        data.camel_slot_id: "CAMEL",
    }
    quantity = data.quantity or 1
    adults, children, foreign = data.domestic_adults, data.domestic_children, data.foreign_visitors

    try:
        # A consistent lock order prevents deadlocks between overlapping combos.
        slots = list(
            db.scalars(
                select(RideSlot)
                .where(RideSlot.id.in_(expected_slots))
                .order_by(RideSlot.id)
                .with_for_update()
            ).all()
        )
        if len(slots) != 3:
            raise HTTPException(status_code=404, detail="One or more ride slots were not found")
        slots_by_id = {slot.id: slot for slot in slots}

        for slot_id, expected_type in expected_slots.items():
            slot = slots_by_id[slot_id]
            if slot.ride_type != expected_type:
                raise HTTPException(status_code=422, detail=f"Select a {expected_type} slot for the combo")
            if slot.slot_date != data.visit_date:
                raise HTTPException(status_code=422, detail="All combo ride slots must match the visit date")
            if slot.booked_count + quantity > slot.max_capacity:
                raise HTTPException(status_code=409, detail=f"Not enough seats remain for {expected_type}")

        ordered_slots = [slots_by_id[data.buggy_slot_id], slots_by_id[data.elephant_slot_id], slots_by_id[data.camel_slot_id]]
        gross_amounts = [ride_total(slot.ride_type, adults + children, foreign) for slot in ordered_slots]
        discount_total = round_money(sum(gross_amounts, Decimal("0.00")) * COMBO_DISCOUNT_RATE)
        discounts = [round_money(gross * COMBO_DISCOUNT_RATE) for gross in gross_amounts[:2]]
        discounts.append(discount_total - sum(discounts, Decimal("0.00")))

        bookings: list[Booking] = []
        passes: list[Pass] = []
        for slot, gross, discount in zip(ordered_slots, gross_amounts, discounts):
            slot.booked_count += quantity
            booking = Booking(
                **_booking_values(user, data.visit_date, quantity, adults, children, foreign),
                booking_type="RIDE",
                ride_slot_id=slot.id,
                total_amount=gross - discount,
                discount_amount=discount,
            )
            db.add(booking)
            bookings.append(booking)
        db.flush()
        for booking in bookings:
            passes.append(_add_ticket_pass(db, user, booking, data.visit_date))
        db.commit()
        for booking in bookings:
            db.refresh(booking)
        return bookings
    except Exception:
        db.rollback()
        raise

