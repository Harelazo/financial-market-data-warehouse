# PROJECT_3_PLAN.md

# Project Name

Financial Market Data Warehouse

Possible repository name:

```text
financial-market-data-warehouse
```

---

# Project Status

**ACTIVE — CORE DATA ENGINEERING PIPELINE COMPLETE**

The core Data Engineering system is already implemented.

Completed major capabilities include:

```text
External API ingestion
→ raw-data preservation
→ typed transformation
→ validation
→ PostgreSQL staging
→ pipeline run tracking
→ pipeline state
→ incremental extraction
→ overlap windows
→ idempotent upserts
→ provider-correction handling
→ dimensional warehouse
→ analytical SQL
→ retries
→ exponential backoff
→ structured logging
→ failure and success observability
→ automated tests across major components
→ Dockerized application and PostgreSQL
→ dynamic ticker execution
→ sequential multi-asset execution
```

Completed through:

**Sprint 19 — Multi-Asset Sequential Execution**

Remaining work:

```text
Sprint 20
→ Simple Scheduling

Sprint 21
→ CI/CD with GitHub Actions

Sprint 22
→ Portfolio Demonstration

Sprint 23
→ Documentation & Final Polish
```

The project should continue to introduce useful, transferable Data Engineering concepts rather than add tools only for breadth.

---

# Project Purpose

Build a production-style Data Engineering pipeline that retrieves real financial-market data from an external API, preserves raw source responses, transforms and validates observations, loads data incrementally into PostgreSQL, maintains operational state, builds an analytical warehouse, and exposes useful historical-market analytics.

The project demonstrates:

```text
External API ingestion
→ Raw data preservation
→ Data normalization
→ Data validation
→ PostgreSQL
→ Incremental loading
→ Watermarks
→ Overlap windows
→ Upserts
→ Deduplication
→ Idempotency
→ Pipeline state tracking
→ Pipeline run history
→ Dimensional modeling
→ Analytical SQL
→ Retry policy
→ Exponential backoff
→ Structured logging
→ Automated testing
→ Docker
→ Dynamic asset execution
→ Multi-asset orchestration
→ Scheduling
→ CI/CD
→ Professional documentation
```

The two main goals remain:

```text
learn transferable Data Engineering concepts
```

and:

```text
build a strong portfolio project for technical recruiters
```

---

# Business Problem

Financial-market providers continuously publish new observations and may later correct previously published values.

A reliable data platform must answer:

```text
How do we load several years of historical data initially?

How do we retrieve only relevant new observations on later runs?

How do we safely re-request recent dates to discover provider corrections?

How do we prevent duplicate price rows?

How do we update an existing observation when the provider corrects it?

How do we preserve original API responses for auditing and reprocessing?

How do we model the data for analytical SQL?

How do we distinguish transient failures from permanent failures?

How do we retry external requests without retrying invalid data?

How do we make repeated pipeline execution idempotent?

How do we track successful and failed runs?

How do we make failures observable?

How do we allow a user to request different stock tickers?

How do we execute several requested tickers safely?

How do we run the pipeline automatically on a schedule?

How do we automatically verify that code changes do not break the project?
```

---

# Data Source

Primary source:

```text
Twelve Data API
```

Primary endpoint:

```text
/time_series
```

Current interval:

```text
1day
```

Observation fields used by the project include:

```text
datetime
open
high
low
close
volume
```

Source metadata includes:

```text
symbol
exchange
currency
```

The Twelve Data API key must never be written directly into:

```text
source code
logs
committed configuration
test fixtures
```

It is loaded from an environment variable.

---

# Current Asset Scope

The project is no longer tied to a hard-coded AAPL symbol.

The user may provide one or more ticker symbols dynamically through the CLI.

Example:

```bash
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

The system:

```text
receives requested tickers
→ normalizes them
→ removes duplicates
→ processes them sequentially
```

Each ticker maintains independent:

```text
pipeline state
warehouse identity
raw responses
pipeline run history
analytics
```

Concurrency remains intentionally out of scope.

---

# Historical Scope

Current full-load start date:

```text
2021-01-01
```

Current interval:

```text
1day
```

Current incremental overlap:

```text
3 calendar days
```

Daily market data remains the correct project scope because it is:

```text
large enough for meaningful engineering work
small enough for a portfolio system
appropriate for incremental loading
suitable for analytical SQL
compatible with provider limits
not a real-time streaming problem
```

---

# Out of Scope

The completed project will not attempt to provide:

```text
live trading
investment recommendations
automated buying or selling
high-frequency data
real-time WebSocket streaming
machine-learning price prediction
financial-advice features
Spark
Kafka
Kubernetes
paid cloud infrastructure
large transaction ownership redesign
concurrent multi-asset execution
web frontend
GUI
```

Airflow is not a default requirement.

It may only be considered if a future scheduling requirement clearly justifies its complexity.

---

# Zero-Cost Infrastructure Requirement

The project must remain zero-cost.

A Cloud Fundamentals sprint using AWS/S3 was considered.

Potential learning goals included:

```text
object storage
buckets
object keys
IAM
least privilege
cloud credentials
Python cloud SDKs
```

However, AWS and other potentially billable cloud infrastructure are intentionally excluded.

Do not introduce:

```text
Amazon S3
EC2
RDS
ECS
Lambda
Redshift
Glue
paid GCP infrastructure
paid Azure infrastructure
any other service that could generate a charge
```

This is a deliberate project decision.

Cloud concepts may be learned later in another project.

Do not introduce fake cloud architecture merely to increase the technology list.

---

# Current High-Level Architecture

```text
User / CLI
        ↓
