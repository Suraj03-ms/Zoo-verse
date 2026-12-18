-- Zoo-Verse PostgreSQL schema. The application can also initialize these
-- tables automatically with SQLAlchemy on startup.
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'USER' CHECK (role IN ('USER', 'ADMIN')),
    visitor_type VARCHAR(20) NOT NULL DEFAULT 'INDIAN' CHECK (visitor_type IN ('INDIAN', 'FOREIGN')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE animals (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    species VARCHAR(100) NOT NULL,
    monthly_fee NUMERIC(10, 2) NOT NULL CHECK (monthly_fee > 0),
    description TEXT,
    image_url TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE ride_slots (
    id SERIAL PRIMARY KEY,
    ride_type VARCHAR(30) NOT NULL CHECK (ride_type IN ('BUGGY', 'ELEPHANT', 'CAMEL')),
    slot_date DATE NOT NULL,
    time_window VARCHAR(30) NOT NULL,
    price NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    max_capacity INTEGER NOT NULL CHECK (max_capacity > 0),
    booked_count INTEGER NOT NULL DEFAULT 0 CHECK (booked_count >= 0 AND booked_count <= max_capacity),
    CONSTRAINT uq_ride_slots_ride_time UNIQUE (ride_type, slot_date, time_window)
);

CREATE TABLE bookings (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    booking_type VARCHAR(30) NOT NULL CHECK (booking_type IN ('ENTRY_TICKET', 'RIDE')),
    ride_slot_id INTEGER REFERENCES ride_slots(id) ON DELETE SET NULL,
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    domestic_adults INTEGER NOT NULL DEFAULT 0 CHECK (domestic_adults >= 0),
    domestic_children INTEGER NOT NULL DEFAULT 0 CHECK (domestic_children >= 0),
    foreign_visitors INTEGER NOT NULL DEFAULT 0 CHECK (foreign_visitors >= 0),
    discount_amount NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (discount_amount >= 0),
    total_amount NUMERIC(10, 2) NOT NULL CHECK (total_amount >= 0),
    visit_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'CONFIRMED' CHECK (status IN ('CONFIRMED', 'CANCELLED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE subscriptions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    animal_id INTEGER NOT NULL REFERENCES animals(id) ON DELETE CASCADE,
    start_date DATE NOT NULL DEFAULT CURRENT_DATE,
    next_renewal_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'CANCELLED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE passes (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    booking_id INTEGER REFERENCES bookings(id) ON DELETE CASCADE,
    subscription_id INTEGER REFERENCES subscriptions(id) ON DELETE CASCADE,
    pass_category VARCHAR(30) NOT NULL CHECK (pass_category IN ('TICKET_PASS', 'MONTHLY_SUB_PASS')),
    qr_token UUID NOT NULL UNIQUE DEFAULT gen_random_uuid(),
    valid_until DATE NOT NULL,
    is_used BOOLEAN NOT NULL DEFAULT FALSE,
    used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_passes_parent_matches_category CHECK (
        (booking_id IS NOT NULL AND subscription_id IS NULL AND pass_category = 'TICKET_PASS') OR
        (booking_id IS NULL AND subscription_id IS NOT NULL AND pass_category = 'MONTHLY_SUB_PASS')
    )
);

CREATE INDEX ix_bookings_user_id ON bookings(user_id);
CREATE INDEX ix_bookings_ride_slot_id ON bookings(ride_slot_id);
CREATE INDEX ix_subscriptions_user_id ON subscriptions(user_id);
CREATE INDEX ix_subscriptions_animal_id ON subscriptions(animal_id);
CREATE INDEX ix_passes_user_id ON passes(user_id);
CREATE INDEX ix_passes_booking_id ON passes(booking_id);
CREATE INDEX ix_passes_subscription_id ON passes(subscription_id);
