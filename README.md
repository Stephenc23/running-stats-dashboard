# Running Stats Dashboard Backend

Backend for a running analytics platform: GPS processing, pace/splits, and personalized training recommendations.

## Tech stack

- **API:** FastAPI (Python 3.12+)
- **Database:** PostgreSQL (async via asyncpg)
- **Cache / broker:** Redis
- **Background jobs:** Celery
- **GPS:** gpxpy, garmin-fit-sdk, geopy, Shapely
- **Maps:** MapLibre with MapTiler satellite photos, or [OpenFreeMap](https://openfreemap.org) streets without a key

## Setup

### Local (no Docker)

1. Create a virtualenv and install dependencies:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and set `DATABASE_URL` (and optionally `REDIS_URL`, `SECRET_KEY`).

3. Start PostgreSQL and Redis (or use Docker for just these):

   ```bash
   docker compose up -d db redis
   ```

4. Run migrations:

   ```bash
   alembic upgrade head
   ```

5. Start the API:

   ```bash
   uvicorn app.main:app --reload
   ```

6. (Optional) Start Celery worker for async GPX processing:

   ```bash
   celery -A app.workers.celery_app worker --loglevel=info
   ```

### Docker

One-command startup from the repo root:

```bash
make up
```

API: http://localhost:8000  
Docs: http://localhost:8000/docs

Helpful commands:

```bash
make logs      # stream service logs
make down      # stop everything
make api-shell # shell inside API container
```

## Frontend

A React dashboard runs in the `frontend/` folder. It uses Vite and proxies API requests to the backend.

1. Ensure the API is running (e.g. `make up` or `uvicorn app.main:app --reload`).
2. From the project root:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

3. Open **http://localhost:5173** in your browser. Sign up or log in, then use Dashboard, Runs, Training, and Add runs.

### Frontend on Vercel (with API on Render)

1. Import the repo in Vercel, root directory: `frontend`
2. Add environment variable:
   - `VITE_API_BASE` = `https://<your-render-api>.onrender.com` (no trailing slash)
3. Deploy (includes `vercel.json` for client-side routes)

If login shows `404: NOT_FOUND`, `VITE_API_BASE` is missing or wrong — the app is calling Vercel instead of Render.

## Render (Docker) deployment

The container now starts via `scripts/start-api.sh`, which:

1. runs `alembic upgrade head` (unless `RUN_MIGRATIONS=0`)
2. starts Uvicorn on `$PORT` (Render sets this automatically)

Set these environment variables in Render:

- `DATABASE_EXTERNAL_URL` = Postgres **External Database URL** (recommended on Render)
- `DATABASE_URL` can stay linked, but `DATABASE_EXTERNAL_URL` takes priority
- `REDIS_URL`
- `CELERY_BROKER_URL`
- `SECRET_KEY` = a long random string (required: the API will not start on Render without it)
- optional: `RUN_MIGRATIONS=1` (default)

If deploy logs show host like `dpg-xxxx-a` (no `.render.com`), Render is still using a
linked old Postgres URL. Fix with **one** of these:

1. **Discrete vars (easiest on Render)** — add to web service Environment:
   - `PGHOST` = `dpg-xxxx.oregon-postgres.render.com`
   - `PGPORT` = `5432`
   - `PGUSER`, `PGPASSWORD`, `PGDATABASE` from your Postgres dashboard
2. `DATABASE_EXTERNAL_URL` = full External Database URL
3. Unlink old Postgres from the web service, then set `DATABASE_URL` only

## API overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Register (email, password, full_name) |
| POST | `/api/auth/login` | Login → JWT (use in `Authorization: Bearer <token>`) |
| GET | `/api/runs` | List current user's runs |
| GET | `/api/runs/dashboard` | Dashboard stats (totals, this week/month, distance per week) |
| GET | `/api/runs/{id}` | Run detail with points and splits |
| POST | `/api/runs/upload-gpx` | Upload GPX file (form field `file`) |
| GET | `/api/runs/bests` | Personal bests over 1K, 5K, 10K and half marathon, and the longest run |
| POST | `/api/auth/demo` | Sign in to the read-only demo account, which has made-up runs |
| PATCH | `/api/runs/{id}` | Rename a run |
| DELETE | `/api/runs/{id}` | Delete a run |
| GET / PUT / DELETE | `/api/garmin` | Garmin connection: status, connect with a key, disconnect |
| POST | `/api/garmin/sync` | Import one page of runs from Garmin |
| GET | `/api/recommendations` | The next run to do, and the recent training it is based on |

## Tests

```bash
python -m unittest
```

## Garmin sync

Runs come from Garmin's [Personal API](https://developer.garmin.com/gc-developer-program/personal/personal-api). Each user
creates a key on [Garmin Connect](https://connect.garmin.com/app/settings/personalApiToken) and pastes it on the Add runs
page. The key is stored encrypted with `SECRET_KEY`, so changing `SECRET_KEY` means connecting again. New runs are fetched
when the dashboard is opened.

Garmin allows about 100 requests at a time, and each run needs one. A long history therefore arrives in parts: the import
stops when Garmin says so, remembers its place, and carries on once the wait is over.

Since December 2026 Garmin refuses requests from cloud servers such as Render, so a hosted site can't connect to it and
offers GPX upload instead. To get your own runs onto it, sync them on your computer and send them on:

1. Create an account with the same email on the live site and in the local app, and connect Garmin in the local app.
2. Put the live database's connection string in `.env` as `LIVE_DATABASE_URL`.
3. Run `docker compose up -d live-sync`. It checks every hour while Docker is running.

Garmin offers this API for people reading their own data, not for commercial apps with many users.

## Environment variables

See `.env.example`. Main ones:

- `DATABASE_URL` – PostgreSQL URL with `+asyncpg` for the API.
- `REDIS_URL` / `CELERY_BROKER_URL` – Redis for cache and Celery.
- `SECRET_KEY` – Used for JWT signing; set a strong value in production.
- `BREVO_API_KEY`, `EMAIL_FROM`, `FRONTEND_URL` – Password reset emails. Until they are set, people can't reset a password.
- `VITE_CONTACT_EMAIL` – Contact address shown on the privacy page (frontend).
- `VITE_MAPTILER_KEY` – Satellite photos on the run map (frontend, see `frontend/.env.example`). Free for personal use.

## License

MIT