Ticker input
        ↓
normalize + deduplicate
        ↓
Sequential asset orchestration
        ↓
run_pipeline(symbol)
        ↓
Twelve Data API
        ↓
bounded retries / exponential backoff
        ↓
Raw JSON Storage
        ↓
Replay
        ↓
Transformation
        ↓
MarketPriceRecord
        ↓
Validation
        ↓
PostgreSQL Staging
        ↓
Incremental Upserts
        ↓
Warehouse Dimensions
        ↓
Warehouse Fact
        ↓
Pipeline State
        ↓
Pipeline Run Completion
        ↓
Exchange Lookup
        ↓
Analytical SQL
        ↓
MarketAnalytics
        ↓
CLI Output
```

Supporting concerns:

```text
Configuration
Secrets management
Logging
Retries
Pipeline state
Run history
Idempotency
Automated tests
Docker
Scheduling
CI/CD
Portfolio documentation
```

---

# Core Orchestration Boundary

The reusable single-asset pipeline boundary is:

```python
run_pipeline(symbol)
```

This function represents one ticker execution.

It should remain unaware of whether the caller requested one ticker or several.

Responsibilities include:

```text
ticker normalization
database health check
database initialization
ticker-specific state lookup
extraction planning
API extraction
raw storage
replay
transformation
validation
staging loading
warehouse loading
latest stored date lookup
pipeline-state advancement
pipeline-run success/failure tracking
```

Multi-asset orchestration exists outside this function.

Scheduling should also reuse the existing application entry point rather than rewrite the pipeline.

---

# Current Repository Principles

Add files or abstractions only when a real responsibility exists.

Do not introduce modules merely to make the repository appear more sophisticated.

Current logical responsibilities include:

```text
src/main.py
→ CLI and top-level orchestration

src/config.py
→ configuration and secrets

src/api_client.py
→ Twelve Data HTTP interaction and retry policy

src/raw_storage.py
→ raw response persistence and replay

src/transform.py
→ normalization into typed records

src/validate.py
→ source-record validation

src/incremental.py
→ full versus incremental extraction planning

src/database.py
→ PostgreSQL staging, operational state, warehouse persistence

src/analytics.py
→ analytical SQL and analytics aggregation
```

Future scheduling or CI files should be added only where their responsibilities are clear.

---

# Data Layers

## 1. Source Layer

External data returned by Twelve Data.

The pipeline does not control:

```text
availability
provider schema
ordering
data quality
HTTP behavior
provider corrections
```

---

## 2. Raw Layer

Successful provider responses are stored before transformation.

Raw storage provides:

```text
reproducibility
auditability
debugging
replay without another API request
visibility into provider changes
protection against transformation bugs
```

Raw source files remain immutable.

No-data responses do not create meaningless raw files.

Raw storage remains local/persisted through the current project setup.

---

## 3. Staging Layer

Current staging table:

```text
market_data.daily_prices
```

Current business grain:

```text
source_name
+ symbol
+ interval
+ price_date
```

Staging remains close to the accepted source meaning.

It provides:

```text
queryable normalized source data
database-level uniqueness
idempotent replay
provider-correction handling
```

---

## 4. Warehouse Layer

Current analytical model:

```text
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

Supporting operational tables:

```text
pipeline_run
pipeline_state
```

---

# Warehouse Grain

## dim_exchange

One row per exchange.

---

## dim_asset

Business identity includes:

```text
source_name
+ symbol
+ exchange
```

---

## dim_date

One row per calendar date.

Date key:

```text
YYYYMMDD
```

Example:

```text
2026-08-15
→ 20260815
```

---

## fact_daily_market_price

Required grain:

```text
one row per asset per trading date
```

Current uniqueness:

```text
asset_key
+ date_key
```

---

# Pipeline Run Model

`pipeline_run` represents one ticker pipeline execution.

Tracked information includes:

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

Current statuses:

```text
running
success
failed
```

The table represents durable operational history.

For multi-asset CLI execution:

```text
AAPL MSFT NVDA
```

the current design intentionally creates separate runs:

```text
run 101 → AAPL
run 102 → MSFT
run 103 → NVDA
```

No parent batch-run hierarchy is required.

---

# Pipeline State Model

`pipeline_state` represents successful incremental progress.

Current grain:

```text
source_name
+ symbol
+ interval
```

Tracked state includes:

```text
last_successful_date
last_successful_run_id
updated_at
```

PostgreSQL is the authoritative state source.

A local file must not become the authoritative watermark.

Each ticker has independent state.

---

# Full Load Behavior

For an asset with no existing pipeline state:

```text
build full-load extraction plan
→ request historical range from 2021-01-01
→ preserve raw response
→ transform
→ validate
→ upsert staging
→ load warehouse
→ determine confirmed latest stored date
→ update pipeline_state
→ mark pipeline_run success
```

