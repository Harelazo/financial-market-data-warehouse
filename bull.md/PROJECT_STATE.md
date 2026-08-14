# PROJECT_STATE.md

## Project

Project 3 — Financial Market Data Warehouse

## Current Status

**Sprint 18 — Dynamic Ticker + User-Facing Analytics: Completed**

Next:

**Sprint 19 — Multi-Asset Sequential Execution**

Last updated:

**2026-08-14**

---

# Current System Overview

The project is an end-to-end Financial Market Data Warehouse built around daily market data from Twelve Data.

Current high-level flow:

```text
User CLI input
→ ticker normalization
→ pipeline state lookup
→ extraction planning
→ Twelve Data API
→ raw response storage
→ raw replay
→ transformation
→ validation
→ PostgreSQL staging
→ warehouse dimensions
→ warehouse fact table
→ pipeline state update
→ analytical SQL
→ user-facing analytics output
```

The full pipeline can run both:

```text
directly from the local Python environment
```

and:

```text
through Docker Compose
```

Current Docker runtime architecture:

```text
Docker Compose
│
├── pipeline
│   └── Python application
│
└── database
    └── PostgreSQL
```

The system now supports a user-selected ticker rather than a hard-coded AAPL stream.

Sprint 18 still intentionally processes only one ticker per execution.

---

# Current Main Stream

The pipeline is parameter-driven.

Current stream shape:

```text
source_name = twelve_data
symbol = selected by the user
interval = 1day
```

Example symbols:

```text
AAPL
MSFT
GOOGL
```

The symbol is no longer hard-coded in pipeline orchestration.

Example local execution:

```bash
python -m src.main AAPL --start-date 2021-01-04
```

The pipeline currently handles:

```text
one ticker
per execution
```

Multi-ticker execution is deferred to Sprint 19.

---

# CLI Boundary

Sprint 18 added a CLI boundary using Python `argparse`.

Current user inputs include:

```text
symbol
--start-date
```

The CLI is responsible for:

```text
receive symbol
→ normalize symbol
→ invoke pipeline
→ retrieve asset metadata
→ invoke unified analytics
→ print results
```

The pipeline business logic itself remains separate from CLI parsing.

Current high-level structure:

```text
main()
    ↓
parse CLI arguments
    ↓
normalize symbol
    ↓
run_pipeline(symbol)
    ↓
get_asset_exchange(...)
    ↓
get_market_analytics(...)
    ↓
print_market_analytics(...)
```

---

# Symbol Normalization

Ticker input is normalized before pipeline processing.

Current behavior:

```text
strip surrounding whitespace
→ convert to uppercase
```

Example:

```text
"  aapl  "
→ "AAPL"
```

Empty symbols are rejected.

The normalized symbol is then reused throughout the pipeline.

This prevents different logical identities such as:

```text
aapl
AAPL
" AAPL "
```

from being treated as separate requested streams.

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

The orchestration remains centered around `src/main.py`.

Sprint 18 did not redesign this pipeline.

The main functional change was converting symbol selection from:

```text
hard-coded
```

to:

```text
parameter-driven
```

---

# Pipeline Orchestration Boundary

The core pipeline is now exposed through:

```python
run_pipeline(symbol)
```

This function receives the requested ticker rather than deciding internally that the ticker is AAPL.

This provides a reusable orchestration boundary for future work.

Current concept:

```text
CLI
    ↓
run_pipeline("AAPL")
```

Future Sprint 19 can reuse the same boundary:

```text
for each requested symbol
    ↓
run_pipeline(symbol)
```

without duplicating the pipeline.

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

Raw filenames include identifying stream information such as:

```text
symbol
interval
timestamp
```

The raw layer supports:

* replay
* debugging
* traceability
* inspection of original provider payloads
* recovery analysis

Raw storage works for dynamic symbols because the symbol is passed into raw-response storage.

---

# Docker Raw Persistence

Raw storage is persisted outside the disposable Python container using a bind mount.

Current mapping:

```text
host:
./data/raw

container:
/app/data/raw
```

