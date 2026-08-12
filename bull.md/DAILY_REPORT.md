# DAILY_REPORT.md

## Project

Project 3 — Financial Market Data Warehouse

## Last Updated

2026-08-13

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

Next:

**Sprint 17 — Containerize the Pipeline**

---

# Major Project Milestones

## Core Pipeline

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

## Incremental Loading

Implemented watermark-based incremental extraction using:

`pipeline_state.last_successful_date`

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

## Warehouse

Implemented:

* `dim_exchange`
* `dim_asset`
* `dim_date`
* `fact_daily_market_price`

Warehouse loading is idempotent and supports provider corrections without creating duplicate facts.

---

## Analytical SQL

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

Completed a focused Testing Gap Analysis before adding tests.

Existing coverage was already strong around:

* API retry behavior
* incremental extraction planning
* staging upserts
* warehouse loading
* provider corrections
* analytical SQL

The main missing area was top-level orchestration in `main.py`.

The sprint deliberately added only **five high-value tests**.

## Tests Added

### 1. Successful Pipeline Orchestration

Verifies:

```text
successful processing
→ warehouse load
→ latest confirmed stored date
→ state advancement
→ run marked successful
```

The state is advanced using the latest date actually confirmed in PostgreSQL rather than blindly using the extraction request end date.

### 2. Failure Does Not Advance State

Simulates a staging failure.

Verifies:

```text
failure
→ exception propagates
→ run marked failed
→ state not advanced
→ success not recorded
→ warehouse load not executed
```

### 3. No-Data Path

Simulates `TwelveDataNoDataError`.

Verifies:

```text
no provider observations
→ successful zero-row run
→ no state advancement
→ no staging / warehouse work
→ not treated as pipeline failure
```

### 4. No-Work Path

Uses:

```text
should_extract = False
```

Verifies:

```text
no API call
→ successful zero-row run
→ no state advancement
```

### 5. Pipeline State Cannot Move Backwards

Integration test against PostgreSQL.

Verifies that an existing watermark cannot be replaced with an older successful date.

Historical data may still be re-read and corrected through `overlap_days`; this protection applies only to the pipeline progress watermark.

All five new tests were run successfully during the sprint.

---

# Testing Concepts Practiced

Learned and used:

* unit vs integration vs orchestration testing
* test doubles
* `Mock`
* `monkeypatch`
* `return_value`
* `side_effect`
* `pytest.raises`
* `ANY`
* positive assertions
* negative assertions

Key testing principle:

```text
Do not maximize test count or coverage for its own sake.

Protect important correctness,
business and reliability contracts.
```

Sprint 16 is complete.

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
* Keep the project focused on learning transferable Data Engineering concepts.

---

# Remaining Roadmap

## Sprint 17 — Containerize the Pipeline

Add:

* Dockerfile for the Python application
* application container
* PostgreSQL container
* Docker Compose integration
* environment injection
* container networking
* reproducible local startup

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

## Sprint 19 — Multi-Asset Sequential Execution

Allow multiple tickers in one execution.

Process sequentially only.

No concurrency.

## Sprint 20 — Scheduling

Add simple scheduled execution.

Use the simplest appropriate solution.

Airflow remains optional.

## Sprint 21 — Portfolio Demonstration

Prepare:

* architecture diagram
* schema diagram
* example full load
* example incremental load
* analytical outputs
* pipeline execution demonstration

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

**Sprint 17 — Containerize the Pipeline**

Before implementation, learn the Docker concepts needed for this architecture:

```text
image
container
Dockerfile
build
build context
environment variables
ports
volumes
container networking
Docker Compose
services
service dependencies
```

Then map them onto:

```text
Python pipeline container
        ↕
PostgreSQL container
```

Start with concepts and architecture before writing the Dockerfile.

Do not begin yet:

* Dynamic Ticker
* Multi-Asset execution
* Scheduling
* Cloud deployment
* Kubernetes
* Concurrency
* Airflow