The load must remain repeatable without creating duplicate business observations.

---

# Incremental Load Behavior

For an asset with existing successful state:

```text
read last_successful_date
→ calculate overlap-aware extraction range
→ request only relevant recent data
→ preserve raw response
→ transform and validate
→ upsert staging
→ upsert warehouse
→ update state only after successful processing
```

Important behavior:

```text
previously processed observations may be re-requested
provider corrections may update existing rows
duplicates must not be created
the watermark must not advance after failure
```

---

# Overlap Strategy

Current overlap:

```text
overlap_days = 3
```

Purpose:

```text
re-request recent dates
→ detect provider corrections
→ safely update existing records
```

Overlap affects extraction range.

It must not move the pipeline watermark backwards.

---

# Watermark Contract

The pipeline watermark represents the furthest confirmed successful processing point.

Critical invariant:

**The watermark must never move backwards.**

Example:

```text
current watermark = 2026-08-14
overlap request begins = 2026-08-11
```

The saved state must not become:

```text
2026-08-11
```

It should remain at least:

```text
2026-08-14
```

unless newer successfully stored data advances it.

---

# Historical Backfill Recovery

If a ticker has incomplete older history while its state already points to a recent date, incremental execution will not automatically recover all missing history.

Current safe recovery procedure:

```text
delete only that ticker's pipeline_state row
→ preserve staging and warehouse data
→ rerun ticker
→ no state exists
→ full extraction begins at 2021-01-01
→ idempotent upserts merge safely
→ new state is stored
```

The full database does not need to be deleted.

---

# Idempotency Contract

The pipeline must be safe to run repeatedly.

Staging uses PostgreSQL conflict handling so that:

```text
new business observation
→ INSERT

same accepted observation again
→ no duplicate business row

corrected provider observation
→ UPDATE existing business row
```

Warehouse fact loading follows the same principle.

Idempotency is a central reliability property of the project.

---

# Retry Contract

Retry behavior applies only to plausibly transient failures.

## Retryable Network Errors

```text
requests.exceptions.Timeout
requests.exceptions.ConnectionError
```

## Retryable HTTP Statuses

```text
429
500
502
503
504
```

Permanent client, configuration, or validation errors remain non-retryable.

Application-level response validation remains outside the HTTP retry loop.

---

# Exponential Backoff

Current formula:

```python
delay = base_delay * (2 ** (attempt - 1))
```

Current configuration:

```text
maximum attempts = 3
base delay = 1 second
```

No sleep occurs after the final attempt.

The purpose is to avoid repeatedly applying immediate pressure to a temporarily unavailable provider.

---

# Logging Contract

The project uses Python standard:

```python
logging
```

Module loggers use:

```python
logger = logging.getLogger(__name__)
```

Operational levels:

```text
DEBUG
→ developer diagnostics

INFO
→ normal meaningful pipeline milestones

WARNING
→ recoverable abnormal events

ERROR
→ final pipeline failure

CRITICAL
→ reserved for genuinely critical system-level conditions
```

Retries are logged as `WARNING`.

Final unexpected failures use `logger.exception(...)`.

Secrets must never appear in logs.

---

# No-Data Contract

A valid provider request may return no market observations.

This is represented by:

```text
TwelveDataNoDataError
```

Current semantics:

```text
no-data
→ no retry
→ no raw file
→ no transform
→ no database market-data load
→ no false watermark advancement
→ pipeline_run success with zero counters
→ observable warning/info output
```

No-data is not automatically treated as pipeline failure.

---

# Failure Contract

A final exception after a run exists should:

```text
produce an ERROR log with traceback
→ preserve run context
→ mark pipeline_run failed
→ preserve current counters
→ store concise error message
→ avoid watermark advancement
→ re-raise the original exception
```

The pipeline must not silently swallow unexpected final failures.

---

# Transaction Decision

The current database implementation uses helper-level PostgreSQL connections.

Therefore staging, warehouse, state, and run-status operations are not wrapped in one large shared transaction.

Partial database progress is possible.

This is currently accepted because the system is protected by:

```text
idempotent staging writes
idempotent warehouse writes
incremental overlap
safe reruns
pipeline failure tracking
structured logging
```

A future shared transaction could conceptually group:

```text
staging load
+ warehouse load
+ pipeline-state advancement
```

However, implementing this would require a significant connection-ownership refactor.

That refactor remains intentionally deferred.

Do not introduce it unless a new correctness requirement clearly justifies it.

---

# Analytical SQL Scope

The analytical phase is complete after five meaningful analytical features.

Implemented analytics:

```text
1. return since date

2. moving-average information
   MA20
   MA50
   MA100
   MA150
   MA200

3. latest daily price change

4. distance from all-time high

5. rolling volatility
```

The project should not add analytics only for feature count.

Future project work must reuse these existing analytics.

---

# Unified Analytics Layer

Implemented:

```python
@dataclass
class MarketAnalytics:
    ...
```

and:

```python
get_market_analytics(...)
```

Purpose:

```text
application asks for analytics once
→ existing analytical SQL functions execute
→ unified MarketAnalytics object returned
```

The CLI does not need to coordinate five analytical functions independently.

---

# Analytics Start Date

CLI option:

```bash
--start-date YYYY-MM-DD
```

This controls the analytical return-since calculation.

It does **not** control ETL full-load history.

Example:

```bash
python -m src.main AAPL MSFT --start-date 2025-01-01
```

means:

```text
AAPL analytics use 2025-01-01
MSFT analytics use 2025-01-01
```

while a new ticker still receives historical ETL loading from:

```text
2021-01-01
```

---

# Insufficient Analytics Data

Some analytical functions require minimum history.

Examples:

```text
MA20
→ sufficient observations required

MA200
→ approximately 200 trading observations required

rolling volatility
→ sufficient return observations required
```

Unavailable metrics return `None`.

The CLI displays these safely as:

```text
N/A
```

Insufficient history should not crash the application.

---

# Testing Principles

Tests should protect important contracts rather than every implementation detail.

Current coverage includes major behavior across:

```text
API client
retry behavior
logging behavior
incremental planning
validation
staging upserts
provider corrections
warehouse dimensions
warehouse facts
warehouse orchestration
analytical SQL
top-level orchestration
pipeline-state safety
dynamic ticker behavior
multi-asset behavior
```

Mocked API tests must not consume provider credits.

PostgreSQL integration tests may use the project's test database.

The objective is meaningful protection, not artificial 100% coverage.

---

# Docker Principles

Current local Docker architecture:

```text
Docker Compose
├── pipeline application
└── PostgreSQL
```

The database service is long-running.

The pipeline application is a short-lived batch process:

```text
start
→ execute
→ exit
```

Docker must not alter business logic.

Do not introduce Kubernetes.

---

# Dockerfile

Current Dockerfile uses:

```text
CMD ["python", "-m", "src.main"]
```

rather than `ENTRYPOINT`.

This is intentionally acceptable.

The project should not change the Dockerfile merely to shorten a CLI command.

---

# Docker Execution

Current execution:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT --start-date 2025-01-01
```

After source changes:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT --start-date 2025-01-01
```

Manual local execution remains:

```bash
python -m src.main AAPL MSFT --start-date 2025-01-01
```

Both execution methods should remain available after scheduling is added.

---

# Dynamic Ticker Behavior

Completed in Sprint 18.

Current flow:

```text
user supplies ticker
→ normalize with strip().upper()
→ inspect ticker-specific state
→ new ticker gets full load
→ existing ticker gets incremental load
→ warehouse is updated
→ existing analytics execute
→ analytical summary is displayed
```

For a new ticker:

```text
no state
→ full historical load
```

For an existing ticker:

```text
existing state
→ incremental load
```

User-facing handling includes:

```text
invalid / unsupported ticker
provider no-data
insufficient analytical history
pipeline failure
```

The application remains CLI-based.

No web frontend or GUI is planned.

---

# Multi-Asset Behavior

Completed in Sprint 19.

Example:

```bash
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Execution:

```text
AAPL pipeline
→ analytics

MSFT pipeline
→ analytics

NVDA pipeline
→ analytics
```

Execution remains sequential.

---

# Ticker Normalization

Each CLI ticker is normalized:

```text
strip whitespace
→ uppercase
```

Example:

```text
" aapl "
→ "AAPL"
```

`run_pipeline(symbol)` also normalizes its own input so it remains safe as an independent reusable boundary.

---

# Duplicate Ticker Policy

Requested duplicates are removed while preserving the user's order.

Example:

```text
AAPL MSFT AAPL NVDA MSFT
```

becomes:

```text
AAPL MSFT NVDA
```

Each ticker executes at most once during one CLI invocation.

---

# Multi-Asset Failure Policy

One expected ticker failure must not stop later tickers.

Example:

```text
AAPL
→ success

BAD
→ failure

MSFT
→ still executes
```

`run_pipeline(symbol)` remains responsible for:

```text
mark ticker run failed
→ raise
```

The outer multi-ticker orchestration decides to continue.

This keeps responsibilities separated.

---

# Multi-Asset Run History

A multi-asset CLI execution does not create a new batch hierarchy.

Example:

```text
CLI:
AAPL MSFT NVDA
```

results in:

```text
run 1 → AAPL
run 2 → MSFT
run 3 → NVDA
```

Do not introduce:

```text
parent batch run
child run model
batch status table
batch partial-success schema
```

unless a future real requirement appears.

---

# Scheduling Goal

Sprint 20 will add simple automated execution.

The scheduling phase should teach:

```text
scheduler responsibility
scheduled cadence
timezone behavior
missed executions
manual override
scheduled logs
job-level retry versus HTTP retry
overlapping execution prevention
```

Use the simplest meaningful scheduler.

Airflow remains optional.

Do not introduce Airflow only because it is a recognizable Data Engineering technology.

---

# Scheduling Principles

Scheduling must:

```text
reuse existing CLI / pipeline behavior
preserve ticker-specific state
preserve incremental loading
preserve overlap
preserve idempotency
preserve manual execution
provide visible logs
remain easy to understand
```

The scheduler should not reimplement pipeline logic.

Conceptually:

```text
scheduler
↓
existing command
↓
multi-asset CLI
↓
existing sequential pipeline
```

---

# CI/CD Goal

A new dedicated sprint has been added:

**Sprint 21 — CI/CD with GitHub Actions**

Purpose:

Automatically validate repository changes.

Current model:

```text
developer changes code
→ manually runs pytest
```

Target model:

```text
git push / pull request
→ GitHub Actions
→ clean runner
→ install dependencies
→ configure required test services
→ run pytest
→ PASS / FAIL visible in GitHub
```

---

# CI/CD Learning Goals

Sprint 21 should teach:

```text
Continuous Integration
GitHub Actions
workflow YAML
workflow triggers
clean CI runners
dependency installation
environment variables in CI
PostgreSQL service containers
automatic test enforcement
repository status checks
```

The project is not attempting full Continuous Deployment.

---

# CI/CD Scope

Expected workflow:

```text
checkout repository
↓
configure Python
↓
install requirements
↓
start PostgreSQL test service if required
↓
configure safe test environment
↓
run pytest
```

Expected repository structure:

```text
.github/
└── workflows/
    └── tests.yml