Result:

```text
pipeline container writes raw response
→ file appears on host
→ container exits
→ raw file remains
```

Raw responses therefore survive container recreation.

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

Transformation already supported dynamic symbols before Sprint 18.

The symbol is obtained from provider metadata and stored on each market-price record.

Transformation remains independent from Docker and CLI infrastructure.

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

Validation logic was not changed by Sprint 18.

---

# PostgreSQL

PostgreSQL is managed through Docker Compose.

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

Python database configuration comes from environment variables:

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

Docker Compose execution uses:

```text
POSTGRES_HOST=database
POSTGRES_PORT=5432
```

This allows the pipeline container to reach PostgreSQL over the Compose network.

No Docker-specific conditional branch exists in pipeline business logic.

---

# Staging Layer

Market-price staging supports idempotent inserts and updates.

The logical staging identity includes:

```text
source_name
symbol
interval
price_date
```

This already supports multiple ticker symbols in the database.

Existing observations may be overwritten when newer provider data for the same logical observation arrives.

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

The incremental planner itself did not need to be redesigned for dynamic tickers.

---

# Full vs Incremental Per Ticker

Pipeline state is checked independently for the requested ticker.

Current behavior:

```text
requested ticker
        ↓
get_pipeline_state(
    source_name,
    symbol,
    interval
)
```

If no state exists:

```text
pipeline_state = None
→ last_successful_date = None
→ full load
```

If state exists:

```text
pipeline_state exists
→ read last_successful_date
→ incremental load
```

Example:

```text
MSFT has no state
→ full load

AAPL has state
→ incremental load
```

The existing state architecture therefore already supported the main Sprint 18 requirement.

---

# Pipeline State

Pipeline state tracks successful extraction progress.

State is scoped by:

```text
source_name
symbol
interval
```

This means each ticker maintains its own watermark.

Example:

```text
twelve_data / AAPL / 1day
twelve_data / MSFT / 1day
twelve_data / GOOGL / 1day
```

Each stream can therefore progress independently.

---

# Pipeline Watermark Rule

Important rule:

**The pipeline watermark must never move backwards.**

Important distinction:

```text
Historical database rows
→ may be updated due to provider corrections

Pipeline watermark
→ may only stay the same or advance
```

A failed run must not advance state.

A no-data or no-work run must not incorrectly move the watermark.

This behavior is protected by tests.

---

# Historical Data Recovery

During Sprint 18, AAPL was found to contain incomplete historical data while its pipeline watermark was already recent.

Observed situation:

```text
AAPL warehouse history
→ incomplete

AAPL pipeline state
→ recent watermark

next AAPL run
→ correctly treated as incremental
```

Because the state already existed, the pipeline had no reason to automatically request a new full historical load.

The recovery procedure was deliberately minimal.

Only the AAPL pipeline-state row was removed.

The historical market-price rows were not deleted.

Recovery flow:

```text
remove AAPL state
→ run AAPL again
→ no state found
→ full load requested from 2021-01-01
→ existing rows handled through upsert
→ missing historical rows inserted
→ provider corrections may update existing rows
→ new current watermark saved
```

This worked successfully.

Important conclusion:

```text
full reload does not require deleting the entire database
```

The existing idempotent write architecture supports safe historical backfills.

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

Runs also record the requested asset symbols.

Sprint 18 now propagates the dynamic normalized ticker into pipeline-run tracking.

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

The warehouse already supports different asset symbols.

No warehouse schema refactor was required for Sprint 18.

---

# Current Warehouse Scope

The project currently uses daily market data only.

Current interval:

```text
1day
```

The warehouse analytics currently assume the daily-data model.

Supporting multiple intervals for the same symbol is outside the current sprint scope.

Do not redesign the warehouse for multiple intervals unless a future requirement actually needs it.

---

# Asset Exchange Lookup

Sprint 18 added a database read helper for retrieving the exchange associated with a stored asset.

High-level relationship:

```text
dim_asset
    ↓ exchange_key
dim_exchange
    ↓
exchange_name
```

