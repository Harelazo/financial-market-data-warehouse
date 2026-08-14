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
* Sprint 18 — Dynamic Ticker + User-Facing Analytics

Next:

**Sprint 19 — Multi-Asset Sequential Execution**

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
→ user-facing analytics
```

Current stream configuration:

```text
source_name = twelve_data
interval = 1day
symbol = selected dynamically by the user
```

The pipeline is no longer hard-coded to AAPL.

A single ticker is processed per execution.

---

# Dynamic Ticker Execution

Sprint 18 removed the hard-coded:

```text
symbol = AAPL
```

The pipeline orchestration is now exposed through:

```python
run_pipeline(symbol)
```

The CLI is responsible for receiving user input and passing it into the existing pipeline.

Ticker input is normalized before processing:

```text
strip whitespace
→ uppercase
```

Example:

```text
"  aapl  "
→ "AAPL"
```

Example local execution:

```bash
python -m src.main AAPL --start-date 2021-01-04
```

The pipeline business logic itself remains unchanged.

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

Behavior is now evaluated independently per ticker:

```text
new ticker
→ no pipeline state
→ full load

existing ticker
→ pipeline state exists
→ incremental load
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

Pipeline state remains scoped by:

```text
source_name
+ symbol
+ interval
```

This means separate tickers maintain independent incremental progress.

---

# Historical Data Recovery

During Sprint 18, AAPL was found to contain incomplete historical warehouse data while its pipeline state already contained a recent watermark.

Because the pipeline state existed, subsequent executions correctly behaved as incremental loads and therefore did not automatically backfill the missing older history.

The recovery procedure was:

```text
delete only the AAPL pipeline_state row
→ keep existing staging and warehouse data
→ execute AAPL again
→ no state exists
→ full load from 2021-01-01
→ existing upserts safely merge old and new data
→ new state is saved
```

The entire database was not deleted.

This confirmed an important recovery property:

```text
pipeline state may be reset deliberately
→ full extraction can be repeated
→ idempotent upserts prevent duplicate data
```

---

# Warehouse

Implemented:

* `dim_exchange`
* `dim_asset`
* `dim_date`
* `fact_daily_market_price`

Warehouse loading is idempotent and supports provider corrections without creating duplicate facts.

Assets are already modeled by symbol and exchange, so the existing warehouse design supports different tickers without requiring Sprint 18 schema changes.

Current Sprint 18 scope remains daily data only.

The warehouse is not being redesigned for multiple intervals at this stage.

---

# Asset Exchange Lookup

Sprint 18 added a read helper for retrieving the exchange associated with an asset already stored in the warehouse.

High-level lookup:

```text
dim_asset
→ exchange_key
→ dim_exchange
→ exchange_name
```

This allows the analytics layer to obtain the required exchange independently of the current API extraction.

This avoids relying on:

```text
records[0].exchange
```

because a successful execution may occasionally have no newly extracted records.

The analytics flow can therefore operate using warehouse metadata rather than temporary extraction state.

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

# Unified Analytics Layer

Sprint 18 added:

```python
@dataclass
class MarketAnalytics:
    ...
```

and:

```python
get_market_analytics(...)
```

The purpose is to expose one higher-level analytics function rather than forcing the application entry point to know about all five analytical SQL functions individually.

Flow:

```text
get_market_analytics(...)
        ↓
get_return_since_date(...)
get_moving_average_info(...)
get_daily_price_change(...)
get_distance_from_all_time_high(...)
get_rolling_volatility_info(...)
        ↓
MarketAnalytics
```

The existing analytical SQL functions were reused rather than rewritten.

No new analytics were introduced.

---

# User-Facing Analytics

The CLI now displays the existing analytical results after a successful pipeline execution.

Displayed information includes:

* latest daily price change
* latest price
* previous close
* return since the user-selected start date
* 20-day moving average
* 50-day moving average
* 100-day moving average
* 150-day moving average
* 200-day moving average
* above/below moving-average status
* all-time high
* distance from all-time high
* 20-day rolling volatility

The return analysis accepts a user-provided date:

```bash
--start-date YYYY-MM-DD
```

Example:

```bash
python -m src.main AAPL --start-date 2021-01-04
```

`get_return_since_date(...)` continues validating that the requested start date is inside the available warehouse history.

---

# Insufficient Historical Data Handling

Some analytics require a minimum amount of history.

Examples:

```text
20-day MA
→ requires at least 20 observations

200-day MA
→ requires at least 200 observations

20-day volatility
→ requires sufficient return history
```