```

Likely triggers:

```text
push
pull_request
```

Manual triggering may be added only if useful.

---

# CI/CD Non-Goals

Do not add:

```text
automatic deployment
AWS deployment
Azure deployment
GCP deployment
Jenkins
Kubernetes
complex release pipelines
artifact registry infrastructure without need
unnecessary DevOps tooling
```

The goal is automated validation, not enterprise delivery infrastructure.

---

# Portfolio Goal

The project should be understandable to a reviewer without requiring them to inspect every source file.

The final portfolio demonstration should include:

```text
architecture diagram
warehouse schema diagram
example pipeline run
example full-load flow
example incremental flow
overlap/provider correction behavior
failure/retry example
dynamic ticker example
multi-asset example
selected analytical output
Docker execution
scheduled execution
CI workflow status
```

Avoid creating a large Pandas reporting layer.

The strongest portfolio value should come from demonstrating engineering architecture and reliability decisions.

---

# Documentation Goal

The final README should explain:

```text
what problem the project solves
architecture
setup
configuration
Docker
raw-data preservation
transformation
validation
PostgreSQL staging
warehouse model
incremental loading
watermark semantics
overlap strategy
idempotent upserts
provider corrections
retry policy
exponential backoff
structured logging
pipeline run history
pipeline state
testing
dynamic ticker usage
multi-asset behavior
scheduling
CI/CD
known limitations
future improvements
```

A reviewer should be able to understand the major design decisions without reading the entire codebase.

---

# Completed Sprint History

## Sprint 1 — Feasibility, API Fundamentals, and Project Definition

Completed.

Verified the external provider and established project scope.

---

## Sprint 2 — Repository Setup and Configuration

Completed.

Implemented project configuration and secret-safe environment loading.

---

## Sprint 3 — API Client

Completed.

Implemented reusable Twelve Data time-series retrieval and exception handling.

---

## Sprint 4 — Raw Data Layer

Completed.

Implemented immutable raw response storage, metadata, and replay.

---

## Sprint 5 — Transformation and Normalization

Completed.

Implemented typed normalization into `MarketPriceRecord`.

---

## Sprint 6 — Validation

Completed.

Implemented explicit market-data validation rules and validation issues.

---

## Sprint 7 — PostgreSQL Fundamentals and Docker Database

Completed.

PostgreSQL runs locally through Docker Compose.

---

## Sprint 8 — Staging Schema and Initial Load

Completed.

Historical normalized market data loads into PostgreSQL staging.

---

## Sprint 9 — Pipeline Run History and State

Completed.

Implemented:

```text
pipeline_run
pipeline_state
success/failure tracking
watermark state
```

---

## Sprint 10 — Incremental Extraction

Completed.

Implemented full versus incremental extraction planning and overlap behavior.

---

## Sprint 11 — Upserts, Deduplication, and Idempotency

Completed.

Implemented staging upserts and provider-correction handling.

---

## Sprint 12 — Warehouse Modeling and Loading

Completed.

Implemented:

```text
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

and warehouse loading/upsert behavior.

The original roadmap separated modeling and loading into two phases.

In the actual project these responsibilities were completed together.

---

## Sprint 13 — Analytical SQL

Completed.

Implemented five analytical SQL features and intentionally stopped there.

---

## Sprint 14 / 15 — Reliability, Retries, Logging, and Observability

Completed as one consolidated reliability phase.

Learned and implemented:

```text
transient versus permanent errors
bounded retries
HTTP retry policy
rate-limit handling
exponential backoff
structured logging
secret-safe logging
pytest caplog
success observability
failure observability
transaction-boundary analysis
```

Transaction ownership redesign was deliberately deferred.

---

## Sprint 16 — Testing Gaps

Completed.

Performed focused coverage analysis rather than chasing 100% coverage.

Added important orchestration/state tests including:

```text
successful main orchestration
failure does not advance state
no-work path
state advancement safety
non-decreasing watermark behavior
```

Tests focus on important contracts.

---

## Sprint 17 — Containerize the Pipeline

