# Airrigate – Field Telemetry API

A backend API for collecting, validating, storing, and analysing agricultural field telemetry from farm devices.

The application receives sensor readings from irrigation systems, validates incoming data, stores valid readings in PostgreSQL, records rejected readings, and provides APIs for daily summaries, irrigation events, and missing-data detection.

## Tech Stack

- Python 3.11+
- FastAPI
- PostgreSQL 16
- SQLAlchemy
- Pydantic
- Alembic
- Docker and Docker Compose
- Pytest

## Features

- Gateway-key authentication for telemetry ingestion.
- Separate gateway credentials for each farm.
- Batch ingestion of up to 500 readings per request.
- Per-reading validation with indexed rejection details.
- Duplicate reading detection using device ID and sequence number.
- Cursor-based reading pagination.
- Detection of missing reading intervals.
- Daily zone-level telemetry summaries.
- Date-filtered irrigation event detection.
- Rejection history with optional reason filtering.
- PostgreSQL database migrations using Alembic.
- Docker Compose setup for running the API and database together.
- Automated tests using Pytest.

## Project Structure

```text
airrigate-backend/
├── alembic/                  # Database migrations
├── app/
│   ├── models/               # SQLAlchemy database models
│   ├── routes/               # API endpoints
│   ├── schemas/              # Pydantic schemas
│   ├── services/             # Business logic
│   ├── utils/                # Shared utilities
│   ├── database.py
│   └── main.py
├── data/
│   ├── seed.json
│   └── telemetry.jsonl
├── scripts/
│   ├── seed_db.py
│   └── replay_telemetry.py
├── tests/
├── Dockerfile
├── .dockerignore
├── docker-compose.yml
├── alembic.ini
├── requirements.txt
├── .env.example
└── README.md
```

## Setup and Run

### 1. Clone the repository

```bash
git clone https://github.com/erafali/airrigate-backend.git
cd airrigate-backend
```

### 2. Configure environment variables

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

The `.env` file must contain:

```env
DATABASE_URL=postgresql+psycopg://airrigate_user:airrigate_pass@localhost:5433/airrigate_db
GREEN_ACRES_GATEWAY_KEY=your_green_acres_secret
HILL_ORCHARD_GATEWAY_KEY=your_hill_orchard_secret
```

Replace the placeholder gateway values with strong, randomly generated secrets.

Do not commit `.env` or share its contents. The `.env.example` file contains placeholders only.

### 3. Run the complete application using Docker Compose

Make sure Docker Desktop is running.

Build the API image and start both services:

```powershell
docker compose up --build -d
```

Docker Compose:

1. Starts the PostgreSQL database.
2. Waits for the database health check to pass.
3. Starts the FastAPI container.
4. Applies database migrations using Alembic.
5. Loads initial farms, zones, and devices using the seed script.
6. Starts the FastAPI application using Uvicorn.

The API container connects to PostgreSQL using the internal Docker service hostname `db`.

### 4. Check running containers

```powershell
docker compose ps
```

The services are:

- `airrigate-postgres`
- `airrigate-api`

### 5. View application logs

FastAPI logs:

```powershell
docker compose logs -f api
```

PostgreSQL logs:

```powershell
docker compose logs -f db
```

### 6. Open the API

- API: http://127.0.0.1:8000
- Swagger documentation: http://127.0.0.1:8000/docs

### 7. Stop the application

```powershell
docker compose down
```

This stops and removes the containers but preserves the PostgreSQL named volume.

To remove the containers and stored database volume as well:

```powershell
docker compose down -v
```

**Warning:** The `-v` option deletes the persisted PostgreSQL data.

## Alternative: Run Locally Without the API Container

The application can also be run directly from a local Python environment.

### 1. Create and activate a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Start PostgreSQL only

```powershell
docker compose up -d db
```

### 4. Load environment variables into PowerShell