The helper is used by the user-facing analytics flow.

Reason:

Analytics currently identify an asset using:

```text
source_name
symbol
exchange
```

The CLI knows:

```text
source_name
symbol
```

but should not depend on `records[0]` from the current extraction to obtain exchange metadata.

Therefore the exchange is retrieved from the warehouse.

This allows analytics to work independently of whether the current run extracted new records.

---

# Analytical SQL

Sprint 13 is complete.

Exactly five meaningful analytical features are currently implemented.

---

## 1. Return Since Date

```text
get_return_since_date(...)
```

Inputs include:

```text
source_name
symbol
exchange
start_date
```

Returns:

```text
start_date
start_price
end_date
end_price
return_pct
```

The requested start date must fall inside the available stored history.

The SQL uses the first available trading observation on or after the requested date.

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

```text
latest_date
current_price
ma_20
above_ma_20
ma_50
above_ma_50
ma_100
above_ma_100
ma_150
above_ma_150
ma_200
above_ma_200
```

Insufficient history returns `None` where appropriate.

---

## 3. Daily Price Change

```text
get_daily_price_change(...)
```

Returns:

```text
latest_date
latest_price
previous_date
previous_close
daily_change
daily_change_pct
```

Requires at least enough observations to compare the latest close against the previous close.

---

## 4. Distance From All-Time High

```text
get_distance_from_all_time_high(...)
```

Current actual implementation returns:

```text
latest_price
all_time_high
distance_from_ath
distance_from_ath_pct
```

The calculation is based on historical closing prices currently stored for the asset.

The current implementation does not return ATH date or days since ATH.

---

## 5. Rolling Volatility

```text
get_rolling_volatility_info(...)
```

Current implementation uses a 20-trading-row rolling return window.

Returns:

```text
latest_date
current_price
volatility_20
```

Returns `None` for volatility when insufficient history is available.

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

Future analytical work should only be added when it serves a real project requirement.

---

# Unified Analytics Layer

Sprint 18 added a higher-level analytics aggregation layer.

Current dataclass:

```text
MarketAnalytics
```

Current orchestration function:

```text
get_market_analytics(...)
```

It combines the existing analytical functions:

```text
get_return_since_date
get_moving_average_info
get_daily_price_change
get_distance_from_all_time_high
get_rolling_volatility_info
```

High-level flow:

```text
get_market_analytics(...)
        ↓
call five existing analytics functions
        ↓
combine results
        ↓
MarketAnalytics
```

This allows the application entry point to depend on one analytics interface rather than coordinating five separate analytical functions.

The existing SQL functions were not rewritten.

---

# MarketAnalytics

Current unified result contains:

```text
return_since_date
moving_average_info
daily_change_info
all_time_high_info
volatility_info
```

The current field type hints use a broad object type.

This is acceptable for the current sprint.

A future refinement could introduce typed analytical result objects if that becomes valuable.

Do not refactor this solely for typing aesthetics.

---

# User-Facing Analytics

Sprint 18 added readable analytical output after a successful pipeline run.

Current output includes:

* ticker
* latest price
* daily absolute change
* daily percentage change
* previous close
* return since requested date
* start price
* current/end price
* moving averages
* above/below moving-average status
* all-time-high information
* distance from all-time high
* 20-day rolling volatility

The CLI is the presentation layer.

The analytics module remains responsible for data retrieval/calculation rather than console formatting.

---

# Analytics Start Date

Return-since-date analytics require a user-selected date.

Current CLI parameter:

```text
--start-date
```

Expected format:

```text
YYYY-MM-DD
```

Example:

```bash
python -m src.main AAPL --start-date 2021-01-04
```

`argparse` converts the input into a Python `date`.

The analytics layer validates whether the requested date is inside the available warehouse history.

---

# Insufficient Analytics History

Some analytics require minimum historical depth.

Examples:

```text
20-day moving average
→ 20 rows

200-day moving average
→ 200 rows

20-day rolling volatility
→ sufficient return history
```

