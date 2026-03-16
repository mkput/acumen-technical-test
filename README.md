# Technical Test – Customer Mock API & Data Ingestion Pipeline

This repository contains two related services:

- **mock-customer-server** – Flask API that serves mock customer data.
- **data-ingestion-pipeline** – FastAPI service that ingests the mock data into PostgreSQL using the **dlt** library, and exposes read APIs on top of the ingested data.

Both services are containerized with Docker and have separate `docker-compose` files for **development** and **simple production-style** runs.

---

## 1. Prerequisites

- Docker & Docker Compose
- Make sure ports below are free on your machine:
  - `5000` – Flask mock customer API
  - `8000` – FastAPI ingestion service
  - `5432` – PostgreSQL (used by the ingestion pipeline)

---

## 2. mock-customer-server (Flask)

### 2.1. Project layout

```text
mock-customer-server/
  app/
    app.py           # Flask app & routes
  data/
    customers.json   # Mock customer dataset
  Dockerfile
  docker-compose.yml
  docker-compose.dev.yml
  requirements.txt
```

### 2.2. Development – auto reload

From the repo root:

```bash
cd mock-customer-server
docker compose -f docker-compose.dev.yml up --build
```

This will:
- Run Flask in development mode with auto-reload.
- Mount the source code into the container, so changes to `app/app.py` or `data/customers.json` are picked up automatically.

**Base URL**: `http://localhost:5000`

### 2.3. Available endpoints

- `GET /`
  - Health/info endpoint.
  - Returns: `{"message": "Flask API running in Docker"}`

- `GET /health`
  - Health check.
  - Returns: `{"status": "ok"}`

- `GET /customers`
  - Returns paginated customers from `data/customers.json`.
  - Query parameters:
    - `page` – default `1`
    - `limit` – default `10`
  - Response:

    ```json
    {
      "data": [ /* customers */ ],
      "page": 1,
      "total": 24,
      "limit": 10
    }
    ```

- `GET /customers/<customer_id>`
  - Returns a single customer by `customer_id`.
  - `404` when not found.

### 2.4. Simple production-style run

```bash
cd mock-customer-server
docker compose up --build
```

This uses `gunicorn` as the WSGI server (no auto-reload).

---

## 3. data-ingestion-pipeline (FastAPI + PostgreSQL + dlt)

### 3.1. Project layout

```text
data-ingestion-pipeline/
  app/
    main.py                    # FastAPI app factory, includes routers, init DB
    core/
      config.py                # Central configuration (DB URL, mock base URL)
    db/
      base.py                  # SQLAlchemy Base
      session.py               # Engine + SessionLocal + get_db() dependency
      init_db.py               # create_all on startup
    models/
      customer.py              # SQLAlchemy Customer model
    schemas/
      customer.py              # Pydantic DTOs for Customer and responses
    services/
      ingestion_service.py     # Business logic (fetch from Flask + dlt ingest)
    api/
      v1/
        router.py              # Aggregate router
        endpoints/
          customers.py         # /api/ingest, /api/customer, /api/customer/{id}
  Dockerfile
  docker-compose.yml
  docker-compose.dev.yml
  requirements.txt
  .env                         # Local overrides (optional)
```

### 3.2. Environment variables

All DB-related values default to sensible values, but can be overridden via `.env` or environment:

- `DB_HOST` – default `postgres`
- `DB_PORT` – default `5432`
- `DB_NAME` – default `customers_db`
- `DB_USER` – default `customers_user`
- `DB_PASSWORD` – default `customers_password`
- `MOCK_CUSTOMER_BASE_URL` – default `http://host.docker.internal:5000`

> Note: `host.docker.internal` allows the ingestion service container to reach the Flask service running on your host at port `5000`. If you run both services in the same Docker network, you can change this to the Flask service name instead.

### 3.3. Development – auto reload + local Postgres

From the repo root:

```bash
cd data-ingestion-pipeline
docker compose -f docker-compose.dev.yml up --build
```

This will:
- Start a Postgres 16 container on port `5432`.
- Start FastAPI with `uvicorn` and `--reload` on port `8000`.
- Mount the project folder into the container for live code reloads.

**Base URL**: `http://localhost:8000`

### 3.4. Database schema

The `customers` table is created automatically on FastAPI startup via SQLAlchemy:

```sql
CREATE TABLE IF NOT EXISTS customers (
  customer_id     VARCHAR(50) PRIMARY KEY,
  first_name      VARCHAR(100) NOT NULL,
  last_name       VARCHAR(100) NOT NULL,
  email           VARCHAR(255) NOT NULL,
  phone           VARCHAR(20),
  address         TEXT,
  date_of_birth   DATE,
  account_balance DECIMAL(15,2),
  created_at      TIMESTAMP
);
```

