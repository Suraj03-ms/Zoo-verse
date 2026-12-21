# Zoo-Verse

A full-stack wildlife park demo built with FastAPI, SQLAlchemy 2, PostgreSQL/SQLite, and React.

## Run locally

Requirements: Python 3.11+ (tested with Python 3.14), Node.js 20+, and npm.

### One-command Windows launcher

From the project root in PowerShell, run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\start-zoo-verse.ps1
```

The launcher opens PowerShell windows for the API and frontend, then opens the site in your browser. Close those windows or press `Ctrl+C` in each one to stop the services.

### Docker Compose

With Docker Desktop running, start the frontend, API, and a separate PostgreSQL 19 container from the project root:

```powershell
docker compose up --build
```

Open [http://127.0.0.1:5177](http://127.0.0.1:5177); API docs are at [http://127.0.0.1:8002/docs](http://127.0.0.1:8002/docs). Compose shows all three services' logs in that terminal. Press `Ctrl+C` to stop them. The container database persists in a named Docker volume and is separate from the PostgreSQL installation on your computer.

To run the containers in the background, use `docker compose up --build -d`; view logs with `docker compose logs -f`, and stop the services with `docker compose down`.

### Backend

```powershell
cd E:\zoo-verse\backend
..\venv\Scripts\python.exe -m pip install -r requirements.txt
..\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

This workspace is configured to use PostgreSQL at `127.0.0.1:5432`, database `zoo_verse`; keep the PostgreSQL service running. The settings are read from the ignored `backend/.env` file. If that file is absent, the app uses `backend/zoo_verse.db` (SQLite). Tables and sample records are initialized on startup. API docs are at [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs).

### Frontend

Open another terminal:

```powershell
cd E:\zoo-verse\frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5176
```

Open [http://127.0.0.1:5176](http://127.0.0.1:5176). The ignored `frontend/.env` file points the frontend to `http://127.0.0.1:8001/api`.

### Demo accounts

- Visitor: **demo-user@zooverse.com** / **ZooVerseDemo!2026**
- Administrator: **demo-admin@zooverse.com** / **ZooVerseDemo!2026**

The sign-in screen also has one-click demo buttons. Set `JWT_SECRET_KEY` to a private secret and `CORS_ORIGINS` to a JSON list of trusted frontend origins when deploying. The one-click demo admin endpoint is public by design; use only sample data in a public demo deployment. Do not enter real visitor information unless demo admin access has first been disabled.

### Render deployment

The project can be deployed as three Render services from this repository:

1. Create a PostgreSQL database in Render and use its internal connection URL.
2. Create a Docker Web Service with root directory `backend` and health check path `/health`. Set `DATABASE_URL`, a private `JWT_SECRET_KEY`, and `ENVIRONMENT=production`.
3. Create a Static Site with root directory `frontend`, build command `npm ci && npm run build`, publish directory `dist`, and `VITE_API_URL` set to the deployed API URL plus `/api`.
4. Set backend `CORS_ORIGINS` to a JSON list containing the exact deployed frontend URL, then redeploy the backend.

The hosted database starts separately from the local Docker database; local records are not copied automatically. The API creates its tables and sample records on first startup.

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