Completed.

Learned:

```text
Dockerfile
image
container
build context
environment variables in containers
service networking
service dependencies
startup behavior
```

Implemented:

```text
Python application container
PostgreSQL container
Docker Compose application + database workflow
environment injection
database health check
persistent database storage
persistent raw-data storage
```

The complete pipeline now runs reproducibly through Docker.

---

## Sprint 18 — Dynamic Ticker and User-Facing Analytics

Completed.

Implemented:

```text
run_pipeline(symbol)
CLI with argparse
ticker normalization
new ticker → full load
existing ticker → incremental load
warehouse exchange lookup
MarketAnalytics
get_market_analytics(...)
user-facing analytical output
N/A handling
invalid ticker handling
```

Verified locally and through Docker.

---

## Sprint 19 — Multi-Asset Sequential Execution

Completed.

Implemented:

```text
multiple positional tickers
nargs="+"
per-symbol normalization
duplicate removal
order preservation
sequential execution
independent state per ticker
independent full/incremental behavior
shared analytics start date
per-ticker analytics
failure isolation
separate pipeline runs
```

Example:

```bash
python -m src.main AAPL MSFT AAPL --start-date 2025-01-01
```

executes:

```text
AAPL
MSFT
```

once each.

Failure policy:

```text
AAPL → success
BAD  → failure
MSFT → still executes
```

Verified locally and through Docker.

Added focused tests for:

```text
sequential processing order
duplicate removal
continuation after ticker failure
shared analytics start date
```

---

# Remaining Sprint Plan

# Sprint 20 — Simple Scheduling

## Goal

Allow the pipeline to execute automatically on a defined schedule.

The sprint should remain intentionally small.

The purpose is to demonstrate recurring operation, not build a complex orchestration platform.

---

## Learn

```text
scheduler responsibility
scheduled cadence
timezone handling
missed executions
manual execution
scheduled execution
scheduled logs
job-level retry
HTTP-level retry
overlapping job prevention
```

---

## Before Implementation

Inspect:

```text
main.py
Dockerfile
docker-compose.yml
environment configuration
logging behavior
multi-asset CLI
current Docker execution
```

Determine:

```text
which tickers run automatically
how often the pipeline runs
what time it runs
which timezone controls the schedule
whether scheduler invokes Python or Docker
how logs are inspected
whether job-level retry is useful
how overlapping executions are prevented
```

---

## Implementation Principle

Use the simplest scheduling mechanism that satisfies the project.

Conceptual target:

```text
scheduler
↓
existing CLI / Docker command
↓
existing multi-asset processing
↓
ticker-specific state
↓
incremental loading
```

---

## Requirements

```text
defined schedule
visible execution logs
manual override
safe repeated execution
no duplicated business logic
```

---

## Airflow Decision

Airflow remains optional.

Only introduce it if a real requirement justifies:

```text
DAG management
multiple dependent tasks
scheduler metadata
backfills
operational UI
```

Do not use Airflow only for keyword value.

For the current single primary pipeline, a simpler scheduler is preferred if sufficient.

---

## Non-Goals

```text
concurrency
threading
multiprocessing
async execution
parallel ticker processing
cloud scheduling
Kubernetes
new analytics
pipeline redesign
```

---

## Deliverable

The existing multi-asset pipeline can run automatically on a defined cadence while manual execution still works.

---

# Sprint 21 — CI/CD with GitHub Actions

## Goal

Automatically validate repository changes.

The project should no longer rely only on the developer remembering to run tests manually.

---

## Learn

```text
Continuous Integration
GitHub Actions
workflow files
YAML
workflow triggers
GitHub runners
clean environments
dependency installation
environment variables
service containers
automated test enforcement
CI status
```

---

## Initial Target

```text
git push / pull request
        ↓
GitHub Actions
        ↓
checkout repository
        ↓
configure Python
        ↓
install dependencies
        ↓
configure PostgreSQL if required
        ↓
run pytest
        ↓
PASS / FAIL
```

---

## Repository Addition

Expected:

```text
.github/
└── workflows/
    └── tests.yml
```

---

## Triggers

Initial likely triggers:

```text
push
pull_request
```

Manual workflow execution may be added if useful.

---

## PostgreSQL in CI

Inspect the test suite before implementation.

If tests require PostgreSQL, configure a PostgreSQL service container.

Conceptually:

```text
GitHub Actions Runner
├── Python tests
└── PostgreSQL service
```

Use test-only configuration.

Do not require production database credentials.

---

## Environment Variables

CI should follow the existing configuration principle:

```text
code in Git
+
environment-specific values outside application code
```

Use GitHub Secrets only for values that genuinely need to be secret.

Do not put production credentials in CI.

---

## Testing Strategy

The workflow should run the existing test suite rather than create a separate CI-specific version of the project.

Expected command:

```bash
pytest
```

The workflow should fail if the suite fails.

---

## Expected Result

Each relevant repository change receives automatic status:

```text
✓ tests passed
```

or:

```text
✗ tests failed
```

This demonstrates that automated tests are actively enforced.

---

## Optional

Add a CI status badge later during documentation polish.

---

## Non-Goals