```powershell
Get-Content .env | ForEach-Object {
    if ($_ -match '^\s*([^#][^=]*)=(.*)$') {
        [Environment]::SetEnvironmentVariable(
            $matches[1].Trim(),
            $matches[2].Trim(),
            "Process"
        )
    }
}
```

### 5. Apply database migrations

```powershell
alembic upgrade head
```

### 6. Seed the database

```powershell
python -m scripts.seed_db
```

This loads the initial farms, zones, and devices from `data/seed.json` and assigns the gateway credentials from environment variables.

### 7. Start the API locally

```powershell
uvicorn app.main:app --reload
```

Open:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API root |
| POST | `/telemetry` | Submit a batch of telemetry readings |
| GET | `/devices/{device_id}/readings` | Retrieve readings with cursor pagination |
| GET | `/devices/{device_id}/gaps` | Detect missing intervals |
| GET | `/zones/{zone_id}/daily` | Retrieve daily zone summaries |
| GET | `/zones/{zone_id}/irrigation-events` | Retrieve irrigation events within a date range |
| GET | `/farms/{farm_id}/rejections` | Retrieve rejected telemetry records |

### Telemetry Authentication

The `POST /telemetry` endpoint requires the `X-Gateway-Key` header.

Each farm has its own gateway credential:

- Green Acres uses `GREEN_ACRES_GATEWAY_KEY`.
- Hill Orchard uses `HILL_ORCHARD_GATEWAY_KEY`.

Example request header:

```text
X-Gateway-Key: your_farm_gateway_secret
```

The gateway key identifies the farm sending the telemetry. Devices must belong to the authenticated farm.

### Reading Validation

Each reading is validated independently. An invalid reading does not cause the entire batch to fail.

Validation includes:

- Device exists and belongs to the authenticated farm.
- Timestamp is a valid ISO 8601 timestamp with timezone information.
- Timestamp is not more than five minutes ahead of server time.
- Flow meter value is between 0 and 2,000 litres.
- Soil moisture value is between 0 and 100 percent.
- Duplicate readings with the same `(device_id, seq)` are skipped.

Rejection reasons include:

- `unknown_device`
- `invalid_timestamp`
- `future_timestamp`
- `out_of_range`

Rejected items include their zero-based index within the submitted batch and the rejection reason.

Requests containing more than 500 readings return HTTP 413.

Missing or invalid gateway keys return HTTP 401.

### Reading Pagination

The device readings endpoint supports:

- `from`: Optional starting timestamp.
- `to`: Optional ending timestamp.
- `cursor`: Pagination token.
- `limit`: Number of readings to return, between 1 and 500.

Cursor-based pagination retrieves readings in timestamp order without relying on offset pagination.

### Daily Reports

The daily report endpoint provides:

- `water_litres`: Total recorded water consumption.
- `avg_moisture`: Average soil moisture percentage.
- `min_moisture`: Minimum soil moisture percentage.
- `completeness`: Per-device reading counts and completeness percentage.

Daily reports use the farm's local timezone for date grouping. Timestamps returned by the API are in UTC.

### Missing-Data Detection

The device gaps endpoint identifies consecutive readings more than 30 minutes apart.

It returns the start and end timestamps of each detected gap and the number of missing 15-minute slots.

### Irrigation Events

The irrigation event endpoint accepts:

- `from`: Starting date.
- `to`: Ending date.

It identifies continuous periods of positive flow-meter readings within the requested date range.

An event ends when:

- A flow-meter reading becomes zero.
- The next reading is more than 15 minutes after the previous reading.

Each event includes its device ID, start time, end time, number of readings, and total recorded litres.

### Rejection History

The farm rejections endpoint returns rejected telemetry records for a particular farm.

An optional `reason` query parameter can filter records by rejection reason.

Each record includes its ID, received timestamp, original payload, and rejection reason.

## Database Design

The database contains five main entities:

- **Farm:** Stores farm details, timezone, and gateway key.
- **Zone:** Belongs to a farm and stores its name and area.
- **Device:** Belongs to a zone and identifies the device type.
- **Reading:** Stores timestamped telemetry values for devices.
- **Rejection:** Stores invalid telemetry payloads and their rejection reasons.

### Important Database Constraints and Indexes

- Foreign keys maintain relationships between farms, zones, devices, and readings.
- A unique constraint on `(device_id, seq)` prevents duplicate readings.
- A check constraint restricts device types to `flow_meter` and `soil_moisture`.
- An index on `(device_id, ts)` supports time-based reading queries.
- A unique rejection fingerprint prevents repeated copies of the same rejected payload from being stored.

Alembic is used to manage database schema changes.

## Sample Data

The project includes two input files:

| File | Purpose |
|---|---|
| `data/seed.json` | Contains initial farm, zone, device, and timezone information |
| `data/telemetry.jsonl` | Contains 1,150 sample sensor readings |

Gateway credentials are supplied separately through environment variables and are not stored in the seed data.

The seed script loads the initial farm, zone, and device information into PostgreSQL.

## Replay the Sample Telemetry

Start the API first, using either Docker Compose or the local setup.

Activate the local Python virtual environment if it is not already active.

Run:

```powershell
python -m scripts.replay_telemetry
```

The replay script:

1. Reads `data/telemetry.jsonl`.
2. Loads the sample sensor readings.
3. Separates readings by farm using their device ID prefixes.
4. Divides each farm's readings into batches of 100.
5. Sends HTTP POST requests to `/telemetry`.
6. Uses the appropriate farm gateway key.
7. Collects accepted, duplicate, and rejected counts.

The script reads the local `.env` file for gateway credentials.

### Verified Replay Results

A replay against the populated development database produced:

| Result | Count |
|---|---:|
| Readings sent | 1,150 |
| Newly accepted | 1 |
| Duplicates | 1,144 |
| Rejected | 5 |
| **Total processed** | **1,150** |

The five rejected readings in that replay had these reasons:

| Reason | Count |
|---|---:|
| `unknown_device` | 1 |
| `out_of_range` | 2 |
| `invalid_timestamp` | 1 |
| `future_timestamp` | 1 |
| **Total** | **5** |

The replay results demonstrate duplicate detection and independent validation of incoming readings. The newly accepted reading belonged to Hill Orchard.

These counts describe one verified run against an already populated development database. Results can differ when the database starts empty.

## Inspect the PostgreSQL Database

Connect to PostgreSQL running inside Docker:

```powershell
docker compose exec db psql -U airrigate_user -d airrigate_db
```

List the database tables:

```sql
\dt
```

Check farms:

```sql
SELECT * FROM farms;
```

Check zones:

```sql
SELECT * FROM zones;
```

Check devices:

```sql
SELECT * FROM devices;
```

Count valid readings:

```sql
SELECT COUNT(*) FROM readings;
```

Count rejected readings:

```sql
SELECT COUNT(*) FROM rejections;
```

View rejection reasons:

```sql
SELECT reason, COUNT(*)
FROM rejections
GROUP BY reason;
```

Exit PostgreSQL:

```sql
\q
```

## Run Tests

Install the project dependencies and run:

```powershell
pytest -v
```

The test suite contains 12 passing tests covering:

- Successful telemetry ingestion.
- Duplicate detection.
- Missing and invalid gateway keys.
- Batch size limit.
- Unknown devices.
- Out-of-range values.
- Invalid timestamps.
- Future timestamps.
- Reading pagination.
- Gap detection.
- Unknown device lookup.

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
- Daily completeness is calculated using 96 expected readings per device per day.
- API response timestamps are returned in UTC.

## Possible Improvements

- Store gateway credentials as secure hashes.
- Add rate limiting for gateway requests.
- Add structured request logging and request IDs.
- Add CI workflows for automated testing.
- Add more integration tests against PostgreSQL.
- Add additional tests for timezone handling and irrigation event boundary cases.