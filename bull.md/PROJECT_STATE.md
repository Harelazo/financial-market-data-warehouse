# PROJECT_STATE.md

## Project

Project 3 — Financial Market Data Warehouse

## Current Status

**Sprint 17 — Containerize the Pipeline: Completed**

Next:

**Sprint 18 — Dynamic Ticker + User-Facing Analytics**

Last updated:

**2026-08-14**

---

# Current System Overview

The project is an end-to-end Financial Market Data Warehouse built around daily market data from Twelve Data.

Current high-level flow:

```text
Twelve Data API
→ raw response storage
→ raw replay
→ transformation
→ validation
→ PostgreSQL staging
→ warehouse dimensions
→ warehouse fact table
→ pipeline state
→ analytical SQL
```

The full pipeline can now run through Docker Compose with both the Python application and PostgreSQL containerized.

Current runtime architecture:

```text
Docker Compose
│
├── pipeline
│   └── Python application
│
└── database
    └── PostgreSQL
```

---

# Current Main Stream

The current pipeline still runs one hard-coded market stream:

```text
source_name = twelve_data
symbol = AAPL
interval = 1day
```

Dynamic ticker support has not yet been implemented.

That is the main objective of Sprint 18.

---

# Core Pipeline Status

Implemented and working:

```text
check_database_connection
→ initialize_database
→ get_pipeline_state
→ build_extraction_plan
→ start_pipeline_run
→ request_time_series
→ store_raw_response
→ load_raw_response
→ build_raw_metadata_path
→ transform_time_series_response
→ validate_market_price_records
→ load_market_price_records
→ load warehouse dimensions
→ load warehouse fact table
→ get_latest_market_price_date
→ save_pipeline_state
→ mark pipeline run success / failure
```

The current orchestration remains centered in `src/main.py`.

Dockerization did not change this business flow.

---

# Data Provider

Current provider:

```text
Twelve Data
```

Current interval:

```text
1day
```

Current default historical start:

```text
2021-01-01
```

Current overlap:

```text
overlap_days = 3
```

Twelve Data remains the only provider in scope.

No provider abstraction work is currently planned.

---

# Raw Data Layer

Raw API responses are preserved before transformation.

Current raw path pattern:

```text
data/raw/YYYY/MM/DD/
```

Raw files are intentionally retained so the project supports:

* replay
* debugging
* traceability
* inspection of original provider payloads

After Sprint 17, raw storage is persisted outside the Python container using a bind mount:

```text
host:
./data/raw

container:
/app/data/raw
```

The raw layer therefore survives pipeline container recreation.

---

# Transformation

API observations are transformed into normalized `MarketPriceRecord` objects.

Current important fields include:

```text
source_name
symbol
interval
currency
exchange
price_date
open
high
low
close
volume
captured_at
raw_file_path
```

Transformation remains independent from Docker/runtime infrastructure.

---

# Validation

Validation is implemented before database loading.

Current important validation behavior includes:

* reject negative prices
* reject negative volume
* validate OHLC relationships
* reject future dates
* detect duplicate records

Invalid observations do not silently enter the database.

Validation logic was not modified during containerization.

---

# PostgreSQL

PostgreSQL is now fully managed through Docker Compose.

Current Compose service:

```text
database
```

Current image:

```text
postgres:18
```

The database uses environment variables for:

```text
POSTGRES_USER
POSTGRES_PASSWORD
POSTGRES_DB
```

PostgreSQL data is persisted with the named Docker volume:

```text
postgres_data
```

Container recreation does not delete database contents.

---

# Database Connectivity

Python database configuration continues to come from environment variables:

```text
POSTGRES_HOST
POSTGRES_PORT
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
```

Local host execution can use:

```text
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
```

Docker Compose execution overrides the runtime connection to:

```text
POSTGRES_HOST=database
POSTGRES_PORT=5432
```

This allows the pipeline container to reach PostgreSQL over the Compose network using the service name.

No Docker-specific branch was added to Python business logic.

---

# Staging Layer

Market-price staging supports idempotent inserts and updates.

Existing records may be overwritten when newer provider data for the same observation arrives.

This is intentional.

Provider corrections are supported through:

```text
overlap_days = 3
```

Historical observations may therefore be extracted again and updated.

---

# Incremental Loading

Incremental planning uses the stored pipeline watermark.

The pipeline distinguishes between:

```text
full load
incremental load
no work
```

Current planning model:

```text
ExtractionPlan
```

Important fields:

```text
load_type
start_date
end_date
should_extract
```

Negative overlap is rejected.

---

# Pipeline State

Pipeline state tracks successful extraction progress.

Important rule:

**The pipeline watermark must never move backwards.**

This rule is now explicitly protected by tests.

Important distinction:

```text
Historical database rows
→ may be updated due to provider corrections

Pipeline watermark
→ may only stay the same or advance
```

A failed run must not advance state.

A no-data or no-work run must not incorrectly move the watermark.

---

# Pipeline Run History

Pipeline executions are tracked in the database.

Runs can be marked:

```text
success
failure
```

Tracked execution metrics include:

```text
rows_extracted
rows_inserted
rows_updated
rows_rejected
```

Failures store the error message and do not advance pipeline state.

---

# Warehouse Model

Implemented warehouse objects:

```text
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

Dimension loading is idempotent.

Fact loading supports both:

```text
insert
update
```

Provider corrections can therefore update existing market-price facts without producing duplicate logical observations.

---

# Analytical SQL

Sprint 13 is complete.

Exactly five meaningful analytical features are currently implemented.

## 1. Return Since Date

```text
get_return_since_date(...)
```

Returns:

* starting close
* ending close
* percentage return

Invalid ranges are rejected.

---

## 2. Moving Average Information

```text
get_moving_average_info(...)
```

Supports moving averages:

```text
20
50
100
150
200
```

Returns:

* current price
* moving-average values
* above/below indicators

Insufficient history returns `None` where appropriate.

---

## 3. Daily Price Change

```text
get_daily_price_change(...)
```

Returns:

* latest close
* previous close
* absolute change
* percentage change

Requires sufficient observations.

---

## 4. Distance From All-Time High

```text
get_distance_from_all_time_high(...)
```

Returns:

* ATH close
* ATH date
* latest close
* distance amount
* distance percentage
* days since ATH

---

## 5. Rolling Volatility

```text
get_rolling_volatility_info(...)
```

Current implementation uses a 20-trading-row window.

Returns `None` when insufficient history is available.

---

# Analytical SQL Decisions

Do not add more analytics only to increase feature count.

The existing analytical layer already demonstrates:

* CTEs
* aggregate functions
* joins
* `CASE`
* `FILTER`
* `ROW_NUMBER`
* `LAG`
* window functions
* rolling windows
* standard deviation
* trading-row reasoning

Future analytical work should only be added when it serves the user-facing experience.

---

# Reliability

The API client includes retry behavior.

Retryable failures include:

```text
Timeout
ConnectionError
HTTP 429
HTTP 500
HTTP 502
HTTP 503
HTTP 504
```

Retries use exponential backoff.

Current retry configuration includes:

```text
max_attempts = 3
base_delay = 1
```

Permanent failures are not retried unnecessarily.

Examples:

```text
HTTP 401
invalid configuration
validation failure
missing required secret
```

---

# API Exceptions

Current exception structure includes:

```text
TwelveDataNoDataError
TwelveDataAPIError
TwelveDataConnectionError
TwelveDataHTTPError
```

No-data behavior is treated separately from system failure.

---

# Logging and Observability

Structured logging is implemented with Python `logging`.

Important events are logged, including:

* database health check
* database initialization
* extraction success
* retry warnings
* raw-response storage
* transformation
* validation
* staging load results
* successful pipeline completion
* failure details

Failures use:

```text
logger.exception(...)
```

so traceback context is preserved.

Logging behavior has focused pytest coverage using `caplog`.

---

# Transaction Decision

Transaction boundaries were reviewed during the reliability phase.

Current decision:

**Do not perform a transaction ownership refactor now.**

Reason:

The current system already has strong recovery behavior through:

* idempotent writes
* overlap extraction
* safe reruns
* pipeline state control
* execution history

A large transaction redesign would add architectural complexity without enough current benefit.

Revisit only if future requirements expose a real consistency problem.

---

# Testing Status

The project currently has tests across major areas including:

* API behavior
* retries
* transformation
* validation
* incremental planning
* database loading
* warehouse loading
* analytics
* pipeline state
* orchestration
* logging

Sprint 16 deliberately added only five missing high-value tests.

Implemented Sprint 16 tests:

1. successful `main()` orchestration
2. failure does not advance state
3. no-data successful empty run
4. no-work skips extraction
5. pipeline state cannot move backwards

All tests passed at Sprint 16 completion.

---

# Docker Status

Sprint 17 is complete.

## Dockerfile

The Python application now has a Dockerfile based on:

```text
python:3.14-slim
```

Current build flow:

```text
base Python image
→ /app working directory
→ copy requirements.txt
→ install dependencies
→ copy src/
→ run python -m src.main
```

The Dockerfile packages the existing application without changing pipeline logic.

---

# Docker Build Context

The repository root is used as the Docker build context.

A `.dockerignore` is present to exclude files that should not be sent into the Docker build.

Current important exclusions include:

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

The real `.env` is never baked into the application image.

---

# Docker Compose

`compose.yaml` now manages both major runtime services:

```text
pipeline
database
```

High-level structure:

```text
Docker Compose
│
├── pipeline
│   ├── built from local Dockerfile
│   ├── receives environment configuration
│   ├── connects to database:5432
│   └── runs the batch pipeline
│
└── database
    ├── postgres:18
    ├── named volume
    └── health check
