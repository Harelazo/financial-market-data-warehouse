# DAILY_REPORT.md

## Project

Project 3 — Financial Market Data Warehouse

## Last Updated

2026-08-17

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
* Sprint 19 — Multi-Asset Sequential Execution
* Sprint 20 — Simple Scheduling
* Sprint 21 — CI/CD with GitHub Actions
* Sprint 22 — Portfolio Demonstration

Next and final sprint:

**Sprint 23 — Documentation & Final Polish**

After Sprint 23, Project 3 should be considered complete.

---

# Current System

The project is an end-to-end financial market data pipeline:

```text
Twelve Data API
→ raw response preservation
→ transformation
→ validation
→ PostgreSQL staging
→ incremental upserts
→ dimensional warehouse
→ pipeline state
→ pipeline run history
→ analytical SQL
→ user-facing CLI analytics
```

Current configuration:

```text
source_name = twelve_data
interval = 1day
full_load_start_date = 2021-01-01
overlap_days = 3
symbols = selected dynamically
```

The system supports one or multiple tickers per CLI execution.

Ticker processing remains intentionally sequential.

---

# Pipeline Orchestration

The reusable single-ticker orchestration boundary remains:

```python
run_pipeline(symbol)
```

Each ticker independently performs:

```text
database initialization
→ ticker-specific state lookup
→ extraction planning
→ API extraction
→ raw storage
→ transformation
→ validation
→ staging load
→ warehouse load
→ watermark calculation
→ pipeline-state saving
→ pipeline-run completion
```

Multi-asset orchestration remains outside `run_pipeline(symbol)`.

Conceptually:

```text
CLI
→ normalize symbols
→ remove duplicates
→ for each symbol:
    → run_pipeline(symbol)
    → exchange lookup
    → analytics
    → user-facing output
```

---

# Dynamic and Multi-Asset Execution

Example:

```bash
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Docker:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Ticker normalization:

```text
strip whitespace
→ uppercase
→ remove duplicates while preserving order
```

Processing remains intentionally sequential.

Not implemented:

```text
threading
multiprocessing
async
parallel API calls
concurrent ticker processing
```

---

# Independent State and Incremental Loading

Pipeline state grain:

```text
source_name
+ symbol
+ interval
```

Therefore every ticker has independent progress.

```text
new ticker
→ full load

existing ticker
→ incremental load
```

Current overlap:

```text
overlap_days = 3
```

The overlap intentionally allows recent data to be fetched again so provider corrections can update existing historical rows through idempotent upserts.

Important invariant:

```text
historical rows may be corrected
but
pipeline watermark must never move backwards
```

---

# Historical Recovery

If a ticker already has recent pipeline state but older history is incomplete, incremental execution does not automatically reconstruct the missing history.

Current safe recovery:

```text
delete only that ticker's pipeline_state row
→ preserve existing data
→ rerun ticker
→ full load starts from 2021-01-01
→ idempotent upserts merge observations
→ save new state
```

Deleting the entire database is unnecessary.

---

# Warehouse

Implemented:

* `dim_exchange`
* `dim_asset`
* `dim_date`
* `fact_daily_market_price`

Fact grain:

```text
one row per asset per trading date
```

Warehouse loading remains idempotent.

---

# Pipeline Run History

`pipeline_run` represents one ticker execution.

For:

```text
AAPL MSFT NVDA
```

the system intentionally creates:

```text
run → AAPL
run → MSFT
run → NVDA
```

No batch parent/child run model was introduced.

---

# Analytics

Implemented analytics:

1. `get_return_since_date(...)`
2. `get_moving_average_info(...)`
3. `get_daily_price_change(...)`
4. `get_distance_from_all_time_high(...)`
5. `get_rolling_volatility_info(...)`

Unified through:

```python
@dataclass
class MarketAnalytics:
    ...
```

and:

```python
get_market_analytics(...)
```

No additional analytics are planned merely to increase feature count.

`--start-date` controls the return-since analytics calculation.

It does not change the ETL full-load start date.

---

# Reliability

Implemented reliability behavior includes:

```text
HTTP/network retries
exponential backoff
structured logging
pipeline run success/failure tracking
no-data handling
idempotent staging loads
idempotent warehouse loads
safe reruns
independent ticker state
watermark protection
overlap-based provider correction handling
```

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

No transaction ownership redesign was introduced.

---

# Multi-Asset Failure Behavior

A handled ticker failure does not stop later tickers.

Example:

```text
AAPL
→ success