The analytical SQL returns `None` when appropriate.

The user-facing formatter handles these values safely.

Current presentation behavior:

```text
None
→ N/A
```

This prevents formatting errors for newly listed or recently loaded assets.

---

# Invalid Ticker Handling

Sprint 18 added user-facing handling for invalid or unsupported tickers.

Important observation:

Twelve Data may return:

```text
TwelveDataHTTPError
```

for an invalid symbol rather than:

```text
TwelveDataNoDataError
```

The pipeline now handles this expected API failure separately from unexpected application failures.

Current behavior:

```text
invalid symbol
→ API rejects request
→ pipeline run marked failed
→ concise error is logged
→ user receives readable invalid/unsupported ticker message
→ no unnecessary traceback shown to CLI user
```

Unexpected failures still retain diagnostic traceback logging.

---

# API Exceptions

Current exception structure includes:

```text
TwelveDataNoDataError
TwelveDataAPIError
TwelveDataConnectionError
TwelveDataHTTPError
```

No-data behavior remains distinct from system failure.

Invalid/unsupported ticker behavior is also handled explicitly at the user-facing boundary.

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
invalid ticker HTTP failure
```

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
* no-data outcomes
* invalid ticker API failures

Unexpected failures use:

```text
logger.exception(...)
```

so traceback context is preserved.

Expected user-input-related HTTP errors use concise error logging so the CLI does not display unnecessary traceback noise.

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

The project has tests across major areas including:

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
* dynamic ticker behavior

---

# Sprint 16 Testing Gaps

Sprint 16 deliberately added only high-value missing tests.

Important behavior protected includes:

```text
successful run
→ state advances correctly

failed run
→ state does not advance

no-data run
→ successful zero-row completion
→ state does not advance

no-work run
→ extraction skipped
→ state does not incorrectly advance

older watermark
→ cannot replace newer watermark
```

The project intentionally avoids adding tests merely for test-count growth.

---

# Sprint 18 Tests

Sprint 18 added focused coverage for the new ticker and analytics behavior.

---

## Ticker Normalization Test

Verifies:

```text
"  aapl  "
→ "AAPL"
```

and confirms the normalized symbol is propagated into important orchestration calls such as:

```text
get_pipeline_state(...)
start_pipeline_run(...)
```

---

## New Ticker Full-Load Test

Simulates:

```text
get_pipeline_state(...)
→ None
```

and verifies that:

```text
last_successful_date=None
```

is passed into:

```text
build_extraction_plan(...)
```

The resulting run type is verified as:

```text
full
```

---

## Existing Ticker Incremental Test

Simulates an existing pipeline state with a stored watermark.

Example:

```text
last_successful_date = 2026-08-13
```

Verifies that `run_pipeline(...)` correctly passes that watermark into:

```text
build_extraction_plan(...)
```

This test protects the connection between:

```text
pipeline state
→ orchestration
→ extraction planner
```

The planner itself remains responsible for calculating the 3-day overlap.

The resulting run type is verified as:

```text
incremental
```

---

## Unified Analytics Test

Verifies that:

```text
get_market_analytics(...)
```

calls all five existing analytical functions.

Mocked results are combined into:

```text
MarketAnalytics
```

The test also verifies the expected argument propagation:

```text
source_name
symbol
exchange
start_date
```

---

# Docker Status

Sprint 17 remains complete.

Sprint 18 functionality has also been manually verified through Docker.

---

# Dockerfile

The Python application uses a Dockerfile based on:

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

Current Docker command:

```text
CMD ["python", "-m", "src.main"]
```

The Dockerfile packages the existing application without changing pipeline logic.

---

# Docker Build Context

The repository root is used as the Docker build context.

A `.dockerignore` excludes files that should not be sent into the Docker image build.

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

`compose.yaml` manages:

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

Compose provides an internal network.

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

The Compose configuration also publishes PostgreSQL to the host for host-side tools.

Container-to-container pipeline traffic uses the internal Docker network.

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
→ Python pipeline executes
→ pipeline completes
→ process exits
```