```text
automatic deployment
Continuous Deployment
paid cloud
Jenkins
Kubernetes
complex release pipelines
artifact registries without a real need
broad DevOps expansion
```

---

## Deliverable

GitHub automatically executes the project's tests on relevant repository changes and displays a reliable PASS/FAIL result.

---

# Sprint 22 — Portfolio Demonstration

## Goal

Make the engineering result understandable quickly.

A reviewer should not need to manually inspect every module or database table.

---

## Create

```text
architecture diagram
warehouse schema diagram
example successful pipeline run
example full-load flow
example incremental flow
selected analytical output
```

Also demonstrate:

```text
new ticker
→ full historical load

existing ticker
→ incremental / overlap load

provider correction
→ upsert

temporary HTTP failure
→ retry

multiple tickers
→ sequential execution

one ticker failure
→ later tickers continue

scheduled execution
→ recurring pipeline run

repository change
→ GitHub Actions tests
```

---

## Portfolio Emphasis

Focus on:

```text
problem
→ architecture
→ design decision
→ implementation
→ reliability guarantee
→ tradeoff
```

Do not simply list technologies.

---

## Non-Goal

Building another reporting application.

Do not create a large Pandas/dashboard layer.

---

## Deliverable

A technical reviewer can quickly understand:

```text
what the system does
how the data flows
how incremental processing works
how reliability is handled
why the architecture was chosen
```

---

# Sprint 23 — Documentation and Final Polish

## Goal

Finish the repository as a professional portfolio project.

---

## Review and Implement

```text
README
setup instructions
.env.example
Docker commands
architecture explanation
schema explanation
raw-data strategy
validation strategy
incremental strategy
watermark behavior
overlap strategy
upsert / idempotency strategy
provider-correction handling
retry policy
logging strategy
testing strategy
dynamic ticker usage
multi-asset behavior
scheduling
CI/CD
limitations
future work
repository cleanliness
```

---

## README Structure

The final README should make it easy to understand:

```text
1. What the project is

2. What problem it solves

3. Architecture

4. Technology stack

5. Data flow

6. Data model

7. Full versus incremental loading

8. State / watermark design

9. Overlap and provider corrections

10. Reliability and retries

11. Logging and observability

12. Testing

13. Docker

14. CLI usage

15. Multi-asset behavior

16. Scheduling

17. CI/CD

18. Design decisions and tradeoffs

19. Limitations

20. Setup instructions
```

---

## Clean-Environment Verification

Verify from a clean setup that:

```text
dependencies can be installed
configuration errors are understandable
database can start
application can run
tests can run
Docker execution works
multi-asset execution works
documentation matches reality
CI passes
```

---

## Final Repository Cleanup

Review:

```text
unused files
temporary output
test artifacts
accidental secrets
stale documentation
old commands
duplicate instructions
incorrect roadmap references
```

---

## Deliverable

Professional final repository ready to show as a Data Engineering portfolio project.

After this sprint, Project 3 should be considered complete unless a concrete defect is found.

---

# Learning Rules

The teaching workflow remains mandatory.

Before a genuinely new concept:

```text
1. Explain what it means.

2. Explain why it exists.

3. Explain where it fits in the architecture.

4. Teach the relevant syntax.

5. Show a small example when useful.

6. Explain common mistakes.

7. Give one focused project task.

8. The user implements meaningful learning work.

9. Review correctness, architecture, business logic, and maintainability.

10. Continue at a good pace.
```

For repetitive mechanical work that no longer teaches a meaningful concept, it is acceptable to provide the implementation directly when appropriate.

Do not force repetition of already-understood boilerplate purely for practice.

---

# Review Priorities

When reviewing project code, prioritize:

```text
correctness
architecture
business logic
maintainability
data integrity
failure behavior
testability
```

Do not spend disproportionate time on superficial formatting or style unless it affects maintainability.

---

# Do Not

```text
rush into implementation before teaching a genuinely new concept

add tools only because they look impressive

repeat Project 2 patterns unnecessarily

expand analytics only for feature count

introduce concurrency

introduce cloud infrastructure

introduce AWS

introduce Kubernetes

introduce a large transaction refactor without a new correctness need

introduce Airflow without justification

hide important business logic inside test fixtures

change architecture without explaining why

log secrets

advance pipeline state before successful processing

create a batch-run hierarchy without a real requirement

build a web frontend

add deployment infrastructure to the CI sprint

keep extending the project indefinitely after the roadmap is complete
```

---

# Architecture Principles

Keep source-specific API behavior separate from general pipeline behavior.

Preserve raw data before transformation.

Make repeated runs safe.

Use PostgreSQL constraints as part of data integrity.

Prefer SQL for warehouse analytics when SQL is the appropriate tool.

Track pipeline runs and state explicitly.

Advance the watermark only after successful processing.

Use overlap intentionally to detect provider corrections.

Treat idempotency as a core reliability property.

Retry only failures that are plausibly transient.

Keep final error logging centralized where sufficient orchestration context exists.

Keep secrets outside Git and logs.

Test important contracts rather than every implementation detail.

Introduce tools gradually.

Prefer a smaller complete system over a large superficial system.

Prefer architecture decisions that can be explained and defended.

