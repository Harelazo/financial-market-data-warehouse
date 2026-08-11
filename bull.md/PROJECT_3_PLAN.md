# PROJECT_3_PLAN.md

# Project Name

Financial Market Data Warehouse

Possible repository name:

```text
financial-market-data-warehouse
```

---

# Project Status

ACTIVE — CORE DATA ENGINEERING PIPELINE COMPLETE

The project has progressed beyond the original planning phase.

Completed major capabilities now include:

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
→ correction handling
→ dimensional warehouse
→ analytical SQL
→ retries
→ exponential backoff
→ structured logging
→ failure and success observability
→ automated tests across major components
```

The remaining work focuses on:

```text
testing gaps
containerizing the application
dynamic user-selected tickers
multi-asset execution
scheduling
portfolio demonstration
documentation and final polish
```

The project should continue to introduce useful Data Engineering concepts rather than add tools only for breadth.

---

# Project Purpose

Build a production-style Data Engineering pipeline that retrieves real financial-market data from an external API, preserves raw source responses, transforms and validates observations, loads data incrementally into PostgreSQL, maintains operational state, builds an analytical warehouse, and exposes useful historical-market analytics.

The project should demonstrate:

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
→ Run history
→ Dimensional modeling
→ Analytical SQL
→ Retry policy
→ Exponential backoff
→ Structured logging
→ Automated testing
→ Docker
→ Dynamic asset execution
→ Scheduling
→ Professional documentation
```

The main goal remains both:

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

How do we eventually allow a user to request different stock tickers?

How do we run the pipeline automatically on a schedule?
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

Source metadata used includes:

```text
symbol
exchange
currency
```

The Twelve Data API key must never be written directly into source code, logs, committed configuration, or test fixtures.

It is loaded from an environment variable.

---

# Current Asset Scope

The current primary pipeline execution still uses:

```text
AAPL
```

as a hard-coded symbol.

However, the architecture already stores state and warehouse data at an asset-aware grain.

The project will not finish with business logic tied permanently to AAPL.

A later sprint will allow the user to enter a stock ticker dynamically.

After single-ticker execution is stable, sequential multi-asset execution will be added.

Concurrency is intentionally out of scope.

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
compatible with the provider limits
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

# Current High-Level Architecture

```text
Twelve Data API
        ↓
API Client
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
Analytical SQL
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
Portfolio documentation
```

---

# Current Repository Principles

The project should continue to add files only when a real responsibility exists.

Do not introduce modules or abstractions simply to make the repository appear more sophisticated.

Current logical responsibilities include:

```text
src/main.py
→ top-level pipeline orchestration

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
→ analytical SQL
```

The exact physical module structure may still evolve when containerization, dynamic ticker execution, or scheduling introduces a genuine new responsibility.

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
provider correction handling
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

## dim_asset

Current business identity includes:

```text
source_name
+ symbol
+ exchange
```

## dim_date

One row per calendar date.

Current date key:

```text
YYYYMMDD
```

## fact_daily_market_price

Required grain:

```text
one row per asset per trading date
```

Candidate/implemented uniqueness:

```text
asset_key
+ date_key
```

---

# Pipeline Run Model

`pipeline_run` represents one pipeline execution.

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

The run table represents durable operational history.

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

The database is the primary state source.

A local file must not become the authoritative watermark.

---

# Full Load Behavior

For an asset with no existing pipeline state:

```text
build full-load extraction plan
→ request historical range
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

Retry behavior is implemented only for transient failures.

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

Other client or configuration failures remain non-retryable.

Application-level response validation remains outside the retry loop.

---

# Exponential Backoff

Current formula:

```python
delay = base_delay * (2 ** (attempt - 1))
```

No sleep occurs after the final attempt.

The purpose of backoff is to avoid repeatedly applying immediate pressure to a temporarily unavailable external provider.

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

Final failures are logged centrally with `logger.exception(...)`.

Secrets must never appear in logs.

---

# No-Data Contract

A valid provider request may produce no market observations.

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
→ no watermark advancement
→ pipeline_run success with zero counters
→ WARNING + INFO observability
```

No-data is not treated as pipeline failure.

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

The pipeline must not silently swallow final failures.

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

That refactor is intentionally deferred.

Do not introduce it unless a later correctness requirement clearly justifies it.

---

# Analytical SQL Scope

The analytical phase is intentionally complete after five meaningful analytical features.

Current implemented analytics:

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

Future user-facing output should reuse these existing features.

---

# Testing Principles

Tests should protect important contracts rather than every implementation detail.

Current coverage already includes major behavior across:

```text
API client
retry behavior
logging behavior
incremental planning
staging upserts
provider corrections
warehouse dimensions
warehouse facts
warehouse orchestration
analytical SQL
```

Mocked API tests should not consume provider credits.

PostgreSQL integration tests may use the project test database.

The next testing phase should begin with a gap analysis rather than assuming every category needs more tests.

---

# Docker Principles

PostgreSQL is already containerized.

The Python application still runs from the host.

The next containerization step should teach:

```text
Dockerfile
application image
build context
environment injection
container networking
service dependencies
startup behavior
```