A successful pipeline container normally exits with:

```text
exit code 0
```

It is not expected to remain alive indefinitely.

PostgreSQL remains a long-running service.

---

# Docker Persistence

Two persistence mechanisms are used.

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

Raw files remain after the pipeline container exits.

---

# Docker Lifecycle Verification

The stack was tested with:

```bash
docker compose down
docker compose up --build
```

After recreation:

* PostgreSQL data remained available
* raw files remained available
* database health check passed
* pipeline reconnected successfully
* pipeline execution succeeded

---

# Environment Configuration

A real local `.env` provides runtime configuration.

The real `.env` remains excluded from Git.

A public template exists:

```text
.env.example
```

It documents required variables:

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
→ create .env from .env.example
→ provide credentials
→ build/run Docker environment
```

Secrets are not committed to Git.

---

# Local Execution

Current local execution pattern:

```bash
python -m src.main AAPL --start-date 2021-01-04
```

Local Python runs from the host environment / virtual environment.

In local execution:

```text
Python
→ runs directly on macOS
→ uses local virtual environment
→ connects to PostgreSQL using host configuration
```

---

# Docker Execution

Because the Dockerfile currently defines:

```text
CMD ["python", "-m", "src.main"]
```

rather than an `ENTRYPOINT`, passing only ticker arguments after the Compose service name replaces the Docker command.

Therefore this does not work:

```bash
docker compose run --rm pipeline AAPL --start-date 2021-01-04
```

because Docker attempts to execute:

```text
AAPL
```

as the container command.

Current correct execution:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2021-01-04
```

This was verified successfully.

---

# Docker CMD Decision

Do not change the Dockerfile to `ENTRYPOINT` only to make the command shorter.

Current behavior is correct.

Changing:

```text
CMD
```

to:

```text
ENTRYPOINT
```

would currently provide mostly CLI convenience rather than meaningful architectural value.

Leave Docker behavior unchanged unless a later requirement justifies modifying it.

---

# Local vs Docker Execution

Both execution methods run the same application logic.

Difference:

## Local

```text
host Python
→ host virtual environment
→ application
```

## Docker

```text
Docker image
→ isolated Python environment
→ application
```

Docker validates that the application does not depend only on the developer's local Python environment.

This provides runtime reproducibility.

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
* keep the pipeline parameter-driven

## Symbols

* normalize user-selected tickers
* process one ticker per execution in Sprint 18
* keep independent state per ticker
* do not duplicate pipeline logic per ticker

## Incremental Loading

* use `overlap_days = 3`
* allow historical observations to be overwritten by newer provider corrections
* do not confuse database correction updates with watermark regression
* new ticker → full load
* existing ticker → incremental load

## Analytics

* keep the current five meaningful analytics
* reuse existing analytics for user-facing output
* do not add analytics only for quantity
* keep presentation outside analytical SQL functions

## Reliability

* retry transient failures
* do not retry clearly permanent failures
* keep structured observability
* preserve safe reruns
* expected user-input errors should not produce unnecessary CLI tracebacks

## Architecture

* no transaction ownership refactor currently
* no concurrency currently
* no cloud infrastructure currently
* no Kubernetes
* no web application
* Airflow only if scheduling complexity later justifies it

## Docker

* Docker handles runtime/package concerns
* Docker must not alter pipeline business logic
* runtime configuration stays outside application code
* secrets stay outside Git and images
* persistent data stays outside disposable container filesystems
* do not change CMD/ENTRYPOINT without a meaningful reason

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
* Sprint 18 — Dynamic Ticker + User-Facing Analytics

---

# Sprint 17 Status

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

# Sprint 18 Status

## Sprint 18 — Completed

Delivered:

* removal of hard-coded AAPL orchestration
* `run_pipeline(symbol)` boundary
* CLI ticker input through `argparse`
* ticker normalization
* ticker-specific pipeline-state lookup
* new ticker → full load
* existing ticker → incremental load
* existing 3-day overlap preserved
* exchange lookup from warehouse
* `MarketAnalytics`
* `get_market_analytics(...)`
* reuse of all five existing analytics
* user-facing analytics output
* `N/A` handling for insufficient analytical history
* invalid/unsupported ticker handling
* focused Sprint 18 tests
* successful local execution
* successful Docker execution
* successful historical AAPL recovery using a state-only reset

No broad pipeline refactor was introduced.

---

# Sprint 18 Final Architecture

Current flow:

```text
user runs CLI
        ↓
symbol + start date
        ↓
normalize symbol
        ↓
run_pipeline(symbol)
        ↓
get pipeline state
        ↓
new ticker?
    yes → full
    no  → incremental
        ↓
existing ETL pipeline
        ↓
staging + warehouse
        ↓
state update
        ↓
get asset exchange
        ↓
get_market_analytics(...)
        ↓
five existing analytics
        ↓
MarketAnalytics
        ↓
formatted CLI output
```

This is the current production-style project flow.

---

# Next Sprint

## Sprint 19 — Multi-Asset Sequential Execution

Primary goal:

Allow multiple ticker symbols to be requested in one execution.

Important principle:

**Reuse the current single-ticker pipeline.**

Do not create separate pipeline logic for multi-asset execution.

Expected high-level flow:

```text
user provides multiple tickers
        ↓
normalize requested symbols
        ↓
for each symbol:
    run existing run_pipeline(symbol)
        ↓
    independent state lookup
        ↓
    new ticker → full
    existing ticker → incremental
        ↓
    analytics
```

Execution should remain sequential.

---

# Sprint 19 Important Questions

Before implementation, decide:

1. how multiple symbols should be passed through CLI
2. whether `--start-date` applies to all requested symbols
3. how duplicate requested tickers should be handled
4. what happens when one ticker is invalid
5. whether processing should continue after one ticker fails
6. how results should be separated in user-facing output
7. whether `run_pipeline(symbol)` can remain unchanged
8. how pipeline run history should represent multi-symbol user execution versus individual ticker pipeline runs

Do not answer these by guessing before inspecting the current code again.

---

# Sprint 19 Constraints

Do not:

* add concurrency
* use threading
* use multiprocessing
* parallelize Twelve Data requests
* introduce asynchronous execution
* redesign the pipeline
* duplicate pipeline logic
* introduce scheduling
* introduce Airflow
* introduce cloud infrastructure
* introduce Kubernetes
* introduce a web app
* add unnecessary analytics

Sprint 19 should be a thin sequential orchestration layer over the existing single-ticker implementation.

---

# Remaining Roadmap

After Sprint 19:

## Sprint 20 — Scheduling

Add scheduled execution.

Prefer the simplest appropriate scheduling mechanism.

Airflow should only be introduced if there is a real orchestration requirement that simpler scheduling cannot satisfy.

---

## Sprint 21 — Portfolio Demonstration

Prepare:

* architecture diagram
* database/schema diagram
* full-load example
* incremental-load example
* provider-correction example
* dynamic ticker demonstration
* multi-asset demonstration
* analytical output example
* Docker execution demonstration

---

## Sprint 22 — Documentation & Final Polish

Complete:

* README
* installation instructions
* local setup
* `.env.example` instructions
* local CLI examples
* Docker instructions
* dynamic ticker examples
* multi-ticker examples
* clean-machine/reproducibility verification
* repository cleanup
* final documentation

---

# Immediate Next Action

Start Sprint 19 only after providing the next conversation with the updated full ZIP.

First task:

**Map the current CLI and single-ticker orchestration before changing anything.**

Specifically inspect:

```text
main()
→ argparse configuration
→ symbol normalization
→ run_pipeline(symbol)
→ exchange lookup
→ analytics invocation
→ output formatting
```

Then determine the smallest clean change that allows:

```text
one CLI execution
→ multiple symbols
→ sequential reuse of current single-symbol flow
```

Do not modify `run_pipeline(symbol)` unless the actual code shows a concrete need.