### 3.5. Ingestion flow (FastAPI + dlt)

1. FastAPI endpoint `POST /api/ingest` memanggil mock-customer-server:
   - `GET {MOCK_CUSTOMER_BASE_URL}/customers?page=1&limit=100`

2. Data di-transform agar sesuai schema tabel:
   - `customer_id` → string
   - `date_of_birth` → `datetime.date`
   - `created_at` → `datetime` (dari ISO string)

3. **dlt** pipeline dijalankan:

   ```python
   pipeline.run(
       customers,
       table_name="customers",
       write_disposition="merge",
       primary_key="customer_id",
   )
   ```

   - `write_disposition="merge"` + `primary_key="customer_id"` berarti:
     - INSERT kalau `customer_id` belum ada.
     - UPDATE kalau `customer_id` sudah ada (**upsert**).

4. Endpoint mengembalikan ringkasan:

   ```json
   {
     "status": "success",
     "message": "Customers ingested successfully",
     "records_processed": 24
   }
   ```

### 3.6. Available endpoints (FastAPI)

Base URL: `http://localhost:8000`

#### 3.6.1. Ingest data from Flask

- `POST /api/ingest`

Triggers:
- Fetch customers from the Flask mock server.
- Upsert into PostgreSQL via dlt.

Response:

```json
{
  "status": "success",
  "message": "Customers ingested successfully",
  "records_processed": 24
}
```

#### 3.6.2. Get all customers (with pagination)

- `GET /api/customer`
  - Query params:
    - `page` – default `1`
    - `limit` – default `10`

Response:

```json
{
  "data": [
    {
      "customer_id": "1",
      "first_name": "John",
      "last_name": "Smith",
      "email": "john.smith@example.com",
      "phone": "+1-202-555-0101",
      "address": "101 Maple Street, New York, NY",
      "date_of_birth": "1988-03-15",
      "account_balance": 1250000.5,
      "created_at": "2024-01-10T09:15:00"
    }
    // ...
  ],
  "page": 1,
  "limit": 10,
  "total": 24,
  "total_pages": 3
}
```

#### 3.6.3. Get customer by ID

- `GET /api/customer/{customer_id}`

Success response:

```json
{
  "status": "success",
  "data": {
    "customer_id": "1",
    "first_name": "John",
    "last_name": "Smith",
    "email": "john.smith@example.com",
    "phone": "+1-202-555-0101",
    "address": "101 Maple Street, New York, NY",
    "date_of_birth": "1988-03-15",
    "account_balance": 1250000.5,
    "created_at": "2024-01-10T09:15:00"
  }
}
```

Not found:

```json
{
  "detail": "Customer not found"
}
```

#### 3.6.4. Health / root

- `GET /`
  - Returns: `{"message": "FastAPI running in Docker"}`

- `GET /health`
  - Returns: `{"status": "ok"}`

---

## 4. Typical local workflow

### 4.1. Single command – run all services

From the **repository root** (`technical-test-acumen`):

```bash
docker compose up --build
```

This single command will:
- Build and start **Flask mock-customer-server** on port `5000`.
- Build and start **FastAPI data-ingestion-pipeline** on port `8000`.
- Start **PostgreSQL** on port `5432`.

In this setup, FastAPI calls Flask via internal Docker DNS:

```text
MOCK_CUSTOMER_BASE_URL = http://mock-customer-server:5000
```

Then you can:

- Trigger ingestion:

  ```bash
  curl -X POST http://localhost:8000/api/ingest
  ```

- Query customers:

  ```bash
  curl "http://localhost:8000/api/customer?page=1&limit=10"
  curl "http://localhost:8000/api/customer/1"
  ```

### 4.2. Optional: run dev stacks separately

If you prefer dev mode with auto-reload per service:

1. **Flask (mock-customer-server)**:

   ```bash
   cd mock-customer-server
   docker compose -f docker-compose.dev.yml up --build
   ```

2. **FastAPI + Postgres (data-ingestion-pipeline)**:

   ```bash
   cd data-ingestion-pipeline
   docker compose -f docker-compose.dev.yml up --build
   ```

---

## 5. Notes

- This setup is designed for a **technical test** / **local development**:
  - Schema is created with `create_all` on startup.
  - No migrations (Alembic) are wired in.
- For production hardening, consider:
  - Adding Alembic migrations.
  - Restricting `host.docker.internal` usage and using an internal Docker network instead.
  - Tightening Postgres authentication and resource limits.

