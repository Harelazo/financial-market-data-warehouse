# PROJECT_STATE.md

## Project Name

Financial Market Data Warehouse

## Last Updated

2026-08-13

---

# Project Purpose

Build a production-style Data Engineering pipeline that:

```text
retrieves financial-market data from Twelve Data
→ preserves raw responses
→ transforms and validates observations
→ loads data incrementally into PostgreSQL
→ handles corrections safely
→ tracks pipeline runs and state
→ loads an analytical warehouse
→ exposes financial analytics
```

The project is intended to teach transferable Data Engineering concepts and serve as a portfolio project.

---

# Current Status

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

Current next sprint:

**Sprint 17 — Containerize the Pipeline**

---

# Current High-Level Architecture

```text
Twelve Data API
        ↓
src/api_client.py
        ↓
validated raw response
        ↓
src/raw_storage.py
        ↓
immutable raw JSON + metadata
        ↓
src/transform.py
        ↓
list[MarketPriceRecord]
        ↓
src/validate.py
        ↓
validated records
        ↓
PostgreSQL staging
market_data.daily_prices
        ↓
incremental upsert
        ↓
warehouse dimensions
        ↓
warehouse fact
        ↓
pipeline_state update
        ↓
pipeline_run completion
        ↓
analytical SQL
```

Main orchestration entry point:

```bash
python -m src.main
```

---

# Current Configured Stream

The pipeline currently runs one hard-coded stream:

```text
source_name = twelve_data
symbol = AAPL
interval = 1day
```

Historical full-load start:

```text
2021-01-01
```

Current overlap:

```text
3 calendar days
```

The hard-coded ticker will be removed in Sprint 18.

---

# Current Pipeline Flow

## Bootstrap

```text
check database connection
→ initialize schema and tables
→ read pipeline state
→ build ExtractionPlan
→ create pipeline_run
```

## Full Load

When no pipeline state exists:

```text
last_successful_date = None
→ load_type = full
→ extract from configured historical start date
```

## Incremental Load

When pipeline state exists:

```text
last_successful_date
→ apply overlap window
→ calculate extraction range
→ request recent + new observations
```

## No Work

When:

```text
should_extract = False
```

the pipeline:

```text
does not call the API
→ marks run successful
→ records zero counters
→ does not advance pipeline_state
```

## No Data

When Twelve Data returns no observations for a valid range:

```text
TwelveDataNoDataError
→ successful zero-row run
→ no raw storage
→ no transformation
→ no database loading
→ no state advancement
```

## Data-Bearing Run

```text
request API data
→ count rows_extracted
→ save raw response + metadata
→ replay raw response
→ transform
→ validate
→ upsert staging
→ load warehouse
→ query latest confirmed stored date
→ save pipeline_state
→ mark pipeline_run success
```

## Failure

After a `run_id` exists:

```text
critical exception
→ logger.exception(...)
→ mark pipeline_run failed
→ preserve current counters
→ do not advance pipeline_state
→ re-raise exception
```

---

# API Client

File:

```text
src/api_client.py
```

Main function:

```python
request_time_series(
    symbol,
    interval,
    start_date,
    end_date,
)
```

Provider:

```text
Twelve Data
```

Endpoint:

```text
/time_series
```

Implemented reliability behavior:

* request timeout
* retries for `Timeout`
* retries for `ConnectionError`
* retries for HTTP `429`
* retries for HTTP `500`
* retries for HTTP `502`
* retries for HTTP `503`
* retries for HTTP `504`
* exponential backoff
* no retry for permanent errors such as HTTP `401`
* provider error details preserved where possible
* no-data mapped to `TwelveDataNoDataError`

Project-specific exceptions include:

```text
TwelveDataAPIError
TwelveDataConnectionError
TwelveDataHTTPError
TwelveDataNoDataError
```

---

# Raw Data Layer

File:

```text
src/raw_storage.py
```

Raw responses are preserved locally as immutable JSON with metadata sidecars.

Storage pattern:

```text
data/raw/YYYY/MM/DD/
```

Each successful API response preserves enough metadata for:

* auditability
* replayability
* debugging
* lineage
* reprocessing without another API request

Writes use temporary files before replacing the final path.

No-data responses do not create raw files.

---

# Transformation

File:

```text
src/transform.py
```

Primary typed record:

```python
MarketPriceRecord
```

Important fields include:

```text
source_name
symbol
interval
currency
exchange
price_date
open_price
high_price
low_price
close_price
volume
captured_at
raw_file_path
```

Key conversions:

```text
date string → date
price string → Decimal
volume string → int
captured_at → timezone-aware datetime
```

Each record preserves lineage to its raw source file.

---

# Validation

File:

```text
src/validate.py
```

Current checks include:

* negative prices
* negative volume
* invalid OHLC relationships
* future dates
* duplicate observations

Validation issues are represented by:

```python
MarketDataValidationIssue
```

Current `rows_rejected` counter represents validation issues, not necessarily unique rejected records.

---

# PostgreSQL

Main database module:

```text
src/database.py
```

Current development database:

```text
financial_market_db
```

Current test database:

```text
financial_market_test_db
```

PostgreSQL currently runs through Docker Compose.

The Python application itself still runs on the host machine.

Sprint 17 will containerize the application as well.

---

# Staging Layer

Table:

```text
market_data.daily_prices
```

Grain:

```text
one observation
per source_name
per symbol
per interval
per price_date
```

Business key:

```text
source_name
+ symbol
+ interval
+ price_date
```

Loading uses PostgreSQL:

```sql
INSERT ... ON CONFLICT ... DO UPDATE
```

Current behavior:

```text
new record
→ INSERT

existing record with changed business values
→ UPDATE

existing identical record
→ no-op
```

This makes repeated pipeline runs idempotent and allows provider corrections.

---

# Pipeline Run History

Table:

```text
market_data.pipeline_run
```

Grain:

```text
one row per top-level pipeline execution
```

Tracks:

```text
run_id
started_at
finished_at
status
run_type
requested_assets
rows_extracted
rows_inserted
rows_updated
rows_rejected
error_message
```

Statuses:

```text
running
success
failed
```

Current counters describe staging behavior.

Warehouse-specific counters are intentionally not tracked.

---

# Pipeline State

Table:

```text
market_data.pipeline_state
```

Grain:

```text
one row per
source_name + symbol + interval
```

Tracks:

```text
last_successful_date
last_successful_run_id
updated_at
```

Core invariant:

```text
pipeline_state must never claim progress
that PostgreSQL has not successfully stored
```

The checkpoint is based on the latest confirmed stored `price_date`.

The watermark is monotonic and cannot move backwards.

---

# Overlap Strategy

Current:

```text
overlap_days = 3
```

Example:

```text
watermark = 2026-08-11
overlap_days = 3

next extraction may begin at:
2026-08-08
```

Purpose:

* retrieve recent observations again
* detect provider corrections
* safely update historical records through upserts

Important distinction:

```text
overlap window
→ may move extraction start backwards

pipeline watermark
→ does not move backwards
```

Historical data can therefore be corrected without losing the meaning of pipeline progress.

---

# Warehouse

Current star-schema tables:

```text
market_data.dim_exchange
market_data.dim_asset
market_data.dim_date
market_data.fact_daily_market_price
```

## dim_exchange

One row per exchange.

## dim_asset

One row per:

```text
source_name + symbol + exchange
```

## dim_date

One row per calendar date.

Uses deterministic integer date keys based on:

```text
YYYYMMDD
```

## fact_daily_market_price

Grain:

```text
one asset
per trading date
```

Warehouse loading is:

* idempotent
* correction-aware
* protected by dimension/fact relationships

---

# Analytical SQL

Current analytical functions:

```python
get_return_since_date(...)
get_moving_average_info(...)
get_daily_price_change(...)
get_distance_from_all_time_high(...)
get_rolling_volatility_info(...)
```

Current analytics provide:

* historical return
* MA20 / MA50 / MA100 / MA150 / MA200
* latest daily price change
* distance from historical closing-price ATH
* rolling 20-return volatility

Sprint 13 was intentionally stopped after five meaningful analytical features.

Do not add analytics only to increase feature count.

---

# Logging and Observability

Structured Python logging is implemented.

Current observability includes:

* pipeline start/context logging
* retry warnings
* successful completion information
* no-data behavior
* failure logging with `logger.exception`
* exception type and message
* run identifiers and counters where relevant

Sensitive configuration must not be logged.

---

# Testing

Existing test coverage includes:

* API retries and error handling
* incremental extraction planning
* staging inserts
* staging idempotency
* provider corrections
* warehouse dimensions
* warehouse fact loading
* analytical SQL

Sprint 16 added five focused tests:

1. successful `main()` orchestration
2. failure does not advance state
3. no-data successful empty run
4. no-work skips extraction
5. pipeline state cannot move backwards

The testing strategy is intentionally:

```text
protect critical contracts
not maximize coverage percentage
```

---

# Current Transaction Decision

Pipeline steps currently use multiple PostgreSQL connections and transaction boundaries.

A larger transaction-ownership refactor was analyzed and deliberately deferred.

Reason:

Current recovery is already supported by:

* idempotent upserts
* overlap extraction
* safe reruns
* confirmed watermark updates

Do not introduce a large transaction redesign unless a future correctness requirement makes it necessary.

---

# Current Engineering Constraints

Do not introduce without a concrete requirement:

* concurrency
* cloud infrastructure
* Kubernetes
* distributed processing
* unnecessary frameworks
* additional analytics only for quantity
* Airflow by default
* large transaction refactors

Prefer the simplest architecture that correctly demonstrates the Data Engineering concept being learned.

---

# Known Current Limitations

* ticker is still hard-coded to AAPL
* only one asset is processed per execution
* application Python process is not yet containerized
* no automated scheduling yet
* pipeline and warehouse operations do not share one global transaction
* integration tests depend on the local PostgreSQL test database
* schema initialization is handled directly in application code rather than a migration framework

These are known and accepted at the current stage.

---

# Remaining Roadmap

## Sprint 17 — Containerize the Pipeline

Containerize Python + PostgreSQL with Docker Compose.

## Sprint 18 — Dynamic Ticker + User-Facing Analytics

User-provided ticker.

```text
new ticker → full load
existing ticker → incremental load
```

Then display the existing analytics.

## Sprint 19 — Multi-Asset Sequential Execution

Support multiple tickers in one execution.

Sequential execution only.

## Sprint 20 — Scheduling

Add simple scheduled execution.

Airflow only if justified.

## Sprint 21 — Portfolio Demonstration

Create:

* architecture diagram
* schema diagram
* full-load example
* incremental-load example
* analytical outputs

## Sprint 22 — Documentation & Final Polish

Complete:

* README
* setup instructions
* Docker instructions
* clean-environment verification
* repository cleanup
* final documentation

---

# Immediate Next Step

Begin:

**Sprint 17 — Containerize the Pipeline**

First learn and understand:

```text
Docker image
container
Dockerfile
build context
environment variables
ports
volumes
container networking
Docker Compose
services
service dependencies
```

Then containerize the existing application without changing its business logic.

Do not begin Sprint 18 functionality before Sprint 17 is complete.