INVALIDTICKER
→ failure

MSFT
→ still executes
```

After all tickers finish:

```text
all successful
→ process exit code 0

one or more handled failures
→ process exit code 1
```

This allows external automation to correctly detect partial failure without sacrificing ticker-level isolation.

---

# Sprint 20 — Simple Scheduling

Scheduling architecture:

```text
macOS launchd
→ scripts/run_scheduled_pipeline.sh
→ Docker Compose
→ existing CLI
→ sequential tickers
→ PostgreSQL / raw storage / analytics
```

Scheduling remains outside Python business logic.

Added:

```text
scripts/run_scheduled_pipeline.sh
```

Scheduling configuration is read from `.env`, for example:

```env
SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

The wrapper also implements local overlap protection through:

```text
/tmp/financial_market_data_warehouse.lock
```

A second scheduled wrapper invocation skips execution if another scheduled wrapper run is already active.

No scheduler-level retry was added because transient API retries already exist inside the application.

---

# launchd Verification

A machine-local macOS LaunchAgent was tested end-to-end.

Verified:

```text
launchd
→ scheduled wrapper
→ Docker Compose
→ pipeline
→ successful execution
```

Observed:

```text
runs > 0
last exit code = 0
```

The automatic schedule was intentionally disabled after verification because there is currently no need for the laptop to fetch market data every day.

Current status:

```text
scheduling capability = implemented
scheduling capability = tested
automatic daily execution = disabled
```

The local `.plist` is machine-specific and remains outside the repository.

Portable scheduling setup is intentionally deferred to Sprint 23.

---

# Runtime Files and Git Ignore

Relevant `.gitignore` entries include:

```gitignore
.venv/
.env
__pycache__/
*.pyc
.pytest_cache/
.DS_Store

data/raw/*
!data/raw/.gitkeep

logs/

*.tmp
```

Therefore the repository does not contain:

```text
real .env
API secrets
runtime logs
raw API responses
Python cache
pytest cache
```

---

# Sprint 21 — CI/CD with GitHub Actions

Sprint 21 is complete.

A GitHub Actions workflow was added:

```text
.github/workflows/tests.yml
```

Triggers:

```text
push
pull_request
```

CI architecture:

```text
git push / pull request
→ GitHub Actions
→ Ubuntu runner
→ PostgreSQL 18 service
→ checkout repository
→ Python 3.14
→ install requirements.txt
→ configure test environment
→ pytest
→ PASS / FAIL
```

---

# CI Environment

The CI environment does not use the local `.env`.

GitHub Actions provides test-only environment variables directly.

PostgreSQL configuration uses a disposable test database:

```text
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=financial_market_test_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=test/local CI value
```

A dummy Twelve Data key is provided only because configuration validation requires the environment variable to exist.

The CI does not use the real Twelve Data API key.

---

# External API Isolation in CI

The test suite does not depend on live Twelve Data availability.

API tests mock external HTTP behavior.

Therefore CI does not depend on:

```text
real Twelve Data requests
network availability to the provider
API rate limits
API quota
production API credentials
```

No production secret is required for the current CI workflow.

---

# PostgreSQL in CI

A real PostgreSQL service is required because a significant part of the test suite performs actual database/integration testing.

The CI uses:

```text
PostgreSQL 18 service container
```

Docker Compose itself is intentionally not used inside CI.

The GitHub runner executes Python directly while PostgreSQL runs as a service dependency.

This keeps the CI minimal and avoids unnecessary nested orchestration.

---

# CI Verification

The workflow was verified end-to-end.

Initial healthy code:

```text
51 tests passed
→ GitHub Actions PASS
```

A deliberate failing assertion was then temporarily introduced:

```python
assert False
```

Result:

```text
50 passed
1 failed
pytest exit code 1
→ GitHub Actions FAIL
```

The temporary failure was removed and the workflow returned to:

```text
51 passed
→ GitHub Actions PASS
```

This verifies both sides of the CI contract:

```text
valid code
→ green workflow

regression / failing test
→ red workflow
```

Sprint 21 intentionally did not add:

```text
deployment
Docker registry publishing
cloud hosting
AWS
Kubernetes
coverage service
matrix testing
GitHub scheduling
broad DevOps tooling
```

The project remains zero-cost.

---

# Clean Clone / Portability Verification

After completing CI, the project was tested from a fresh GitHub clone to verify that it does not accidentally depend on the existing local project environment.

The fresh clone successfully ran through the Docker-based execution path.

High-level setup tested:

```text
clone repository from GitHub
→ enter project directory
→ create local .env from .env.example
→ provide required local configuration/secrets
→ start Docker
→ start PostgreSQL
→ run pipeline through Docker Compose
```

Example execution:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT --start-date 2025-01-01
```

The fresh clone successfully built the pipeline image, started PostgreSQL, connected to the database, and executed the pipeline.

This confirms that the repository is portable when the required external prerequisites and local environment configuration are supplied.

---

# Local Docker Port Collision Learned During Portability Test

The old project copy and the fresh clone both define PostgreSQL on host port:

```text
5432
```

Therefore both database containers cannot be active on that port simultaneously.

Observed Docker error:

```text
Bind for 0.0.0.0:5432 failed:
port is already allocated
```

This is not a pipeline bug.

It occurs when two independent Compose projects try to expose PostgreSQL on the same host port.

When switching between local copies:

```text
stop database container of current copy
→ enter the other project directory
→ start that project's database
→ run that project's pipeline
```

This behavior should be mentioned where useful in final local setup/troubleshooting documentation.

---

# Sprint 22 — Portfolio Demonstration

Sprint 22 is complete.

The goal of this sprint was not to add new business functionality.

The goal was to preserve a clear explanation and demonstration path for the project so it can be revisited later for interviews or portfolio review without having to rediscover the architecture from the source code.

The sprint intentionally focused on:

```text
project understanding
→ architecture reference
→ demonstration flow
→ reproducible commands
→ database inspection queries
→ interview-ready visual diagrams
```

No unnecessary feature was added for presentation purposes.

---

# Sprint 22 Deliverable — Project Walkthrough

Added:

```text
docs/PROJECT_WALKTHROUGH.md
```

Purpose:

```text
quickly recover the mental model of the project
```

The document is intended to be opened in the future before an interview or project review.

It records the important architecture and design decisions, including:

```text
problem solved by the project
end-to-end data flow
single-ticker orchestration boundary
full vs incremental loading
pipeline state
watermark behavior
3-day overlap
provider corrections
idempotent upserts
raw response preservation
validation
staging vs warehouse
dimensions and fact grain
pipeline run history
multi-ticker execution
failure isolation
analytics
retries
logging
observability
Docker
scheduling
GitHub Actions CI
architectural trade-offs
intentional non-goals
```

The walkthrough is not intended to be a memorized interview script.

It is a long-term reference document for quickly rebuilding context.

---

# Sprint 22 Deliverable — Demo Guide

Added:

```text
docs/DEMO_GUIDE.md
```

The guide is written from the perspective of demonstrating the repository from a fresh machine.

Primary scenario:

```text
GitHub repository
→ clone
→ configure .env
→ start Docker
→ start PostgreSQL
→ run ticker
→ run ticker again
→ demonstrate incremental behavior
→ inspect pipeline state
→ inspect run history
→ inspect warehouse
→ run multiple tickers
→ show CI
```

The guide includes complete commands rather than relying on knowledge from development conversations.

---

# Demo Environment Philosophy

For demonstration on another computer, the preferred path is Docker-based.

The demo does not assume that the interviewer machine already has:

```text
local Python environment
local PostgreSQL installation
project virtual environment
```

Primary external prerequisites are:

```text
Git
Docker
Internet connection
Twelve Data API key
```

The project runtime itself is executed through Docker Compose.

---

# Demo Commands Prepared

Fresh environment setup:

```bash
cp .env.example .env
```

Start PostgreSQL:

```bash
docker compose up -d database
```

Check containers:

```bash
docker compose ps
```

First ticker execution:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

Repeat execution to demonstrate incremental loading:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

Multi-ticker execution:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Open PostgreSQL:

```bash
docker compose exec database \
  sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

