# PROJECT_STATE.md

# Project Name

Financial Market Data Warehouse

# Project Purpose

Build a production-style Data Engineering pipeline that retrieves real financial-market data from an external API, preserves original source responses, transforms and validates observations, loads data incrementally into PostgreSQL, tracks operational execution and progress, exposes data through an analytical warehouse, and handles expected operational failures deliberately.

The project focuses on transferable Data Engineering concepts rather than repeating the previous:

```text
CSV
→ Pandas
→ SQLite
→ reports
```

Current project concepts include:

```text
External API ingestion
→ raw-data preservation
→ replayability
→ typed transformation
→ explicit validation
→ PostgreSQL staging
→ pipeline run history
→ pipeline state
→ watermark-based incremental extraction
→ overlap windows
→ idempotent upserts
→ correction handling
→ dimensional warehouse
→ analytical SQL
→ retries and exponential backoff
→ structured logging
→ operational observability
→ automated testing
```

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
* Sprint 12 — Warehouse Modeling and Warehouse Loading
* Sprint 13 — Analytical SQL
* Reliability, Retries, Logging, and Observability phase

Sprint 13 was intentionally closed after five meaningful analytical features rather than adding more features only for volume.

The Reliability phase is now also complete.

The full project test suite passes after the reliability and logging changes.

---

# Current High-Level Architecture

```text
Twelve Data API
        ↓
src/api_client.py
        ↓
validated raw dictionary
        ↓
src/raw_storage.py
        ↓
immutable raw JSON + metadata sidecar
        ↓
replayable Python dictionary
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
dim_exchange
dim_asset
dim_date
        ↓
warehouse fact
fact_daily_market_price
        ↓
pipeline_state update
        ↓
pipeline_run completion
        ↓
analytical SQL
```

Operational behavior is supported by:

```text
bounded retries
exponential backoff
structured logging
pipeline-run success/failure recording
idempotent reprocessing
```

---

# Current Entry Point

Run command:

```bash
python -m src.main
```

Current configured stream:

```text
source_name = twelve_data
symbol = AAPL
interval = 1day
```

Current historical full-load start date:

```text
2021-01-01
```

Current incremental overlap:

```text
3 calendar days
```

The hard-coded `AAPL` configuration is a known temporary limitation.

Dynamic ticker input is planned.

---

# Pipeline Execution Flow

## Bootstrap

```text
check PostgreSQL connection
→ initialize required schema/tables
```

Initialization happens before a pipeline run is created.

A failure before `run_id` exists cannot currently be persisted into `pipeline_run`.

---

## Extraction Planning

```text
read pipeline_state
→ obtain last_successful_date
→ build ExtractionPlan
→ choose full or incremental load
→ calculate start_date / end_date
```

Missing state selects the full-load path.

Existing state selects the incremental path.

---

## Tracked Run

```text
start_pipeline_run(...)
→ status = running
→ receive run_id
```

---

## No-Work Path

When:

```text
should_extract = False
```

the pipeline:

```text
does not call Twelve Data
→ marks pipeline_run success
→ records zero counters
→ does not advance pipeline_state
```

---

## No-Data Path

When Twelve Data accepts the requested range but provides no observations:

```text
TwelveDataNoDataError
→ WARNING log
→ mark pipeline_run success
→ zero counters
→ no raw file
→ no transform
→ no validation
→ no database load
→ no watermark advancement
→ INFO completion log
```

No-data is treated as a valid zero-row run, not as a pipeline failure.

---

## Data-Bearing Path

```text
request Twelve Data
→ record rows_extracted
→ store immutable raw response
→ store metadata sidecar
→ replay raw response
→ transform to MarketPriceRecord
→ validate
→ record rows_rejected
→ fail when validation issues exist
→ upsert staging
→ collect inserted / updated counts
→ load warehouse dimensions
→ upsert warehouse fact
→ determine latest confirmed staging date
→ save pipeline_state
→ mark pipeline_run success
→ emit success summary log
```