Reuse existing business logic from new operational layers.

Do not let scheduling, CI, or Docker duplicate pipeline logic.

---

# Current Important Decisions

Already decided:

```text
Provider
→ Twelve Data

Interval
→ 1day

Full-load start date
→ 2021-01-01

Incremental overlap
→ 3 calendar days

Primary state source
→ PostgreSQL pipeline_state

Raw responses
→ preserved before transformation

Raw storage
→ local/persisted, not cloud

Staging load
→ PostgreSQL upsert

Warehouse fact
→ PostgreSQL upsert

Analytical scope
→ five meaningful features

HTTP transient failures
→ bounded retries

Backoff
→ exponential

Logging
→ Python standard logging

Final failure logging
→ orchestration layer

No-data
→ successful zero-row behavior where appropriate

Transaction redesign
→ intentionally deferred

Dynamic ticker
→ implemented

Ticker normalization
→ strip().upper()

Multi-asset execution
→ implemented

Multi-asset mode
→ sequential

Duplicate ticker behavior
→ process once while preserving order

Multi-asset failure policy
→ failed ticker does not stop later tickers

Pipeline run model
→ separate run per ticker

Batch parent/child model
→ not required

Docker
→ application + PostgreSQL via Docker Compose

Airflow
→ optional, not default

Cloud / AWS
→ intentionally excluded

Project cost
→ zero-cost

CI/CD
→ GitHub Actions planned for Sprint 21

Portfolio emphasis
→ architecture and reliability over chart quantity
```

---

# Decisions Still Open

Only the following remain genuinely open:

```text
exact scheduling mechanism

scheduled ticker configuration

scheduled cadence

scheduled execution time

scheduling timezone

whether scheduler invokes local Python or Docker

scheduled log destination / inspection method

job-level retry policy

overlapping scheduled-run prevention

exact GitHub Actions Python setup

whether PostgreSQL service container is required for all CI tests

exact CI triggers beyond push / pull_request

exact committed portfolio demonstration outputs

final README organization
```

These should be decided during the relevant sprint rather than guessed in advance.

---

# Current Definition of Done

The project is complete when:

```text
a new user can configure the project safely

PostgreSQL and the application can run reproducibly

one or more tickers can be entered dynamically

a new ticker receives an initial historical load

a known ticker receives an incremental load

duplicate requested tickers are not processed twice

multiple assets execute sequentially

one expected ticker failure does not stop later tickers

repeated runs do not create duplicate business observations

provider corrections can update stored observations

raw responses are preserved

pipeline state advances only after success

watermarks do not move backwards

transient HTTP/network failures are retried safely

final failures are visible and recorded

warehouse tables remain queryable and correct

existing analytics can be shown to the user

the pipeline can run automatically on a schedule

manual execution still works

critical behavior is protected by tests

tests run automatically through CI

CI status is visible in GitHub

secrets are excluded from Git and logs

architecture and schema diagrams exist

README explains setup and design decisions

the repository can be demonstrated from a clean setup

the project remains zero-cost
```

---

# Final Roadmap

```text
Completed Core Work
        ↓
Sprint 19 — Multi-Asset Sequential Execution
        ↓
Sprint 20 — Simple Scheduling
        ↓
Sprint 21 — CI/CD with GitHub Actions
        ↓
Sprint 22 — Portfolio Demonstration
        ↓
Sprint 23 — Documentation & Final Polish
        ↓
PROJECT COMPLETE
```

---

# Next Session

Begin:

```text
Sprint 20 — Simple Scheduling
```

First session order:

```text
1. Inspect the current repository.

2. Read:
   PROJECT_STATE.md
   DAILY_REPORT.md
   PROJECT_3_PLAN.md

3. Inspect:
   main.py
   Dockerfile
   docker-compose.yml
   environment configuration
   logging behavior

4. Confirm current Sprint 19 behavior.

5. Compare realistic zero-cost scheduling options.

6. Decide:
   scheduled tickers
   cadence
   execution time
   timezone
   Docker vs host execution
   logging approach
   overlap prevention
   job-level retry policy

7. Choose the smallest justified scheduling solution.

8. Only then begin implementation.
```

Do not begin with:

```text
Airflow
concurrency
parallel asset processing
cloud deployment
AWS
Kubernetes
new analytics
transaction ownership redesign
web frontend
CI/CD implementation
```

until Sprint 20 is deliberately completed.

---

# Session After Sprint 20

Begin:

```text
Sprint 21 — CI/CD with GitHub Actions
```

First session order:

```text
1. Inspect the current complete test suite.

2. Inspect pytest.ini.

3. Inspect requirements.txt.

4. Identify which tests require PostgreSQL.

5. Inspect test database configuration.

6. Identify required environment variables.

7. Explain GitHub Actions concepts.

8. Design the smallest CI workflow.

9. Configure Python.

10. Install dependencies.

11. Configure PostgreSQL service if required.

12. Run pytest automatically.

13. Verify a failing test causes CI failure.

14. Verify the complete suite produces a successful CI status.
```

Do not add:

```text
deployment
paid cloud
Kubernetes
Jenkins
complex release infrastructure
```

during Sprint 21.