```

---

# Docker Networking

Compose provides an internal network for the services.

The pipeline container reaches PostgreSQL using:

```text
database:5432
```

`database` is the Compose service name.

Inside the pipeline container:

```text
localhost
```

would refer to the pipeline container itself and is therefore not used for PostgreSQL connectivity.

---

# Docker Ports

PostgreSQL listens internally on:

```text
5432
```

The Compose configuration also publishes PostgreSQL to the host, allowing host-side tools to connect when necessary.

Container-to-container pipeline traffic does not depend on the host-side port mapping.

---

# Docker Health Check

The PostgreSQL service uses:

```text
pg_isready
```

for readiness checks.

The pipeline declares:

```text
depends_on:
  database:
    condition: service_healthy
```

Current startup sequence:

```text
start PostgreSQL container
→ wait for PostgreSQL readiness
→ database becomes healthy
→ start pipeline container
```

This prevents the pipeline from racing PostgreSQL initialization.

---

# Container Lifecycle

The pipeline is a batch process.

Expected lifecycle:

```text
container starts
→ python -m src.main
→ pipeline completes
→ process exits
```

A successful pipeline container therefore normally exits with:

```text
exit code 0
```

It is not expected to remain alive indefinitely.

PostgreSQL remains a long-running service.

---

# Docker Persistence

Two persistence mechanisms are currently used.

## PostgreSQL

Named volume:

```text
postgres_data
```

Purpose:

```text
keep PostgreSQL data independent of container lifecycle
```

---

## Raw Files

Bind mount:

```text
./data/raw:/app/data/raw
```

Purpose:

```text
keep raw API responses on the host filesystem
```

Raw files were verified to remain available after pipeline container completion.

---

# Docker Lifecycle Verification

The stack was tested with container recreation.

Verified flow:

```text
docker compose down
docker compose up --build
```

After recreation:

* PostgreSQL data remained available
* raw files remained available
* database health check passed
* pipeline reconnected successfully
* full pipeline execution succeeded

---

# Environment Configuration

A real local `.env` provides runtime configuration.

The real `.env` remains excluded from Git.

A public template now exists:

```text
.env.example
```

It documents the required variables:

```text
TWELVE_DATA_API_KEY
POSTGRES_HOST
POSTGRES_PORT
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
```

Another developer can:

```text
clone repository
→ copy/create .env from .env.example
→ provide credentials
→ run Docker Compose
```

Secrets are not committed to Git.

---

# Current Standard Docker Run

The current intended full-system startup command is:

```bash
docker compose up --build
```

This:

```text
builds the pipeline image
→ starts PostgreSQL
→ waits for database readiness
→ starts the pipeline
→ runs the existing ETL/warehouse flow
```

---

# Current Architectural Principles

Keep these decisions unless a later sprint gives a concrete reason to revisit them.

## Pipeline

* preserve raw provider responses
* keep transformation separate from validation
* use idempotent database writes
* keep pipeline reruns safe
* maintain explicit pipeline state
* do not move watermark backwards

## Incremental Loading

* use `overlap_days = 3`
* allow historical observations to be overwritten by newer provider corrections
* do not confuse database correction updates with watermark regression

## Analytics

* keep the current five meaningful analytics
* do not add analytics only for quantity

## Reliability

* retry transient failures
* do not retry clearly permanent failures
* keep structured observability
* preserve safe reruns

## Architecture

* no transaction ownership refactor currently
* no concurrency currently
* no cloud infrastructure currently
* no Kubernetes
* Airflow only if scheduling complexity later justifies it

## Docker

* Docker handles runtime/package concerns
* Docker must not alter pipeline business logic
* runtime configuration stays outside application code
* secrets stay outside Git and images
* persistent data stays outside disposable container filesystems

---

# Completed Sprints / Phases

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

---

# Current Sprint Status

## Sprint 17 — Completed

Delivered:

* Python Dockerfile
* Python application image
* `.dockerignore`
* application Compose service
* PostgreSQL Compose service
* environment-variable injection
* internal Docker networking
* database health check
* health-aware startup order
* PostgreSQL persistent named volume
* raw-data persistent bind mount
* `.env.example`
* successful full Docker Compose execution
* successful container lifecycle test

No functional pipeline refactor was introduced.

---

# Next Sprint

## Sprint 18 — Dynamic Ticker + User-Facing Analytics

Primary goal:

Remove the current hard-coded AAPL assumption and allow a user to choose a ticker.

Expected behavior:

```text
user provides ticker
        ↓
