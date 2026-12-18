# Zoo-Verse

A full-stack wildlife park demo built with FastAPI, SQLAlchemy 2, PostgreSQL/SQLite, and React.

## Run locally

Requirements: Python 3.11+ (tested with Python 3.14), Node.js 20+, and npm.

### Backend

```powershell
cd backend
..\venv\Scripts\python.exe -m pip install -r requirements.txt
..\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The default development database is `backend/zoo_verse.db` (SQLite), so the demo starts without a database server. To use PostgreSQL, set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/zoo_verse` before starting the API. Tables and sample records are initialized on startup. API docs are at [http://localhost:8000/docs](http://localhost:8000/docs).

### Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). Set `VITE_API_URL` if the API is hosted somewhere other than `http://localhost:8000/api`.

### Demo accounts

- Visitor: **demo-user@zooverse.com** / **ZooVerseDemo!2026**
- Administrator: **demo-admin@zooverse.com** / **ZooVerseDemo!2026**

The sign-in screen also has one-click demo buttons. Change `JWT_SECRET_KEY` and demo passwords before any public deployment. Set `CORS_ORIGINS` to a JSON list of trusted frontend origins.

## Features

- User and administrator registration/login with bcrypt password hashes and signed JWTs.
- Zoo entry and timed BUGGY, ELEPHANT, and CAMEL bookings. Ride booking locks the slot row with `SELECT FOR UPDATE` in PostgreSQL, checks remaining capacity, and commits the booking and QR pass atomically.
- Monthly animal subscriptions with a 30-day pass.
- Single-use QR passes and an administrator validation screen.
- Admin animal and ride-slot management, plus booking and pass metrics.

For concurrent booking guarantees use PostgreSQL. SQLite is included only to make local development convenient; it does not implement row-level locks.

## Tests

```powershell
cd backend
..\venv\Scripts\python.exe -m pytest
```

The QR tests run with SQLite. The last-seat concurrency test runs when `TEST_DATABASE_URL` points to a PostgreSQL test database.

## Deploy

See [DEPLOYMENT.md](DEPLOYMENT.md) for the Render Blueprint and Neon PostgreSQL setup. The deployment keeps database credentials out of the repository and configures the production frontend/API origins.
