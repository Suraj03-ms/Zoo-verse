"""Validated API request and response models."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    visitor_type: Literal["INDIAN", "FOREIGN"] = "INDIAN"

    @field_validator("password")
    @classmethod
    def fit_bcrypt_input_limit(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes for bcrypt")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    email: EmailStr
    role: Literal["USER", "ADMIN"]
    visitor_type: Literal["INDIAN", "FOREIGN"]


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class AnimalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    species: str = Field(min_length=1, max_length=100)
    monthly_fee: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    description: str | None = None
    image_url: str | None = None
    is_active: bool = True


class AnimalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    species: str
    monthly_fee: Decimal
    description: str | None
    image_url: str | None
    is_active: bool


class RideSlotCreate(BaseModel):
    ride_type: Literal["BUGGY", "ELEPHANT", "CAMEL"]
    slot_date: date
    time_window: str = Field(min_length=3, max_length=30)
    price: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    max_capacity: int = Field(gt=0, le=500)


class RideSlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ride_type: str
    slot_date: date
    time_window: str
    price: Decimal
    max_capacity: int
    booked_count: int


class PartyCounts(BaseModel):
    quantity: int | None = Field(default=None, ge=1, le=10)
    domestic_adults: int = Field(default=0, ge=0, le=10)
    domestic_children: int = Field(default=0, ge=0, le=10)
    foreign_visitors: int = Field(default=0, ge=0, le=10)

    @model_validator(mode="after")
    def normalize_party_size(self):
        counted = self.domestic_adults + self.domestic_children + self.foreign_visitors
        if counted == 0:
            self.domestic_adults = self.quantity or 1
            counted = self.domestic_adults
        elif self.quantity is not None and self.quantity != counted:
            raise ValueError("quantity must equal the sum of visitor counts")
        if counted > 10:
            raise ValueError("A booking may include at most 10 visitors")
        self.quantity = counted
        return self


class BookingCreate(PartyCounts):
    booking_type: Literal["ENTRY_TICKET", "RIDE"]
    visit_date: date
    ride_slot_id: int | None = None


class RideComboCreate(PartyCounts):
    visit_date: date
    buggy_slot_id: int
    elephant_slot_id: int
    camel_slot_id: int

    @model_validator(mode="after")
    def require_distinct_slots(self):
        if len({self.buggy_slot_id, self.elephant_slot_id, self.camel_slot_id}) != 3:
            raise ValueError("Choose a different time slot for each ride")
        return self


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    booking_type: str
    ride_slot_id: int | None
    quantity: int
    domestic_adults: int
    domestic_children: int
    foreign_visitors: int
    discount_amount: Decimal
    total_amount: Decimal
    visit_date: date
    status: str
    created_at: datetime


class MyBookingOut(BookingOut):
    ride_type: str | None = None
    time_window: str | None = None
    pass_token: UUID | None = None
    pass_valid_until: date | None = None
    pass_is_used: bool = False
    pass_status: Literal["VALID", "EXPIRED", "USED", "MISSING"] = "MISSING"
    qr_code: str | None = None


class PassOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    booking_id: int | None
    subscription_id: int | None
    pass_category: str
    qr_token: UUID
    valid_until: date
    is_used: bool
    used_at: datetime | None
    created_at: datetime
    qr_code: str | None = None


class SubscriptionCreate(BaseModel):
    animal_id: int


class SubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    animal_id: int
    start_date: date
    next_renewal_date: date
    status: str
    created_at: datetime


class MySubscriptionOut(SubscriptionOut):
    animal_name: str
    species: str
    monthly_fee: Decimal
    pass_expiry_date: date | None = None
    pass_status: Literal["VALID", "EXPIRED", "USED", "MISSING"] = "MISSING"


class VerifyRequest(BaseModel):
    token: UUID


class VerifyResponse(BaseModel):
    valid: bool
    message: str
    pass_id: int | None = None
    pass_category: str | None = None
    owner_name: str | None = None
    valid_until: date | None = None


class MetricsOut(BaseModel):
    bookings_count: int
    active_subscriptions: int
    revenue_total: Decimal
    passes_used: int
    ride_booking_count: int = 0
    ride_seats_booked: int = 0
    ride_revenue: Decimal = Decimal("0.00")
    entry_booking_count: int = 0
    entry_tickets_sold: int = 0
    entry_revenue: Decimal = Decimal("0.00")
    monthly_subscription_revenue: Decimal = Decimal("0.00")
    passes_unused: int = 0


class AdminRideBookingOut(BaseModel):
    id: int
    visitor_name: str
    visitor_email: EmailStr
    ride_type: str | None
    visit_date: date
    time_window: str | None
    quantity: int
    domestic_adults: int
    domestic_children: int
    foreign_visitors: int
    discount_amount: Decimal
    total_amount: Decimal
    booking_status: str
    pass_status: Literal["VALID", "EXPIRED", "USED", "MISSING"]
    pass_valid_until: date | None
    created_at: datetime


class AdminSubscriptionOut(BaseModel):
    id: int
    subscriber_name: str
    subscriber_email: EmailStr
    animal_id: int
    animal_name: str
    species: str
    monthly_fee: Decimal
    start_date: date
    next_renewal_date: date
    pass_expiry_date: date | None
    subscription_status: str
    pass_status: Literal["VALID", "EXPIRED", "USED", "MISSING"]


class AdminRideBookingPage(BaseModel):
    items: list[AdminRideBookingOut]
    total: int
    page: int
    page_size: int


class AdminSubscriptionPage(BaseModel):
    items: list[AdminSubscriptionOut]
    total: int
    page: int
    page_size: int