identify requested stream
        ↓
check existing pipeline state / stored data
        ↓
new ticker
→ full load

existing ticker
→ incremental load
        ↓
run existing pipeline
        ↓
display existing analytical results
```

---

# Sprint 18 Important Constraints

Do not:

* redesign the full pipeline
* duplicate pipeline logic for each ticker
* add concurrency
* start multi-ticker execution yet
* add unnecessary analytical features
* introduce a web framework unless genuinely necessary
* introduce scheduling yet

The goal is to make the existing architecture parameter-driven rather than AAPL-driven.

---

# Sprint 18 First Step

Before changing code:

1. inspect the current ZIP/code again
2. find every location where `AAPL` or the current symbol is hard-coded or implicitly assumed
3. identify which functions already accept `symbol`
4. identify which functions unnecessarily rely on global/hard-coded symbol state
5. choose the smallest clean point where user input enters the application
6. preserve the existing full/incremental decision flow
7. preserve all existing tests unless behavior intentionally changes

Implementation should be incremental and educational.

---

# Remaining Roadmap

After Sprint 18:

## Sprint 19 — Multi-Asset Sequential Execution

Allow multiple tickers in one execution.

Keep execution sequential.

Do not introduce concurrency.

---

## Sprint 20 — Scheduling

Add scheduled execution.

Prefer the simplest appropriate scheduling mechanism.

Use Airflow only if there is a real orchestration requirement that simpler scheduling cannot satisfy.

---

## Sprint 21 — Portfolio Demonstration

Prepare:

* architecture diagram
* database/schema diagram
* full-load example
* incremental-load example
* provider-correction example
* analytical outputs
* Docker execution demonstration

---

## Sprint 22 — Documentation & Final Polish

Complete:

* README
* installation instructions
* local setup
* `.env.example` instructions
* Docker instructions
* clean-machine/reproducibility verification
* repository cleanup
* final project documentation

---

# Immediate Next Action

Start Sprint 18.

First task:

**Map the current symbol flow through the actual code before changing anything.**

Specifically determine:

```text
where symbol originates today
→ where AAPL is hard-coded
→ how symbol reaches extraction
→ how symbol reaches state
→ how symbol reaches staging
→ how symbol reaches warehouse
→ how analytics select an asset
```

Only after that mapping should implementation begin.
