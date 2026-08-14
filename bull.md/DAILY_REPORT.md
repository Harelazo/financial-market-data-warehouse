# DAILY_REPORT.md

## Project

Project 3 — Financial Market Data Warehouse

## Last Updated

2026-08-14

---

# Project Progress

Completed:

* Sprint 1 — Feasibility, API Fundamentals, and Project Definition
* Sprint 2 — Repository Setup and Configuration
* Sprint 3 — API Client
* Sprint 4 — Raw Data Layer
* Sprint 5 — Transformation and Normalization
* Sprint 6 — Validation
* Sprint 7 — PostgreSQL Fundamentals and Docker Database
* Sprint 8 — Staging Schema and Initial Load
* Sprint 9 — Pipeline Run History and State
* Sprint 10 — Incremental Extraction
* Sprint 11 — Incremental Upserts and Correction Handling
* Sprint 12 — Warehouse Modeling and Loading
* Sprint 13 — Analytical SQL
* Reliability, Retries, Logging, and Observability
* Sprint 16 — Testing Gaps
* Sprint 17 — Containerize the Pipeline

Next:

**Sprint 18 — Dynamic Ticker + User-Facing Analytics**

---

# Core Pipeline

Implemented end-to-end flow:

```text
Twelve Data API
→ raw response preservation
→ replay
→ transformation
→ validation
→ PostgreSQL staging
→ incremental upserts
→ warehouse dimensions
→ warehouse fact table
→ pipeline state
→ pipeline run completion
```

Current stream is still hard-coded to:

```text
source_name = twelve_data
symbol = AAPL
interval = 1day
```

Dynamic ticker support is planned for Sprint 18.

---

# Incremental Loading

Implemented watermark-based incremental extraction using:

```text
pipeline_state.last_successful_date
```

Current configuration:

```text
full_load_start_date = 2021-01-01
overlap_days = 3
```

The overlap window deliberately re-requests recent observations so provider corrections can update existing data through idempotent upserts.

Important distinction:

```text
overlap
→ may retrieve and update historical dates

pipeline watermark
→ represents furthest confirmed successful progress
→ must not move backwards
```

---

# Warehouse

Implemented:

* `dim_exchange`
* `dim_asset`
* `dim_date`
* `fact_daily_market_price`

Warehouse loading is idempotent and supports provider corrections without creating duplicate facts.

---

# Analytical SQL

Sprint 13 was intentionally closed after five meaningful analytical features:

1. `get_return_since_date(...)`
2. `get_moving_average_info(...)`
3. `get_daily_price_change(...)`
4. `get_distance_from_all_time_high(...)`
5. `get_rolling_volatility_info(...)`

Practiced:

* CTEs
* aggregate functions
* `CASE`
* `FILTER`
* `ROW_NUMBER`
* `LAG`
* window functions
* rolling windows
* `STDDEV_SAMP`
* trading-row versus calendar-day reasoning

No additional analytics should be added only for feature count.

---

# Reliability, Retries, Logging, and Observability

Completed reliability work around the API and pipeline.

Implemented:

* retries for `Timeout`
* retries for `ConnectionError`
* retries for HTTP `429`, `500`, `502`, `503`, `504`
* exponential backoff
* no retry for permanent failures such as HTTP `401`
* structured logging with Python `logging`
* retry warnings
* success observability
* failure observability using `logger.exception`
* no-data observability
* `pytest caplog` coverage for important logging behavior

Transaction boundaries were reviewed.

Decision:

Do **not** perform a large transaction-ownership refactor now.

Reason:

The current architecture already has strong recovery properties through:

* idempotent upserts
* overlap extraction
* safe reruns
* pipeline state tracking

A transaction redesign would require disproportionate architectural change at this stage.

---

# Sprint 16 — Testing Gaps

Completed a focused Testing Gap Analysis.

The sprint deliberately added only five high-value tests:

1. successful `main()` orchestration
2. failure does not advance state
3. no-data successful empty run
4. no-work skips extraction
5. pipeline state cannot move backwards

Important behavior protected:

```text
successful run
→ state advances only to confirmed stored data

failed run
→ state does not advance

no-data / no-work
→ successful zero-row run
→ state does not advance

older watermark
→ cannot replace newer watermark
```

Historical observations may still be re-read and updated through `overlap_days`.

All tests passed.

---

# Sprint 17 — Containerize the Pipeline

Goal:

Run both the Python pipeline and PostgreSQL through Docker Compose without changing pipeline business logic.

## Dockerfile

Added a Dockerfile for the Python application.

The application image:

```text
starts from Python 3.14 slim
→ uses /app as working directory
→ installs requirements.txt dependencies
→ copies src/
→ runs python -m src.main
```

The pipeline was successfully built into a Docker image.

A direct container run confirmed that:

```text
image builds correctly
→ src.main starts correctly
→ application configuration is read from environment variables
```

The initial direct run failed only because PostgreSQL environment variables had not yet been injected into the standalone container, which was expected.

---

## .dockerignore

Added `.dockerignore`.

Excluded unnecessary or sensitive files from the Docker build context, including:

```text
.env
.venv/
__pycache__/
*.pyc
.pytest_cache/
.git/
.gitignore
data/raw/
```

Important distinction:

```text
.gitignore
→ controls Git tracking

.dockerignore
→ controls Docker build context
```

Secrets are not baked into the application image.

---

## Docker Compose Application Service

The existing `compose.yaml` already contained the PostgreSQL `database` service.

Added a Python `pipeline` service.

Current architecture:

```text
Docker Compose
│
├── pipeline
│   └── Python application
│
└── database
    └── PostgreSQL
```

The pipeline image is built from the local Dockerfile using:

```text
build: .
```

---

## Environment Variables

The pipeline service loads runtime configuration from `.env`.

Sensitive values remain outside Git.

The application continues using its existing configuration layer:

```text
os.getenv(...)
```

No Docker-specific logic was added to pipeline business logic.

Important networking override:

```text
POSTGRES_HOST=database
POSTGRES_PORT=5432
```

When Python runs directly on the host:

```text
localhost:5432
```

When Python runs inside Docker Compose:

```text
database:5432
```

The service name `database` acts as the PostgreSQL hostname inside the Compose network.

---

## Container Networking

Docker Compose networking now connects:

```text
pipeline container
        ↓
database:5432
        ↓
PostgreSQL container
```

The pipeline does not use `localhost` to reach PostgreSQL from inside Docker.

Container-to-container traffic uses the internal PostgreSQL port.

The published PostgreSQL port remains available for host-side tools when needed.

---

## Startup Order and Health Check

The PostgreSQL service already contained a health check using:

```text
pg_isready
```

The pipeline now depends on:

```text
database
→ condition: service_healthy
```

Startup sequence:

```text
database container starts
→ PostgreSQL initializes
→ health check passes
→ database becomes healthy
→ pipeline starts
```

This prevents the pipeline from trying to connect before PostgreSQL is ready.

---

## PostgreSQL Persistence

PostgreSQL continues using the existing named volume:

```text
postgres_data
```

This keeps database files independent from the PostgreSQL container lifecycle.

Containers can be recreated without losing the stored database.

---

## Raw Layer Persistence

The Python pipeline writes raw API responses under:

```text
data/raw/
```

Because the pipeline now runs inside a temporary container, raw files must not remain only inside the container filesystem.

Added a bind mount:

```text
./data/raw
→ /app/data/raw
```

Result:

```text
pipeline writes /app/data/raw/...
→ Docker maps it to local ./data/raw/...
→ files remain after the pipeline container exits
```

Verified that new raw response files are created in the host project's `data/raw` directory.

---

## Full Docker Compose Run

Successfully executed:

```text
docker compose up --build
```

Observed sequence:

```text
pipeline image built
→ PostgreSQL container running
→ PostgreSQL health check passed
→ pipeline container started
→ database connection passed
→ database initialized
→ Twelve Data extraction succeeded
→ raw response saved
→ transformation succeeded
→ validation passed
→ staging load completed
→ pipeline run marked successful
→ pipeline container exited with code 0
```

Example successful run:

```text
rows_extracted = 9
rows_inserted = 5
rows_updated = 1
rows_rejected = 0
```

`exit code 0` confirms normal completion of the batch pipeline.

---

## Container Lifecycle Verification

Verified container recreation using:

```text
docker compose down
docker compose up --build
```

The application remained functional after recreation.

Persistence behavior:

```text
PostgreSQL data
→ survives through postgres_data volume

raw API responses
→ survive through host bind mount
```

The pipeline container is intentionally short-lived:

```text
start
→ execute pipeline
→ finish
→ exit successfully
```

It does not need to remain running after the batch job finishes.

---

## .env.example

Added `.env.example` for reproducible setup on another machine.

It documents the required variables without exposing real credentials:

```text
TWELVE_DATA_API_KEY
POSTGRES_HOST
POSTGRES_PORT
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
```

Expected setup for another developer:

```text
clone repository
→ create .env from .env.example
→ provide API key and database password
→ run Docker Compose
```

`.env` remains ignored by Git.

---

# Sprint 17 Result

Sprint 17 is complete.

The system can now be run as:

```text
Docker Compose
│
├── Python pipeline container
└── PostgreSQL container
```

Important properties:

* no pipeline business-logic refactor
* reproducible Python environment
* dependencies installed inside the image
* runtime configuration injected through environment variables
* secrets kept outside the image and Git
* container-to-container PostgreSQL networking
* health-aware startup order
* persistent PostgreSQL storage
* persistent raw API response storage
* successful clean container recreation
* successful end-to-end pipeline execution through Docker Compose

---

# Current Important Decisions

* Keep Twelve Data as the provider.
* Keep daily market data.
* Preserve raw API responses.
* Maintain idempotent staging and warehouse upserts.
* Use a 3-day overlap window for provider corrections.
* Do not move pipeline state backwards.
* Keep only five meaningful analytical features.
* Do not perform the transaction ownership refactor now.
* Do not introduce concurrency.
* Do not introduce cloud infrastructure.
* Do not introduce Kubernetes.
* Do not use Airflow unless scheduling requirements later justify it.
* Keep Docker focused on packaging and runtime infrastructure, not pipeline business logic.
* Keep the project focused on learning transferable Data Engineering concepts.

---

# Remaining Roadmap

## Sprint 18 — Dynamic Ticker + User-Facing Analytics

Remove hard-coded AAPL.

Expected behavior:

```text
user enters ticker
→ new ticker = full load
→ existing ticker = incremental load
→ run pipeline
→ display existing analytics
```

Reuse the five analytical SQL features already implemented.

Do not add unnecessary analytics.

---

## Sprint 19 — Multi-Asset Sequential Execution

Allow multiple tickers in one execution.

Process sequentially only.

No concurrency.

---

## Sprint 20 — Scheduling

Add simple scheduled execution.

Use the simplest appropriate solution.

Airflow remains optional and should only be introduced if scheduling requirements genuinely justify it.

---

## Sprint 21 — Portfolio Demonstration

Prepare:

* architecture diagram
* schema diagram
* example full load
* example incremental load
* analytical outputs
* pipeline execution demonstration

---

## Sprint 22 — Documentation & Final Polish

Complete:

* README
* setup instructions
* Docker instructions
* clean-environment verification
* repository cleanup
* final documentation

---

# Next Session

Begin:

**Sprint 18 — Dynamic Ticker + User-Facing Analytics**

Primary goal:

Remove the hard-coded AAPL flow and allow the user to select a ticker.

Expected high-level behavior:

```text
user enters ticker
        ↓
determine whether ticker already exists
        ↓
new ticker
→ full load

existing ticker
→ incremental load
        ↓
run existing pipeline
        ↓
show existing analytical outputs
```

Before implementation:

1. inspect the current code again
2. identify every place where `AAPL` / `symbol` is currently hard-coded or assumed
3. decide the smallest clean boundary for user input
4. preserve the existing extraction, state, validation, loading, retry and Docker behavior
5. avoid unnecessary CLI/framework complexity

Do not begin yet:

* multi-asset execution
* concurrency
* scheduling
* cloud deployment
* Kubernetes
* Airflow