The target local architecture is:

```text
Docker Compose
├── pipeline application
└── PostgreSQL
```

Do not introduce Kubernetes.

---

# Dynamic Ticker Goal

Before final project completion, the primary user flow should no longer depend on a hard-coded AAPL symbol.

Target interaction:

```text
user enters ticker
→ validate basic input
→ determine existing pipeline state
→ choose full or incremental extraction
→ run the existing pipeline
→ update warehouse
→ execute existing analytics
→ display analytical summary
```

For a new ticker:

```text
no existing state
→ full historical load
```

For an existing ticker:

```text
existing state
→ incremental load
```

User-facing behavior should clearly handle:

```text
invalid ticker
provider no-data
insufficient historical data for some analytics
```

The project should remain a CLI application for this scope.

Do not add a web frontend or GUI.

---

# Multi-Asset Goal

After dynamic single-ticker execution is working correctly, the pipeline may accept multiple tickers.

Example:

```text
AAPL
MSFT
NVDA
```

Execution should remain sequential.

Each asset must preserve independent:

```text
pipeline state
warehouse identity
raw data
analytical history
```

The sprint must define what happens when one asset fails.

Concurrency is intentionally excluded.

---

# Scheduling Goal

The completed project should support automated execution on a defined schedule.

The scheduling phase should teach:

```text
scheduler responsibility
scheduled cadence
timezone behavior
missed executions
manual override
job-level retry versus HTTP retry
```

Use the simplest meaningful scheduler.

Airflow remains optional.

Do not introduce Airflow only because it is a recognizable Data Engineering technology.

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
selected analytical output
```

Avoid creating a large Pandas reporting layer.

The strongest portfolio value should come from demonstrating the engineering architecture and reliability decisions.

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
known limitations
future improvements
```

A reviewer should be able to understand the major design decisions without reading the entire codebase.

---

# Completed Sprint History

## Sprint 1 — Feasibility, API Fundamentals, and Project Definition

Completed.

Verified the external provider and established the project scope.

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

The original plan separated modeling and loading into two sprints.

In the actual project, these responsibilities were completed together.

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

Transaction ownership redesign was deliberately deferred after analysis.

The full project test suite passes after this phase.

---

# Remaining Sprint Plan

## Sprint 16 — Testing Gaps

### Goal

Identify and close important automated-testing gaps without creating unnecessary tests.

### Start With

Perform a testing gap analysis.

Map critical pipeline behavior against existing tests.

Do not begin by writing tests immediately.

### Priority Areas

Likely targets:

```text
top-level main.py orchestration
successful full/incremental completion
no-work path
no-data path
failure path
pipeline-state advancement
important integration boundaries
```

### Explicit Non-Goal

Do not add transaction tests that require the intentionally deferred transaction-ownership redesign.

### Deliverable

Critical pipeline contracts are protected by automated tests without consuming live API credits.

---

## Sprint 17 — Containerize the Pipeline

### Learn

```text
Dockerfile
image
container
build context
environment variables in containers
service networking
service dependencies
startup order
```

### Implement

```text
Python application container
PostgreSQL container
Docker Compose application + database workflow
safe environment injection
clean local startup commands
```

### Deliverable

The complete pipeline can run reproducibly through Docker Compose rather than requiring host Python plus containerized PostgreSQL.

### Non-Goals

```text
Kubernetes
cloud deployment
production orchestration platform
```

---

## Sprint 18 — Dynamic Ticker and User-Facing Analytics

### Goal

Turn the existing pipeline into a small system a user can actively use.

### Learn

```text
CLI input boundaries
input normalization
user-facing error handling
separating orchestration from interaction
reusing pipeline functionality
```

### Implement

Primary flow:

```text
prompt user for stock ticker
→ normalize / validate input
→ build extraction plan for that ticker
→ run pipeline
→ full load if new
→ incremental load if already tracked
→ run existing analytics
→ display useful analytical summary
```

### User-Facing Analytics

Reuse the existing five analytical features:

```text
return since date
moving averages
daily price change
distance from all-time high
rolling volatility
```

### Handle

```text
invalid ticker
no provider data
insufficient history for an analytical calculation
pipeline failure
```

### Deliverable

A user can enter a ticker and receive a correctly loaded warehouse history plus an analytical summary.

### Non-Goals

```text
web application
GUI
new analytical feature expansion
```

---

## Sprint 19 — Multi-Asset Sequential Execution

### Goal

Extend the single-ticker execution model to multiple requested assets.

### Learn

```text
multi-entity orchestration
per-asset state
partial failure policy
sequential execution
run summaries
```

### Implement

Example input:

```text
AAPL
MSFT
NVDA
```

Execution:

```text
AAPL pipeline
→ MSFT pipeline
→ NVDA pipeline
```

Each asset must use its own:

```text
pipeline state
warehouse identity
raw responses
analytics
```

Define explicitly whether one failed asset should:

```text
stop the entire requested batch
```

or:

```text
be recorded as failed while later assets continue
```

This decision must be taught before implementation.

### Deliverable

Several assets can be processed safely in one sequential execution.

### Non-Goal

Concurrency.

---