When an analytical value is unavailable because the ticker does not yet have enough history, the user-facing output displays:

```text
N/A
```

rather than failing because of formatting a `None` value.

Boolean moving-average status is also formatted for user-facing output rather than exposing raw internal values unnecessarily.

---

# Invalid Ticker Handling

Invalid ticker handling was improved during Sprint 18.

Twelve Data returns an HTTP/API error for invalid or unsupported symbols rather than the existing `TwelveDataNoDataError` path.

A specific `TwelveDataHTTPError` path is now handled.

Important behavior:

```text
invalid ticker
→ API request fails
→ pipeline run is recorded as failed
→ user receives a readable invalid/unsupported ticker message
→ unnecessary traceback is not displayed to the CLI user
```

Expected unexpected failures still use the existing failure observability behavior.

The distinction remains:

```text
expected user-facing invalid ticker
→ concise error output

unexpected application failure
→ diagnostic logging / traceback
```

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
* user-facing handling for expected invalid ticker HTTP errors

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

Docker Compose networking connects:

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

The PostgreSQL service contains a health check using:

```text
pg_isready
```

The pipeline depends on:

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

PostgreSQL uses the named volume:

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

Because the pipeline runs inside a temporary container, raw files must not remain only inside the container filesystem.

A bind mount maps:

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

Sprint 17 successfully executed:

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

The system can run as:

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

# Sprint 18 — Dynamic Ticker + User-Facing Analytics

Goal:

Remove the hard-coded AAPL dependency and allow a single user-selected ticker to run through the existing pipeline and analytical layer.

## CLI Boundary

Added `argparse` as the user-input boundary.

The CLI receives:

```text
symbol
--start-date
```

The pipeline orchestration is separated from CLI parsing.

High-level structure:

```text
main()
→ parse CLI arguments
→ normalize ticker
→ run_pipeline(symbol)
→ retrieve asset exchange
→ get_market_analytics(...)
→ print user-facing analytics
```

The pipeline itself remains reusable independently of the CLI.

---

## Dynamic Symbol

`run_pipeline(...)` now receives:

```python
symbol: str
```

rather than setting:

```text
AAPL
```

internally.

Normalization:

```text
strip()
upper()
```

Empty ticker strings are rejected.

All existing symbol-aware layers are reused:

```text
pipeline state
API extraction
raw storage
transformation
staging
warehouse
state saving
analytics
```

No broad multi-symbol refactor was required.

---

## Full vs Incremental Per Ticker

The existing state architecture already supported this behavior.

For each requested stream:

```text
source_name + symbol + interval
```

the pipeline checks the existing state.

Behavior:

```text
state does not exist
→ last_successful_date = None
→ extraction planner creates full load

state exists
→ existing watermark is passed to planner
→ extraction planner creates incremental load
→ 3-day overlap remains active
```

No new full/incremental decision system was introduced.

---

## User-Facing Analytics Aggregation

Added `MarketAnalytics` and `get_market_analytics(...)`.

The main application now imports a single analytics orchestration function instead of directly coordinating all five SQL analytics.

This provides a cleaner boundary:

```text
main
→ asks for market analytics

analytics layer
→ coordinates existing analytical functions
```

---

## User-Facing Output

Added readable console output for the analytical results.

The presentation layer remains outside the analytical SQL functions.

This preserves separation of responsibilities:

```text
analytics.py
→ retrieves / calculates analytical data

main.py
→ formats and displays results
```

Values that are not available because of insufficient history are displayed safely.

---

## Sprint 18 Tests

Added focused tests for the new behavior.

### Ticker Normalization

Verified:

```text
"  aapl  "
→ "AAPL"
```

and confirmed the normalized symbol is propagated to pipeline-state lookup and run tracking.

### New Ticker

Verified:

```text
get_pipeline_state(...)
→ None
→ last_successful_date=None
→ full extraction plan
```

The pipeline run is created with:

```text
run_type = full
```

### Existing Ticker

Verified that an existing pipeline state's watermark is correctly passed from `run_pipeline(...)` into `build_extraction_plan(...)`.

Example:

```text
pipeline state watermark
= 2026-08-13
        ↓
run_pipeline
        ↓
build_extraction_plan(
    last_successful_date=2026-08-13
)
```

The planner remains responsible for calculating the actual overlap window.

The pipeline run is created as:

```text
run_type = incremental
```

### Unified Analytics

Verified that:

```python
get_market_analytics(...)
```

calls all five analytical functions and combines their outputs into one `MarketAnalytics` result.

---