Stop containers while preserving the PostgreSQL volume:

```bash
docker compose down
```

Complete local database reset, only when explicitly intended:

```bash
docker compose down -v
```

---

# Demo Database Queries Prepared

## Pipeline State

```sql
SELECT
    source_name,
    symbol,
    interval,
    last_successful_date,
    last_successful_run_id,
    updated_at
FROM market_data.pipeline_state
ORDER BY symbol;
```

Purpose:

```text
demonstrate persistent per-ticker watermark state
```

---

## Pipeline Run History

```sql
SELECT
    run_id,
    requested_assets,
    run_type,
    status,
    rows_extracted,
    rows_inserted,
    rows_updated,
    rows_rejected,
    started_at,
    finished_at,
    error_message
FROM market_data.pipeline_run
ORDER BY run_id DESC
LIMIT 10;
```

Purpose:

```text
demonstrate operational run history and observability
```

---

## Staging Data

```sql
SELECT
    symbol,
    price_date,
    open_price,
    high_price,
    low_price,
    close_price,
    volume
FROM market_data.daily_prices
WHERE symbol = 'AAPL'
ORDER BY price_date DESC
LIMIT 10;
```

Purpose:

```text
demonstrate provider-oriented staging data
```

---

## Stored Data Coverage

```sql
SELECT
    symbol,
    COUNT(*) AS stored_rows,
    MIN(price_date) AS first_date,
    MAX(price_date) AS latest_date
FROM market_data.daily_prices
GROUP BY symbol
ORDER BY symbol;
```

Purpose:

```text
show stored historical range per ticker
```

---

## Warehouse Query

```sql
SELECT
    a.symbol,
    e.exchange_name,
    d.full_date,
    f.open_price,
    f.high_price,
    f.low_price,
    f.close_price,
    f.volume
FROM market_data.fact_daily_market_price AS f
JOIN market_data.dim_asset AS a
    ON f.asset_key = a.asset_key
JOIN market_data.dim_exchange AS e
    ON a.exchange_key = e.exchange_key
JOIN market_data.dim_date AS d
    ON f.date_key = d.date_key
ORDER BY d.full_date DESC, a.symbol
LIMIT 20;
```

Purpose:

```text
demonstrate the dimensional warehouse through joined analytical data
```

---

# Recommended Demo Story

The prepared demonstration intentionally focuses on the strongest engineering concepts.

Suggested sequence:

```text
1. show repository structure
2. show architecture diagram
3. start PostgreSQL
4. run AAPL
5. show CLI analytics
6. run AAPL again
7. explain full vs incremental
8. show pipeline_state
9. show pipeline_run
10. show warehouse query
11. run multiple tickers
12. explain failure isolation and reliability
13. show GitHub Actions workflow and green CI run
```

Target demo duration:

```text
approximately 5–10 minutes
```

The demonstration should not attempt to show every implementation detail.

---

# What Should Not Be Demonstrated Live

The demo guide explicitly avoids wasting interview time on:

```text
every Python file
every SQL query
all tests individually
large raw JSON files
.env secrets
forcing Twelve Data failures
forcing retries live
launchd setup
fake demo data
deliberate CI failures
unrelated Docker internals
```

Retry and failure behavior should be explained from the implementation and automated tests rather than depending on unpredictable live external failures.

---

# Sprint 22 Architecture Diagram

Added:

```text
docs/diagrams/architecture.png
```

The architecture diagram was intentionally kept simple.

Main visual flow:

```text
Twelve Data API
→ Raw JSON Storage
→ Transform & Validate
→ PostgreSQL Staging
→ Dimensional Warehouse
→ SQL Analytics
```

Supporting state:

```text
Pipeline State
→ Per-Ticker Watermark
→ Full / Incremental
→ 3-Day Overlap for Provider Corrections
```

Pipeline state visually influences:

```text
Extraction Planning
```

rather than incorrectly appearing as market data sent into the provider API.

Supporting runtime capabilities are shown only as small secondary labels:

```text
Docker Compose
Optional launchd Scheduling
GitHub Actions CI
```

The diagram intentionally does not attempt to visualize:

```text
all retry internals
all logging behavior
full CI internals
full scheduler internals
all multi-ticker behavior
all operational tables
```

Those details remain in the documentation.

---

# Sprint 22 Warehouse Schema Diagram

Added:

```text
docs/diagrams/warehouse-schema.png
```

The image shows only the dimensional warehouse.

Tables:

```text
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

Relationships:

```text
dim_exchange
1 → many
dim_asset
```

```text
dim_asset
1 → many
fact_daily_market_price
```

```text
dim_date
1 → many
fact_daily_market_price
```

The diagram also explicitly records the fact grain:

```text
One Asset + One Trading Date
```

and:

```text
Daily OHLCV measurements
```

The fact table is visually central.

No operational, infrastructure, API, CI, or scheduling components were included in the warehouse diagram.

---

# Sprint 22 Portfolio Artifacts

Sprint 22 now provides four primary artifacts:

```text
docs/
├── PROJECT_WALKTHROUGH.md
├── DEMO_GUIDE.md
└── diagrams/
    ├── architecture.png
    └── warehouse-schema.png
```

Their roles are intentionally different.

`PROJECT_WALKTHROUGH.md`:

```text
remember and understand the system
```

`DEMO_GUIDE.md`:

```text
know exactly how to demonstrate it
```

`architecture.png`:

```text
understand the complete data flow at a glance
```

`warehouse-schema.png`:

```text
understand the dimensional model at a glance
```

---

# Sprint 22 Definition of Done

Sprint 22 is considered complete because:

```text
✓ project architecture is documented for future recall

✓ full vs incremental loading is documented

✓ pipeline state and watermark behavior are documented

✓ 3-day overlap and provider correction handling are documented

✓ staging vs warehouse is documented

✓ dimensional model and fact grain are documented

✓ retries, logging, and observability are documented

✓ multi-ticker sequential execution is documented

✓ failure isolation is documented

✓ Docker execution is documented

✓ scheduling architecture is documented

✓ GitHub Actions CI is documented

✓ reproducible live-demo commands are prepared

✓ useful database inspection queries are prepared

✓ analytics output has a defined place in the demonstration

✓ architecture diagram exists

✓ warehouse schema diagram exists