## Sprint 20 — Scheduling

### Goal

Allow the pipeline to execute automatically.

### Learn

```text
scheduler responsibility
daily cadence
timezone handling
missed runs
manual execution
scheduled execution
job-level retry
HTTP-level retry
```

### Implement

Use the simplest scheduling mechanism that satisfies the project.

Requirements:

```text
defined schedule
visible execution logs
manual override
safe repeated execution
```

### Airflow Decision

Airflow remains optional.

Only introduce it if the existing project develops a real orchestration need that clearly justifies:

```text
DAG management
task dependencies
scheduler metadata
operational UI
```

Do not use Airflow only for portfolio keyword value.

### Deliverable

The pipeline can run automatically on a defined cadence.

---

## Sprint 21 — Portfolio Demonstration

### Goal

Make the engineering result understandable quickly.

### Implement

Create:

```text
architecture diagram
warehouse schema diagram
example successful pipeline-run output
example full-load flow
example incremental flow
selected analytical output
```

Potential demonstrations:

```text
first run for a new ticker
→ historical load

second run for same ticker
→ incremental / overlap behavior

provider correction
→ upsert

temporary HTTP failure
→ retry and recovery
```

Keep the demonstrations concise.

### Non-Goal

Building another full reporting application.

### Deliverable

A reviewer can understand what the system does and why its architecture is meaningful without manually exploring every table.

---

## Sprint 22 — Documentation and Final Polish

### Goal

Finish the repository as a professional portfolio project.

### Review and Implement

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
correction handling
retry policy
logging strategy
testing strategy
dynamic ticker usage
multi-asset behavior
scheduling
limitations
future work
repository cleanliness
```

Perform a clean-environment verification.

Verify:

```text
new setup can start database/application
configuration errors are understandable
tests can be run
pipeline can be demonstrated
documentation matches actual behavior
```

### Deliverable

Professional final repository ready to show as a Data Engineering portfolio project.

---

# Learning Rules

The teaching workflow remains mandatory.

Before a genuinely new concept:

```text
1. Explain what it means.

2. Explain why it exists.

3. Explain where it fits in the architecture.

4. Teach the exact syntax.

5. Show a small unrelated example.

6. Explain common mistakes.

7. Give one focused project task.

8. The user writes the implementation.

9. Review correctness, architecture, business logic, and maintainability.

10. Continue at a good pace.
```

For repetitive implementation work that no longer teaches a meaningful concept, it is acceptable to complete the mechanical work directly when requested.

Do not force the user to manually repeat already-understood boilerplate purely for practice.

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
rush into implementation before teaching a new concept

add tools only because they look impressive

repeat Project 2 patterns unnecessarily

expand analytics only for feature count

introduce concurrency

introduce cloud infrastructure

introduce Kubernetes

introduce a large transaction refactor without a new correctness need

introduce Airflow without justification

hide important business logic inside test fixtures

change architecture without explaining why

log secrets

advance pipeline state before successful processing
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

Staging load
→ PostgreSQL upsert

Warehouse fact
→ upsert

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
→ successful zero-row run

Transaction redesign
→ intentionally deferred

Concurrency
→ out of scope

Dynamic ticker
→ planned before multi-asset execution

Multi-asset execution
→ sequential

Airflow
→ optional, not default

Cloud
→ out of scope

Portfolio emphasis
→ architecture and reliability over chart quantity
```

---

# Decisions Still Open

These should be decided during the relevant sprint rather than guessed now:

```text
exact CLI interaction for ticker input

ticker normalization rules

how invalid provider symbols should be presented to the user

how user-facing analytics choose the requested return start date

whether analytics display directly after every pipeline run or through a separate CLI action

multi-asset batch failure policy

exact scheduling mechanism

scheduling timezone

scheduled asset configuration

job-level retry policy

whether Airflow ever becomes justified

exact committed portfolio outputs

final README structure
```

---

# Current Definition of Done

The project is complete when:

```text
a new user can configure the project safely

PostgreSQL and the application can run reproducibly

a ticker can be entered dynamically

a new ticker receives an initial historical load

a known ticker receives an incremental load

repeated runs do not create duplicate business observations

provider corrections can update stored observations

raw responses are preserved

pipeline state advances only after success

transient HTTP/network failures are retried safely

final failures are visible and recorded

warehouse tables remain queryable and correct

existing analytics can be shown to the user

multiple assets can run sequentially

the pipeline can run on a schedule

critical behavior is protected by tests

secrets are excluded from Git and logs

architecture and schema diagrams exist

README explains setup and design decisions

the repository can be demonstrated from a clean setup
```

---

# Next Session

Begin:

```text
Sprint 16 — Testing Gaps
```

First session order:

```text
1. Inspect all existing tests.

2. Map critical production behavior against test coverage.

3. Identify missing correctness guarantees.

4. Rank gaps by importance.

5. Select only the tests worth implementing.

6. Begin with the highest-value missing orchestration test.
```

Do not begin with:

```text
transaction ownership redesign
dynamic ticker implementation
multi-asset execution
scheduling
cloud deployment
new analytics
```

until Sprint 16 is deliberately completed.