## Sprint 18 Manual Verification

Verified local execution:

```bash
python -m src.main AAPL --start-date 2021-01-04
```

Verified:

* database connection
* incremental/full behavior
* raw extraction
* warehouse load
* state handling
* analytics lookup
* formatted analytical output

A different ticker was also used to verify the new-ticker full-load path.

---

## Sprint 18 Docker Verification

Because the Dockerfile currently defines:

```text
CMD ["python", "-m", "src.main"]
```

and not an `ENTRYPOINT`, passing arguments directly after the Compose service name replaces the entire command.

Therefore:

```bash
docker compose run --rm pipeline AAPL --start-date 2021-01-04
```

does not work with the current Dockerfile because Docker attempts to execute:

```text
AAPL
```

as a program.

The correct current command is:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2021-01-04
```

This was successfully verified.

No Dockerfile change was made.

Changing from `CMD` to `ENTRYPOINT` merely to shorten the command is not currently justified.

---

# Sprint 18 Result

Sprint 18 is complete.

The project has moved from:

```text
hard-coded AAPL pipeline
```

to:

```text
user-selected ticker
        ↓
normalized ticker
        ↓
ticker-specific pipeline state
        ↓
new ticker = full load
existing ticker = incremental load
        ↓
existing ETL / warehouse pipeline
        ↓
existing analytical SQL
        ↓
user-facing CLI output
```

Important properties:

* one ticker per execution
* no duplicated pipeline logic
* existing full/incremental behavior reused
* existing overlap behavior preserved
* existing state architecture reused
* existing warehouse architecture reused
* existing analytics reused
* invalid ticker handled cleanly
* local execution verified
* Docker execution verified
* focused tests added

No unnecessary architecture was introduced.

---

# Current Important Decisions

* Keep Twelve Data as the provider.
* Keep daily market data.
* Preserve raw API responses.
* Maintain idempotent staging and warehouse upserts.
* Use a 3-day overlap window for provider corrections.
* Do not move pipeline state backwards.
* Historical rows may be updated when the provider returns corrected values.
* Keep only five meaningful analytical features.
* Reuse those five analytics in the user-facing layer.
* Do not perform the transaction ownership refactor now.
* Use a simple CLI rather than a web application.
* Process only one ticker per pipeline execution in Sprint 18.
* Do not introduce concurrency.
* Do not introduce cloud infrastructure.
* Do not introduce Kubernetes.
* Do not use Airflow unless scheduling requirements later justify it.
* Keep Docker focused on packaging and runtime infrastructure, not pipeline business logic.
* Keep the project focused on learning transferable Data Engineering concepts.

---

# Remaining Roadmap

## Sprint 19 — Multi-Asset Sequential Execution

Allow multiple tickers in one execution.

Expected direction:

```text
user provides multiple tickers
        ↓
normalize requested symbols
        ↓
process each ticker using existing single-ticker pipeline
        ↓
each ticker keeps independent state
        ↓
display results
```

Processing should remain sequential.

Do not introduce concurrency.

The existing:

```python
run_pipeline(symbol)
```

boundary should be reused rather than rewriting the pipeline.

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
* dynamic ticker demonstration
* analytical outputs
* Docker execution demonstration
* multi-asset demonstration if Sprint 19 is completed as planned

---

## Sprint 22 — Documentation & Final Polish

Complete:

* README
* setup instructions
* local execution instructions
* Docker instructions
* CLI examples
* clean-environment verification
* repository cleanup
* final documentation

---

# Next Session

Begin:

**Sprint 19 — Multi-Asset Sequential Execution**

Primary goal:

Allow the user to provide multiple ticker symbols in a single execution while reusing the existing single-ticker pipeline.

Expected high-level behavior:

```text
user provides multiple tickers
        ↓
normalize each ticker
        ↓
for each ticker:
    run existing pipeline
        ↓
    ticker has no state
    → full load

    ticker has state
    → incremental load
        ↓
    show analytics
```

Before implementation:

1. inspect the current code again
2. confirm the final Sprint 18 implementation from the actual ZIP
3. inspect how `main()` currently parses one symbol
4. inspect how `run_pipeline(symbol)` can be reused unchanged
5. decide the smallest clean CLI change for multiple symbols
6. define failure behavior when one ticker fails
7. keep processing sequential
8. preserve independent pipeline state per ticker
9. avoid duplicating pipeline logic

Do not begin yet:

* concurrency
* parallel API requests
* multiprocessing
* scheduling
* cloud deployment
* Kubernetes
* Airflow
* web application
* frontend
