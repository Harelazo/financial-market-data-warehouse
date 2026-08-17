# Project Walkthrough — Financial Market Data Warehouse

## Purpose of This Document

This document is a compact reference for understanding and presenting the project later.
It is not a setup guide and it is not meant to replace the README.

Use it to quickly remember:

- what problem the project solves
- how data moves through the system
- why the main architecture decisions were made
- how full and incremental loading work
- how state, overlap, upserts, warehouse modeling, reliability, Docker, scheduling, and CI fit together

---

## 1. Project in One Paragraph

Financial Market Data Warehouse is an end-to-end Data Engineering project that retrieves daily market data from the Twelve Data API, preserves the original API responses, transforms and validates the observations, loads them into PostgreSQL, and then models them in a dimensional warehouse for analytical SQL.

The pipeline supports both initial historical loads and repeated incremental loads. Each ticker maintains independent pipeline state, recent dates are intentionally re-requested through a three-day overlap window so provider corrections can be detected, and idempotent upserts prevent duplicates while allowing existing historical values to be corrected. The project also includes run history, retries, structured logging, multi-ticker CLI execution, Docker-based execution, local scheduling capability, and GitHub Actions CI.

---

## 2. The Problem the Project Solves

Financial-market data is not a one-time dataset.

A data pipeline must handle several different problems:

1. Load several years of history when an asset is first introduced.
2. Avoid reloading the entire history on every later run.
3. Detect corrections made by the data provider to recent historical observations.
4. Avoid duplicate rows when dates are requested more than once.
5. Preserve the source response for audit and replay purposes.
6. Validate incoming observations before treating them as trusted data.
7. Track pipeline progress independently for each ticker.
8. Track successful and failed executions operationally.
9. Expose the stored data in a model that is convenient for analytics.
10. Make the pipeline repeatable, testable, portable, and automatable.

The architecture of this project is built around those requirements.

---

## 3. High-Level Data Flow

```text
User / CLI
    ↓
Ticker normalization and deduplication
    ↓
run_pipeline(symbol)
    ↓
Read ticker pipeline state
    ↓
Build extraction plan
    ↓
Twelve Data API
    ↓
Preserve raw JSON + ingestion metadata
    ↓
Transform into typed market-price records
    ↓
Validate records
    ↓
PostgreSQL staging: daily_prices
    ↓
Dimensional warehouse
    ├── dim_exchange
    ├── dim_asset
    ├── dim_date
    └── fact_daily_market_price
    ↓
Update pipeline watermark
    ↓
Mark pipeline run success / failure
    ↓
Analytical SQL
    ↓
CLI analytics output
```

Operational capabilities around this flow:

```text
Retries + exponential backoff
Structured logging
Pipeline run history
Docker Compose
macOS launchd scheduling capability
GitHub Actions CI
```

---

## 4. Main Orchestration Boundary

The main reusable pipeline boundary is:

```python
run_pipeline(symbol)
```

It intentionally handles exactly one ticker.

For one symbol it performs:

```text
database health check
→ database initialization
→ state lookup
→ extraction planning
→ pipeline-run creation
→ API extraction
→ raw preservation
→ transformation
→ validation
→ staging load
→ warehouse load
→ latest stored date lookup
→ state update
→ run completion
```

### Why keep `run_pipeline(symbol)` single-ticker?

It gives the system a clear unit of work.

Each ticker gets its own:

- state
- extraction plan
- raw response
- database work
- run-history record
- failure outcome

Multi-ticker orchestration therefore stays outside the single-ticker pipeline boundary.

---

## 5. Full Load vs Incremental Load

### New ticker

If there is no pipeline state for a ticker:

```text
last_successful_date = None
```

The extraction plan becomes:

```text
load_type = full
start_date = 2021-01-01
end_date = today
```

This builds the initial historical dataset.

### Existing ticker

If state already exists, the ticker switches to incremental execution.

With the current configuration:

```text
overlap_days = 3
```

The next request starts three calendar days before the current watermark.

Example:

```text
last_successful_date = 2026-08-14

next extraction starts at:
2026-08-11
```

The pipeline therefore does not need to download the complete history again.

---

## 6. Pipeline State and Watermark

Pipeline state is stored in:

```text
market_data.pipeline_state
```

Its grain is:

```text
source_name
+ symbol
+ interval
```

For the current project that means each ticker progresses independently.

The important value is:

```text
last_successful_date
```

This acts as the pipeline watermark: the latest date successfully represented in stored market data.

The state also stores:

```text
last_successful_run_id
updated_at
```

### Important invariant

Historical observations may be corrected, but the pipeline watermark must never move backwards.

The state update logic explicitly prevents a checkpoint from replacing a newer checkpoint with an older one.

---

## 7. Why the Three-Day Overlap Exists

Incremental loading does not simply request dates strictly after the watermark.

The project intentionally re-requests the most recent three days.

Why?

A data provider may correct data that was already published.

Example:

```text
Monday: provider publishes a volume value
Tuesday: pipeline stores it
Wednesday: provider corrects Monday's volume
```

Without overlap, Monday would never be requested again.

With overlap:

```text
recent observations are fetched again
→ existing rows are compared through the upsert
→ corrected values are updated
```

The overlap and the upsert strategy are therefore designed to work together.

---

## 8. Idempotency and Provider Corrections

Repeated execution must be safe.

The staging and warehouse loads use database conflict handling so that requesting the same market date again does not create duplicate business rows.

Conceptually:

```text
new observation
→ INSERT

same observation again
→ keep existing business row

provider changed historical values
→ UPDATE existing row
```

The warehouse fact table uses this business key:

```text
asset_key + date_key
```

and updates OHLC/volume values only when the incoming values are actually different.

This makes reruns useful rather than dangerous.

---

## 9. Raw Data Preservation

Before transformation, the original API response is written to the raw layer.

The project keeps:

```text
raw API response
+ ingestion metadata
```

Why preserve raw data?

- auditability
- debugging
- reproducibility
- ability to replay transformation logic
- separation between source ingestion and downstream processing

This means transformation does not have to depend only on the in-memory HTTP response.

---

## 10. Transformation and Validation

The raw provider response is transformed into normalized typed records before database loading.

Validation then checks business rules such as:

- non-negative price values
- non-negative volume
- valid OHLC relationships
- no future market date
- duplicate observations

If validation issues are found, the trusted loading path does not continue as if the data were valid.

This separates:

```text
provider response
```

from:

```text
trusted normalized market records
```

---

## 11. Staging vs Warehouse

The project intentionally keeps both a staging-style market-price table and a dimensional warehouse.

### Staging — `daily_prices`

Purpose:

```text
store normalized source-level market observations
```

It stays relatively close to the incoming market record and supports incremental upsert behavior.

### Warehouse

Purpose:

```text
organize the trusted data for analytical SQL
```

Tables:

```text
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

The warehouse separates descriptive entities from measurable market observations.

---

## 12. Dimensional Model

### `dim_exchange`

Represents the exchange.

### `dim_asset`

Represents a financial asset and links it to its exchange.

Important identity includes:

```text
source_name
symbol
exchange
```

### `dim_date`

Provides calendar attributes such as:

```text
date
year
quarter
month
day of week
weekend flag
```

The `date_key` uses the `YYYYMMDD` integer format.

### `fact_daily_market_price`

Contains the daily measurements:

```text
open
high
low
close
volume
captured_at
```

### Fact grain

```text
one asset
+
one trading date
```

That grain is enforced by the primary key:

```text
asset_key + date_key
```

---

## 13. Pipeline Run History

Operational execution history is stored separately from ticker state.

Each call to the single-ticker pipeline gets its own pipeline run.

For:

```text
AAPL MSFT NVDA
```

there are conceptually three separate run records:

```text
AAPL run
MSFT run
NVDA run
```

A run records information such as:

- run type
- requested asset
- status
- start and finish timestamps
- extracted / inserted / updated / rejected row counts
- failure information when relevant

### Why separate state from run history?

They answer different questions.

```text
pipeline_state
→ Where should this ticker continue from?