---

## Failure Path

For a final exception after a run has been created:

```text
logger.exception(...)
→ preserve run context and traceback
→ mark_pipeline_run_failed(...)
→ store current counters
→ store concise error message
→ do not advance pipeline_state
→ re-raise original exception
```

Failure log context includes:

```text
run_id
symbol
interval
error_type
error_message
```

---

# API Client Contract

File:

```text
src/api_client.py
```

Main function:

```python
request_time_series(
    symbol: str,
    interval: str,
    start_date: date,
    end_date: date,
    max_attempts: int = 3,
    base_delay: float = 1,
) -> dict
```

Date parameters are converted to:

```text
YYYY-MM-DD
```

Current exception classes:

```text
TwelveDataAPIError
TwelveDataConnectionError
TwelveDataHTTPError
TwelveDataNoDataError
```

---

# Retry Policy

Retries are deliberately limited to transient API/network failures.

## Retryable network failures

```text
requests.exceptions.Timeout
requests.exceptions.ConnectionError
```

## Retryable HTTP statuses

```text
429
500
502
503
504
```

Examples of non-retryable HTTP failures:

```text
400
401
403
```

Application-level errors such as invalid JSON, malformed provider responses, configuration failures, and `TwelveDataNoDataError` are not retried.

The retry boundary surrounds only:

```text
requests.get()
→ network failure handling
→ HTTP status handling
```

JSON parsing and application-level response validation remain outside the retry loop.

---

# Exponential Backoff

Current formula:

```python
delay = base_delay * (2 ** (attempt - 1))
```

Example:

```text
max_attempts = 4
base_delay = 1

failure 1 → sleep 1
failure 2 → sleep 2
failure 3 → sleep 4
failure 4 → raise final exception
```

No sleep occurs after the final attempt.

---

# Structured Logging Contract

Python standard-library:

```python
logging
```

is used.

No external logging framework is currently required.

Application logging configuration is defined at the entry point.

Modules use:

```python
logger = logging.getLogger(__name__)
```

Current operational level policy:

## DEBUG

Detailed diagnostic information.

Examples:

```text
ExtractionPlan details
raw replay comparison
```

## INFO

Normal meaningful pipeline milestones.

Examples:

```text
database health check passed
database initialized
extraction completed
raw response stored
transformation completed
database load completed
pipeline completed successfully
```

## WARNING

Unexpected but recoverable conditions.

Examples:

```text
Timeout before retry
ConnectionError before retry
retryable HTTP status
valid no-data response
```

## ERROR

Final pipeline failure.

The final failure is logged centrally from the orchestration layer using:

```python
logger.exception(...)
```

This also preserves the traceback.

## CRITICAL

Not currently used for ordinary pipeline failures.

---

# Retry Logging Contract

Every retry that actually occurs produces one `WARNING`.

Network retry context:

```text
symbol
attempt
max_attempts
delay
```

HTTP retry context:

```text
symbol
status_code
attempt
max_attempts
delay
```

Final retry exhaustion is not separately logged as another `ERROR` inside the API client.

The final exception propagates to the orchestration layer, where the pipeline failure is recorded once with full context.

---

# Secret-Safe Logging

Secrets must never be logged.

The Twelve Data request parameters contain:

```python
"apikey": api_key
```

Therefore full request parameter dictionaries must not be logged.

PostgreSQL passwords must also never appear in logs.

Safe context includes:

```text
symbol
interval
start_date
end_date
attempt
max_attempts
delay
status_code
run_id
row counters
```

---

# Raw Data Layer

File:

```text
src/raw_storage.py
```

Raw storage provides:

```text
auditability
debugging
replayability
reprocessing without another API request
protection against transformation bugs
visibility into provider schema changes
```

Storage path:

```text
data/raw/YYYY/MM/DD/
```

Each successful response creates:

```text
<symbol>_<interval>_<timestamp>.json
<symbol>_<interval>_<timestamp>.metadata.json
```