✓ no unnecessary feature was added purely for the demo
```

No additional implementation work is required for Sprint 22.

---

# Documentation Requirement for Sprint 23

The final documentation sprint must now build on the portability work and Sprint 22 artifacts.

When the project is finished, the repository must contain a clear onboarding path for someone who discovers the project on GitHub and wants to run it themselves.

The instructions must be available in:

```text
English
+
Hebrew
```

They should explain the process step-by-step from a fresh repository clone.

At minimum, the documentation should explain:

```text
required prerequisites
→ cloning the repository
→ entering the project directory
→ creating .env from .env.example
→ which environment variables must be supplied
→ where to obtain/provide the Twelve Data API key
→ starting Docker Desktop / Docker
→ starting PostgreSQL
→ building the pipeline image
→ running one ticker
→ running multiple tickers
→ using --start-date
→ understanding generated data/log locations
→ stopping the environment
→ starting it again later
→ basic troubleshooting
```

The final documentation should make it possible for a technically capable person to go from:

```text
"I found this repository on GitHub"
```

to:

```text
"The pipeline is running successfully on my machine"
```

without relying on knowledge from the development conversations.

---

# Sprint 23 — Documentation & Final Polish

Sprint 23 is now the next and final sprint.

The goal is not to add new architecture.

The goal is to make the completed system easy to understand, run, review, and maintain from the repository alone.

Expected work includes:

```text
final README
project overview
architecture diagram integration
warehouse schema diagram integration
architecture explanation
features summary
project structure
technology stack
environment configuration
fresh-machine setup
Docker instructions
manual execution
single-ticker execution
multi-ticker execution
--start-date explanation
generated raw data locations
database usage
analytics usage
testing instructions
GitHub Actions explanation
scheduling documentation
portable launchd template
scheduler enable / disable / run-now
stopping and restarting the project
cleanup instructions
troubleshooting
repository cleanup
final portfolio polish
```

---

# Portable Scheduling Requirement for Sprint 23

Current scheduling capability has already been implemented and tested.

Sprint 23 should make the setup portable.

The repository should include a reusable example such as:

```text
scripts/com.financialmarket.pipeline.plist.example
```

or another clean portable approach.

Final scheduling documentation should explain:

```text
copy/edit template
→ configure project path
→ configure launchd
→ enable scheduled execution
→ verify status
→ run manually if needed
→ disable scheduled execution
```

Relevant launchd operations should be documented with complete commands.

Scheduling remains optional.

The project should still work normally without installing a scheduler.

---

# Bilingual Setup Requirement

The final repository must contain a clearly discoverable setup guide in both:

```text
English
Hebrew
```

The guide must be independent.

It cannot rely on:

```text
ChatGPT conversation history
local machine assumptions
developer memory
undocumented steps
```

A reader should be able to reproduce the project from GitHub using only the repository documentation.

---

# Final Cleanup Areas

Sprint 23 should include a final repository inspection for small presentation/documentation issues.

Known examples already identified include:

```text
minor scheduler-script cleanup
stale or misleading comments
README completeness
portable launchd setup
final project structure documentation
final GitHub presentation
```

These should be treated as polish.

They should not trigger unnecessary architectural refactoring.

---

# Testing Status

Current automated suite:

```text
51 tests
```

Coverage includes:

```text
API behavior
retries
logging
incremental planning
staging
provider corrections
warehouse dimensions
warehouse facts
pipeline orchestration
analytical SQL
pipeline-state safety
dynamic ticker behavior
multi-asset behavior
failure isolation
automation exit-code behavior
```

Tests pass locally and through GitHub Actions.

---

# Key Architectural Decisions

Decisions that should not be reopened without a clear reason:

1. `run_pipeline(symbol)` remains the single-ticker orchestration boundary.
2. Multi-asset processing remains sequential.
3. Duplicate requested tickers run only once per invocation.
4. Every ticker maintains independent pipeline state.
5. Every ticker receives an independent `pipeline_run`.
6. Historical provider corrections may update existing rows.
7. `overlap_days = 3` remains.
8. Pipeline watermark must never move backwards.
9. Analytics remain limited to the five meaningful current features.
10. Docker does not change business logic.
11. Scheduling remains outside Python business logic.
12. Scheduling uses the existing Docker/CLI execution path.
13. No job-level retry is currently required.
14. Overlapping scheduled wrapper runs are skipped.
15. The local automatic schedule is intentionally disabled.
16. Airflow is not justified by the current workload.
17. CI validates tests only; it does not deploy the application.
18. PostgreSQL runs as a service container in CI.
19. CI does not depend on live Twelve Data.
20. The project must remain zero-cost.
21. Final documentation must include a clear bilingual GitHub-to-running-project setup guide.
22. Sprint 22 portfolio work remains documentation/presentation only; no artificial demo features should be introduced.
23. Architecture diagrams should remain simple and focused rather than attempting to visualize every capability.

---

# Intentional Non-Goals

Still intentionally not implemented:

```text
concurrency
threading
multiprocessing
async
parallel ticker processing
parallel API calls
transaction ownership refactor
batch parent/child run hierarchy
Kubernetes
web application
frontend
Airflow
paid cloud infrastructure
AWS
S3
EC2
RDS
paid GCP/Azure deployment
```

---

# Current Portfolio Readiness

After Sprint 22, the repository now has a prepared explanation layer in addition to the working implementation.

Current portfolio support:

```text
working pipeline
+
automated tests
+
CI
+
Docker portability
+
scheduling capability
+
project walkthrough
+
demo guide
+
architecture diagram
+
warehouse schema diagram
```

The main remaining gap is final repository documentation and polish.

That is the purpose of Sprint 23.

---

# Next Sprint

## Sprint 23 — Documentation & Final Polish

This is the final sprint.

Primary goal:

```text
turn the completed technical project
into a self-contained, polished GitHub repository
that another person can understand and run
without external context
```

After Sprint 23, Project 3 should be considered complete.