pipeline_run
→ What happened during a specific execution?
```

---

## 14. Multi-Ticker Execution

The CLI accepts one or more symbols.

Example:

```bash
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Ticker input is normalized through:

```text
strip whitespace
→ uppercase
→ remove duplicates
→ preserve original order
```

Example:

```text
aapl AAPL " msft " AAPL
```

becomes:

```text
AAPL
MSFT
```

### Why sequential execution?

Sequential execution is a deliberate scope decision.

For this portfolio-sized workload it provides:

- simpler behavior
- easier debugging
- deterministic processing order
- straightforward failure isolation
- less complexity around API usage and shared resources

The project does not need concurrency to demonstrate the intended Data Engineering concepts.

---

## 15. Failure Isolation and Exit Codes

A handled failure for one ticker does not automatically stop later tickers.

Example:

```text
AAPL
→ success

INVALIDTICKER
→ handled failure

MSFT
→ still executes
```

After all requested symbols finish:

```text
all tickers succeeded
→ process exit code 0

one or more handled ticker failures
→ process exit code 1
```

This gives the project both:

- ticker-level isolation
- process-level failure signaling for automation

---

## 16. Analytics Layer

The project intentionally contains a small set of useful analytics rather than adding features only for quantity.

The current five analytics are:

1. Return since a selected date
2. Moving averages: 20 / 50 / 100 / 150 / 200 days
3. Daily price change
4. Distance from all-time high
5. 20-day rolling volatility

They are unified through:

```python
MarketAnalytics
```

and:

```python
get_market_analytics(...)
```

The CLI prints the results in a user-facing format after the pipeline has processed each ticker.

### Important distinction: `--start-date`

`--start-date` controls the starting date used for the return-since analytics calculation.

It does **not** change the ETL full-load start date.

The ETL full-load history currently begins at:

```text
2021-01-01
```

---

## 17. Reliability Strategy

The external API client distinguishes failures that are worth retrying from failures that should fail immediately.

Retryable cases include:

```text
Timeout
ConnectionError
HTTP 429
HTTP 500
HTTP 502
HTTP 503
HTTP 504
```

The project uses:

```text
maximum attempts
+ exponential backoff
```

Permanent or invalid-request failures are not blindly retried.

### Why this matters

A production-style pipeline should distinguish:

```text
temporary infrastructure/provider problem
```

from:

```text
request or data problem that another retry will not fix
```

---

## 18. Logging and Observability

The pipeline uses structured Python logging around important lifecycle events.

Examples include:

```text
database connection status
extraction success
raw file location
transformation count
validation outcome
staging insert/update counts
pipeline success
pipeline failure
retry warnings
no-data outcome
```

Database run history complements application logs by keeping operational execution information in PostgreSQL.

---

## 19. Docker

The project can run through Docker Compose with separate services for:

```text
pipeline application
PostgreSQL database
```

The database currently uses:

```text
PostgreSQL 18
```

The application container reaches PostgreSQL through the Compose service name:

```text
database:5432
```

while the host port is configurable through `.env`.

A named Docker volume preserves PostgreSQL data between normal container restarts.

### Why Docker is useful here

Docker does not change the business logic.

It provides a repeatable runtime and makes it easier to run the same project on another machine without manually recreating the database environment.

---

## 20. Scheduling Capability

Scheduling is intentionally kept outside Python business logic.

Current macOS scheduling architecture:

```text
launchd
→ scripts/run_scheduled_pipeline.sh
→ existing Docker Compose execution
→ existing CLI
```

The wrapper also uses a lock directory:

```text
/tmp/financial_market_data_warehouse.lock
```