Writes are atomic through temporary-file replacement.

Existing raw files are not silently overwritten.

No-data responses do not produce raw files.

---

# Transformation Contract

File:

```text
src/transform.py
```

Primary typed record:

```text
MarketPriceRecord
```

Current record grain:

```text
source_name
+ symbol
+ interval
+ price_date
```

Records include:

```text
currency
exchange
OHLC prices
volume
captured_at
raw_file_path
```

---

# Validation Contract

File:

```text
src/validate.py
```

Validation reports structured issues rather than silently correcting data.

Validation currently checks behavior including:

```text
negative prices
negative volume
OHLC relationships
future dates
duplicates inside transformed batches
```

If validation issues exist:

```text
rows_rejected = number of validation issues
pipeline fails
state does not advance
```

Known limitation:

`rows_rejected` currently counts validation issues rather than unique rejected observations.

One invalid record can therefore contribute multiple issues.

---

# PostgreSQL Staging

Main staging table:

```text
market_data.daily_prices
```

Business key:

```text
source_name
+ symbol
+ interval
+ price_date
```

Loading uses:

```sql
INSERT ... ON CONFLICT ... DO UPDATE
```

Behavior:

```text
new observation
→ INSERT

identical replay
→ no meaningful data change

provider correction
→ UPDATE existing business observation
```

This provides idempotent reprocessing and correction handling.

---

# Pipeline Run History

Table:

```text
market_data.pipeline_run
```

One row represents one execution.

Current tracked fields include:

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

The table provides durable operational history.

---

# Pipeline State

Table:

```text
market_data.pipeline_state
```

Current grain:

```text
source_name
+ symbol
+ interval
```

It stores:

```text
last_successful_date
last_successful_run_id
updated_at
```

The watermark represents the latest trusted successful progress.

Important rule:

```text
pipeline_state must not move ahead of successfully processed database data
```

The overlap window intentionally re-requests recent observations so provider corrections can be discovered.

---

# Warehouse Model

## dim_exchange

One row per exchange.

## dim_asset

One row per:

```text
source
+ symbol
+ exchange
```

## dim_date

One row per calendar date.

Uses deterministic:

```text
YYYYMMDD
```

integer keys.

## fact_daily_market_price

Grain:

```text
one row per asset per trading date
```

Includes:

```text
open
high
low
close
volume
captured_at
```

Fact loading uses conflict-safe upserts so corrected provider values can replace previous values without creating duplicate facts.

---

# Analytical SQL

File:

```text
src/analytics.py
```

Sprint 13 contains five completed analytical features.

## 1. get_return_since_date(...)

Returns the return between the first trading observation on/after a requested date and the latest trading observation.

## 2. get_moving_average_info(...)

Returns:

```text
current price
MA20
MA50
MA100
MA150
MA200
above/below flags
```

Insufficient history produces `None` where appropriate.

## 3. get_daily_price_change(...)

Uses:

```sql
LAG()
```

to compare the latest trading observation with the previous trading observation.

## 4. get_distance_from_all_time_high(...)

Returns:

```text
ATH close
ATH date
latest close
distance amount
distance percentage
days since ATH
```

## 5. get_rolling_volatility_info(...)

Calculates 20-return rolling daily volatility using:

```sql
LAG(...)
STDDEV_SAMP(...)
ROWS BETWEEN ... PRECEDING AND CURRENT ROW
```

Twenty returns require twenty-one price observations.

---

# Automated Testing Status

Current automated testing covers major components including:

```text
API client behavior
retry behavior
logging behavior using caplog
incremental planning
staging upserts
provider corrections
warehouse dimensions
warehouse fact behavior
warehouse orchestration
analytical SQL
```

Retry tests use mocked HTTP behavior and do not consume real Twelve Data API credits.

Current reliability scenarios include:

```text
Timeout then success
HTTP 503 then success
HTTP 401 without retry
all Timeout attempts exhausted
exponential-backoff sleep sequence
retry WARNING logging
absence of retry WARNING for non-retryable 401
```

The full project test suite currently passes.

Known testing gap:

```text
top-level main.py orchestration paths
```

still have less direct automated coverage than the underlying components.

This is the primary focus of the next sprint.

---

# Current Transaction Model

Database helper functions generally create and own their own PostgreSQL connections.

Therefore transaction boundaries are currently mostly per helper function rather than per complete pipeline load.

This means partial commits are possible across:

```text
staging load
warehouse load
pipeline-state update
pipeline-run completion
```

For example:

```text
staging succeeds
→ part of warehouse succeeds
→ later warehouse/state operation fails
→ pipeline run is marked failed
```

Previously committed writes remain stored.

---

# Transaction Decision

A stronger future transaction boundary could conceptually group:

```text
staging
+ warehouse
+ pipeline-state advancement
```

into one shared transaction.

However this would require changing connection ownership across many existing database helpers.

That redesign is intentionally deferred.

The current system already mitigates partial-write risk through:

```text
idempotent staging upserts
idempotent warehouse loading
incremental overlap
safe reruns
pipeline-run failure tracking
structured failure logging
```

No transaction ownership refactor is planned in the current project scope unless a later correctness requirement makes it necessary.

---

# Current Known Limitations

## Hard-Coded Asset

The primary pipeline currently uses:

```text
AAPL
```

The architecture already identifies state and warehouse data by asset, but the user-facing execution path is not yet dynamic.

This will be addressed in Sprint 18.

---

## Multi-Asset Coordination

The pipeline does not yet coordinate multiple assets in one execution.

Sequential multi-asset behavior is planned.

Concurrency is intentionally not planned.

---

## Separate Transaction Boundaries

Database helpers commit independently.

Partial database progress is therefore possible after a failed run.

This is accepted for the current scope because writes are designed to be safely repeatable.

---

## Warehouse Connection Granularity

Warehouse dimension and fact helper functions currently create separate PostgreSQL connections.

This is not optimized for batch efficiency.

No optimization is currently required.

---

## State Read-Then-Write Race

`save_pipeline_state()` currently performs:

```text
read existing state
→ insert or update
```

across separate operations.

This is not concurrency-safe.

Concurrency is outside the current project scope.

---

## Stale Running Runs

An unexpected process termination can leave:

```text
status = running
finished_at = NULL
```

No stale-run reconciliation mechanism currently exists.

---

## Test Database Provisioning

PostgreSQL integration tests require:

```text
financial_market_test_db
```

to exist.

A disposable automatically provisioned test database is not currently implemented.

---

## Schema Migration Strategy

Schema changes currently use initialization logic.

A dedicated migration framework has not been introduced.

---

## Database History

Staging and warehouse tables preserve the latest accepted value for each business key.

They do not preserve a database version of every provider correction.

Immutable raw responses remain the source-level audit history.

---

# Configuration

## Twelve Data

Required environment variable:

```text
TWELVE_DATA_API_KEY
```

Configuration function:

```python
get_twelve_data_api_key() -> str
```

Secrets must never be logged or committed.

---

## PostgreSQL

Required environment variables:

```text
POSTGRES_HOST
POSTGRES_PORT
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
```

Current local development configuration uses PostgreSQL through Docker.

---

# Docker Status

PostgreSQL is currently containerized.

Current service:

```text
database
```

Current database image:

```text
postgres:18
```

The Python pipeline itself still runs directly from the host machine.

Current run model:

```text
host Python application
        ↓
Docker PostgreSQL
```

Sprint 17 will change this to:

```text
Docker Compose
├── application
└── database
```

---

# Final Remaining Roadmap

## Sprint 16 — Testing Gaps

Perform a testing gap analysis across the completed pipeline.

Do not create large numbers of tests simply for coverage.

Prioritize behavior whose failure would materially affect correctness.

