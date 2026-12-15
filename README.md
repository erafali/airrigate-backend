# Airrigate – Field Telemetry API

A backend API for collecting, validating, storing, and analysing agricultural field telemetry from farm devices.

## Tech Stack

- Python 3.11+
- FastAPI
- PostgreSQL 16
- SQLAlchemy
- Pydantic
- Alembic
- Docker Compose
- Pytest

## Features

- Gateway-key authentication for telemetry ingestion.
- Batch ingestion of up to 500 readings per request.
- Per-reading validation with rejection reasons.
- Duplicate reading detection using device ID and sequence number.
- Cursor-based reading pagination.
- Detection of missing reading intervals.
- Daily zone-level telemetry summaries.
- Irrigation event detection.
- Rejection history with optional reason filtering.

## Project Structure

```text
airrigate-backend/
├── alembic/              # Database migrations
├── app/
│   ├── models/           # SQLAlchemy database models
│   ├── routes/           # API endpoints
│   ├── schemas/          # Pydantic schemas
│   ├── services/         # Business logic
│   ├── utils/            # Shared utilities
│   ├── database.py
│   └── main.py
├── data/
│   ├── seed.json
│   └── telemetry.jsonl
├── scripts/
│   ├── seed_db.py
│   └── replay_telemetry.py
├── tests/
├── docker-compose.yml
├── alembic.ini
├── requirements.txt
└── README.md
```

## Setup and Run

### 1. Clone the repository

```bash
git clone https://github.com/erafali/airrigate-backend.git
cd airrigate-backend
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

The `.env` file should contain:

```env
DATABASE_URL=postgresql+psycopg://airrigate_user:airrigate_pass@localhost:5433/airrigate_db
```

### 5. Start PostgreSQL

Make sure Docker Desktop is running, then execute:

```powershell
docker compose up -d db
```

### 6. Apply database migrations

```powershell
alembic upgrade head
```

### 7. Seed the database

```powershell
python -m scripts.seed_db
```

### 8. Start the API

```powershell
uvicorn app.main:app --reload
```

The API will be available at:

- API: http://127.0.0.1:8000
- Swagger documentation: http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/telemetry` | Submit a batch of telemetry readings |
| GET | `/devices/{device_id}/readings` | Retrieve device readings with cursor pagination |
| GET | `/devices/{device_id}/gaps` | Detect gaps in device readings |
| GET | `/zones/{zone_id}/daily` | Retrieve daily zone summaries |
| GET | `/zones/{zone_id}/irrigation-events` | Retrieve detected irrigation events |
| GET | `/farms/{farm_id}/rejections` | Retrieve rejected telemetry records |

### Telemetry authentication

The `POST /telemetry` endpoint requires the `X-Gateway-Key` header.

Example:

```text
X-Gateway-Key: ga-gw-7f3c91
```

The gateway key must belong to the farm associated with the submitted devices.

### Reading validation

Each reading is validated independently. Invalid readings are recorded as rejections rather than causing the entire batch to fail.

Rejection reasons include:

- `unknown_device`
- `invalid_timestamp`
- `future_timestamp`
- `out_of_range`

Duplicate readings with the same `(device_id, seq)` are skipped.

Requests containing more than 500 readings return HTTP 413. Missing or invalid gateway keys return HTTP 401.

## Database Design

The database contains four main entities:

- **Farm:** Stores farm details, timezone, and gateway key.
- **Zone:** Belongs to a farm and stores its name and area.
- **Device:** Belongs to a zone and identifies the device type.
- **Reading:** Stores timestamped telemetry values for devices.

A separate **Rejection** table stores invalid telemetry payloads and their rejection reasons.

Important database constraints and indexes:

- Foreign keys maintain relationships between farms, zones, devices, and readings.
- A unique constraint on `(device_id, seq)` prevents duplicate readings.
- A check constraint restricts device types to supported values.
- An index on `(device_id, ts)` supports time-based reading queries.
- A unique rejection fingerprint prevents repeated copies of the same rejected payload from being stored.

Alembic is used to manage database schema changes.

## Replay the Sample Telemetry

Start the API first, then run:

```powershell
python scripts/replay_telemetry.py
```

The script reads the supplied `data/telemetry.jsonl` file and submits readings in batches.

### Replay results

First replay:

| Result | Count |
|---|---:|
| Readings sent | 1,150 |
| Accepted | 1,141 |
| Duplicates | 3 |
| Rejected | 6 |

Replaying the same dataset again:

| Result | Count |
|---|---:|
| Readings sent | 1,150 |
| Newly accepted | 0 |
| Duplicates | 1,144 |
| Rejected | 6 |

The second replay demonstrates idempotent ingestion: previously accepted readings are not inserted again, and previously recorded rejected payloads are not stored repeatedly.

The six unique rejection records were distributed across these reasons:

| Reason | Count |
|---|---:|
| `unknown_device` | 2 |
| `out_of_range` | 2 |
| `invalid_timestamp` | 1 |
| `future_timestamp` | 1 |

## Run Tests

```powershell
pytest -v
```

The test suite currently contains 12 passing tests covering:

- Successful telemetry ingestion
- Duplicate detection
- Missing and invalid gateway keys
- Batch size limit
- Unknown devices
- Out-of-range values
- Invalid timestamps
- Future timestamps
- Reading pagination
- Gap detection
- Unknown device lookup

The automated tests use an isolated in-memory SQLite database so they do not modify the PostgreSQL development database.

## Assumptions

- Timestamps must include timezone information.
- Timestamps more than five minutes in the future are rejected.
- Flow meter values are valid between 0 and 2,000 litres.
- Soil moisture values are valid between 0 and 100 percent.
- Duplicate readings are identified by device ID and sequence number.
- Farm-local dates are used for daily summaries.
- A gap is reported when consecutive readings are more than 30 minutes apart.
- Irrigation events are derived from consecutive positive flow readings and end when flow reaches zero or the next reading is more than 15 minutes later.
- API response timestamps are returned in UTC.

## Possible Improvements

- Add rate limiting for gateway requests.
- Store gateway keys as secure hashes.
- Add structured request logging and request IDs.
- Add CI workflows for automated testing.
- Add more integration tests against PostgreSQL.