If another scheduled wrapper run is already active, the overlapping run is skipped.

Automatic daily scheduling is currently disabled intentionally, but the capability has already been tested end-to-end.

This avoids introducing a heavy orchestration platform for a single simple scheduled pipeline.

---

## 21. Continuous Integration

GitHub Actions automatically runs the test suite on:

```text
push
pull_request
```

The workflow uses:

```text
Ubuntu runner
Python 3.14
PostgreSQL 18 service
pytest
```

CI does **not** call the real Twelve Data API.

The API key in CI is only a dummy value required for configuration validation.

### Why avoid the live API in CI?

Automated tests should not depend on:

- provider availability
- network behavior
- API quotas
- a production secret
- unpredictable live market responses

The API behavior is tested through controlled test doubles instead.

---

## 22. Important Design Decisions

### Keep `run_pipeline(symbol)` single-ticker

Reason: clear orchestration boundary and independent ticker execution.

### Keep multi-ticker execution sequential

Reason: adequate for the workload and avoids unnecessary concurrency complexity.

### Keep `overlap_days = 3`

Reason: enables correction detection for recently published market observations.

### Allow historical rows to change

Reason: the provider may publish legitimate corrections.

### Never move the watermark backwards

Reason: correcting historical data should not accidentally regress pipeline progress.

### Keep staging and warehouse layers

Reason: separate normalized source-level ingestion from an analytical dimensional model.

### Keep scheduling outside Python business logic

Reason: the pipeline remains manually executable and the scheduler only triggers the existing interface.

### Do not add Airflow

Reason: a single local daily job does not justify the operational complexity.

### Do not redesign transaction ownership

Reason: the existing system already has strong safety through idempotent upserts, independent state, overlap, and safe reruns; a large architectural refactor would add complexity without enough project value.

### Do not add paid cloud infrastructure

Reason: the project has an explicit zero-cost requirement.

---

## 23. Historical Recovery Scenario

A useful edge case is a ticker that already has a recent watermark but is missing older history.

Incremental loading alone will not automatically reconstruct data before the watermark.

The safe recovery procedure is:

```text
delete only that ticker's pipeline_state row
→ preserve existing stored market data
→ rerun ticker
→ ticker is treated as a full load
→ extraction starts from 2021-01-01
→ idempotent upserts merge with existing rows
→ new state is created
```

The whole database does not need to be deleted.

---

## 24. What This Project Demonstrates

The strongest transferable Data Engineering concepts in the project are:

```text
API ingestion
raw-data preservation
schema normalization
data validation
PostgreSQL
incremental loading
watermarks
overlap windows
upserts
idempotency
provider-correction handling
pipeline state
pipeline run history
dimensional modeling
fact and dimension tables
analytical SQL
window functions / CTEs / FILTER
retry policy
exponential backoff
logging and observability
automated testing
Docker
multi-asset orchestration
scheduling
CI
```

The project is intentionally not trying to demonstrate every possible Data Engineering technology.

---

## 25. Fast Refresh Before a Future Interview

If returning to the project after several months, review these sections in this order:

```text
1. Project in One Paragraph
2. High-Level Data Flow
3. Full Load vs Incremental Load
4. Pipeline State and Watermark
5. Three-Day Overlap
6. Idempotency and Provider Corrections
7. Staging vs Warehouse
8. Dimensional Model
9. Multi-Ticker Execution
10. Reliability Strategy
11. Docker / Scheduling / CI
12. Important Design Decisions
```

Then open `DEMO_GUIDE.md` for the exact commands and SQL queries used in a live walkthrough.

---

## 26. Current Scope Boundary

The project intentionally does not include:

```text
real-time streaming
high-frequency market data
trading execution
investment recommendations
machine-learning price prediction
Kafka
Spark
Kubernetes
paid cloud infrastructure
parallel ticker execution
web application
frontend
```

These omissions are scope decisions, not missing requirements for the project as currently defined.