Primary targets:

```text
top-level orchestration
failure paths
no-data flow
no-work flow
successful state advancement
important integration boundaries
```

Transaction-redesign tests are not required because that redesign has intentionally been deferred.

---

## Sprint 17 — Containerize the Pipeline

Containerize the Python application.

Learn and implement:

```text
Dockerfile
application image
build context
environment variables inside containers
container networking
Docker Compose application + PostgreSQL
startup dependencies
```

Keep the deployment local and simple.

Do not introduce:

```text
Kubernetes
cloud infrastructure
```

---

## Sprint 18 — Dynamic Ticker and User-Facing Analytics

Remove the hard-coded ticker from the primary user flow.

Target interaction:

```text
user enters ticker
→ determine full or incremental load
→ execute pipeline
→ update warehouse
→ execute existing analytics
→ display analytical summary
```

A ticker without existing pipeline state should receive the normal full historical load.

A previously processed ticker should use incremental extraction.

Handle:

```text
invalid ticker
no provider data
insufficient analytical history
```

Reuse the five existing analytical features.

Do not add new analytics merely for volume.

---

## Sprint 19 — Multi-Asset Sequential Execution

Allow multiple requested tickers.

Example:

```text
AAPL
MSFT
NVDA
```

Run them sequentially.

Each asset keeps independent:

```text
pipeline state
warehouse identity
analytical history
```

Define explicit behavior for what happens if one requested asset fails.

Do not introduce concurrency.

---

## Sprint 20 — Scheduling

Add automated pipeline execution.

Learn:

```text
scheduler responsibility
job-level retry versus HTTP retry
cadence
timezone behavior
missed runs
manual versus scheduled execution
```

Use the simplest appropriate scheduling solution.

Airflow remains optional and should only be introduced if the project develops a concrete orchestration requirement that justifies it.

---

## Sprint 21 — Portfolio Demonstration

Create a concise demonstration of the finished Data Engineering system.

Include:

```text
architecture diagram
warehouse schema diagram
example pipeline run
new-ticker full-load example
incremental-run example
selected analytical results
```

Do not turn this phase into another large reporting or charting project.

---

## Sprint 22 — Documentation and Final Polish

Create the final repository presentation.

README should explain:

```text
project purpose
architecture
setup
Docker execution
raw-data preservation
validation
warehouse design
incremental loading
watermark
overlap strategy
idempotent upserts
provider correction handling
retries
exponential backoff
logging
pipeline observability
analytical functionality
dynamic ticker usage
testing
scheduling
```

Perform:

```text
clean-environment run
repository cleanup
final test run
```

---

# Explicitly Deferred / Out of Scope

Unless a future correctness requirement changes the decision, do not introduce:

```text
large transaction ownership redesign
concurrency
cloud deployment
Kubernetes
Airflow only for technology breadth
web frontend
GUI
large analytical expansion
heavy reporting layer
unnecessary frameworks
```

---

# Next Sprint

Begin:

```text
Sprint 16 — Testing Gaps
```

First action:

```text
perform a testing gap analysis
```

Do not begin by writing tests immediately.

Map critical pipeline behavior against existing automated coverage.

Then select only the missing tests that protect important correctness guarantees.

Primary expected gap:

```text
top-level main.py orchestration behavior
```

---

# Useful Commands

Activate environment:

```bash
source .venv/bin/activate
```

Start PostgreSQL:

```bash
docker compose up -d
```

Check Docker:

```bash
docker compose ps
```

Run pipeline:

```bash
python -m src.main
```

Run full test suite:

```bash
pytest
```

Verbose tests:

```bash
pytest -v
```

Open development PostgreSQL:

```bash
docker compose exec database psql -U harry -d financial_market_db
```

Open test PostgreSQL:

```bash
docker compose exec database psql -U harry -d financial_market_test_db
```

Important:

```bash
docker compose down -v
```

must not be used unless intentionally deleting the local PostgreSQL data volume.
