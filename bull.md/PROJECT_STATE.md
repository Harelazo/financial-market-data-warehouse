# PROJECT_STATE.md

## Project

Project 3 — Financial Market Data Warehouse

## Last Updated

2026-08-17

---

# Current Status

Completed through:

**Sprint 22 — Portfolio Demonstration**

Next and final sprint:

**Sprint 23 — Documentation & Final Polish**

After Sprint 23, Project 3 should be considered complete.

---

# System Overview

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
→ CLI analytics
```

Current supported usage:

```text
single ticker
multiple tickers
dynamic ticker input
full load for new tickers
incremental load for existing tickers
historical overlap corrections
user-facing analytics
Docker-based execution
local scheduling capability
GitHub Actions CI
portfolio walkthrough
prepared demonstration guide
architecture diagrams
```

The technical implementation is effectively complete.

The remaining work is final documentation, portability instructions, repository cleanup, and presentation polish.

---

# Core Pipeline Boundary

The reusable orchestration boundary remains:

```python
run_pipeline(symbol)
```

It is intentionally responsible for exactly one ticker.

Conceptually:

```text
run_pipeline(symbol)
→ database check / initialization
→ ticker-specific state lookup
→ extraction planning
→ pipeline run start
→ API extraction
→ raw storage
→ transformation
→ validation
→ staging load
→ warehouse load
→ latest stored date lookup
→ state update
→ pipeline run completion
```

Multi-ticker orchestration remains outside this function.

This boundary should not be expanded into a batch parent/child architecture without a clear future requirement.

---

# CLI

CLI is implemented with `argparse`.

Supports:

```text
one ticker
multiple tickers
--start-date
```

Example:

```bash
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Docker example:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Important:

```text
--start-date
```

controls the user-facing return-since analytics date.

It does not redefine the ETL full-load start date.

---

# Multi-Ticker Execution

Symbols are normalized through:

```text
strip()
→ upper()
→ duplicate removal
→ original order preserved
```

Example input:

```text
aapl
AAPL
" aapl "
MSFT
MSFT
NVDA
```

Effective execution:

```text
AAPL
MSFT
NVDA
```

Each ticker executes once.

Execution remains intentionally sequential:

```text
AAPL
→ MSFT
→ NVDA
```

No concurrency is implemented or currently planned.

Not implemented:

```text
threading
multiprocessing
async
parallel API calls
parallel ticker execution
```

Sequential execution remains appropriate for the current workload and external API constraints.

---

# Ticker State

Pipeline state grain:

```text
source_name
+ symbol
+ interval
```

Each ticker progresses independently.

Behavior:

```text
new ticker
→ full load

existing ticker
→ incremental load
```

Current:

```text
overlap_days = 3
```

The overlap is intentional and supports recent historical provider corrections.

Important invariant:

```text
historical rows may be corrected
but
pipeline watermark must never move backwards
```

---

# Full Load

For a ticker with no existing pipeline state:

```text
state lookup
→ no previous state
→ full extraction plan
```

Current full-load start date:

```text
2021-01-01
```

This is part of ETL planning.

It is independent from CLI analytics:

```text
--start-date
```

---

# Incremental Load

For a ticker with existing state:

```text
read last_successful_date
→ subtract overlap_days
→ build incremental extraction plan
→ retrieve recent observations again
→ idempotent upsert
→ calculate latest stored market date
→ save state safely
```

Current overlap:

```text
3 days
```

This allows recently corrected provider observations to be retrieved again.

---

# Provider Corrections

The pipeline intentionally permits updates to previously stored historical observations.

Conceptually:

```text
same business-key observation arrives again
+
same values
→ safe rerun / no harmful duplicate
```

```text
same business-key observation arrives again
+
provider values changed
→ update existing record
```

This behavior is required because financial data providers may revise recent observations.

The 3-day overlap and database upserts work together to support this.

---

# Historical Recovery

If a ticker has incomplete old history but already has a recent watermark, the safe recovery path is:

```text
remove only that ticker's pipeline_state row
→ keep existing stored data
→ rerun ticker
→ full extraction starts from 2021-01-01
→ idempotent upserts merge existing/new observations
→ state is recreated
```

Deleting the entire database is not required.

---

# Raw Data Layer

Successful Twelve Data responses are preserved before transformation.

Runtime location:

```text
data/raw/YYYY/MM/DD/
```

The raw layer provides:

```text
traceability
original provider response preservation
replayability
separation between extraction and transformation
```

Runtime raw API responses are intentionally excluded from Git.

The repository preserves only the required directory structure.

---

# Transformation and Validation

API responses are transformed into normalized internal records before loading.

Validation covers important market-data correctness rules, including:

```text
negative prices
negative volume
OHLC relationships
future dates
duplicates
```

Invalid data should not silently enter the database.

---

# PostgreSQL Staging

Primary staging table:

```text
market_data.daily_prices
```

Purpose:

```text
provider-oriented normalized market records
+
safe idempotent persistence
+
provider correction support
```

Staging remains intentionally separate from the analytical warehouse.

---

# Database and Warehouse

PostgreSQL is the operational database.

Warehouse model:

```text
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

Fact grain:

```text
one asset
+
one trading date
```

The fact table contains daily OHLCV measurements.

Warehouse loading is idempotent.

Existing facts may be updated when corrected provider observations are reprocessed.

---

# Warehouse Relationships

Current dimensional relationships:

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

Conceptually:

```text
dim_exchange
     |
     v
dim_asset --------\
                   \
                    fact_daily_market_price
                   /
dim_date ----------/
```

---

# Pipeline Run History

Every ticker execution receives its own pipeline run.

For:

```text
AAPL MSFT NVDA
```

the intended model is:

```text
pipeline_run → AAPL
pipeline_run → MSFT
pipeline_run → NVDA
```

No parent batch run exists.

A run records operational information including:

```text
run type
status
rows extracted
rows inserted
rows updated
rows rejected
timestamps
failure message where applicable
```

This provides persistent observability in addition to logs.

---

# Failure Isolation

A handled failure in one ticker does not stop later tickers.

Example:

```text
AAPL
→ success

INVALID
→ handled failure

MSFT
→ still runs
```

Final process behavior:

```text
all tickers successful
→ exit code 0

one or more handled ticker failures
→ exit code 1
```

This preserves ticker-level isolation while allowing external automation to detect partial failure.

---

# Analytics

Current analytics are intentionally limited to five meaningful features:

1. Return since selected date
2. Moving average information
3. Daily price change
4. Distance from all-time high
5. Rolling volatility

Implemented functions:

```text
get_return_since_date(...)
get_moving_average_info(...)
get_daily_price_change(...)
get_distance_from_all_time_high(...)
get_rolling_volatility_info(...)
```

Unified result object:

```python
MarketAnalytics
```

Unified function:

```python
get_market_analytics(...)
```

No extra analytics should be added only to increase feature count.

---

# User-Facing Analytics Output

After a successful ticker pipeline execution, the CLI presents readable analytics output.

The output can include:

```text
Daily Change
Return Since Date
Moving Averages
Distance from All-Time High
20-Day Volatility
```

This is intentionally sufficient for demonstration.

No dashboard or frontend is required.

---

# Reliability

Implemented:

```text
retry handling
exponential backoff
structured logging
success observability
failure observability
no-data handling
idempotent reruns
pipeline-run tracking
watermark safety
provider-correction overlap
```

Retryable conditions include:

```text
Timeout
ConnectionError
HTTP 429
HTTP 500
HTTP 502
HTTP 503
HTTP 504
```

Transient failures receive retries with exponential backoff.

Non-transient errors are not blindly retried.

---

# Logging and Observability

Logs cover major stages such as:

```text
database health check
database initialization
extraction
raw response storage
transformation
validation
staging load
pipeline completion
no-data result
failure
```

Operational visibility exists through both:

```text
application logs
+
market_data.pipeline_run
```

Persistent ingestion position is separately maintained through:

```text
market_data.pipeline_state
```

---

# Transaction Ownership Decision

A transaction ownership redesign was considered and intentionally rejected.

Reason:

```text
current behavior is correct
+
project scope does not justify broader refactor risk
```

Do not reopen this without a concrete problem.

---

# Docker

The project is containerized.

Docker Compose services:

```text
pipeline
database
```

Current versions used by the project:

```text
Python 3.14
PostgreSQL 18
```

Typical execution:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT --start-date 2025-01-01
```

Docker provides runtime portability.

It does not change pipeline business logic.

---

# Docker Database

Start PostgreSQL:

```bash
docker compose up -d database
```

Check status:

```bash
docker compose ps
```

Stop project containers while preserving PostgreSQL data:

```bash
docker compose down
```

Complete local reset, including the PostgreSQL volume:

```bash
docker compose down -v
```

The reset command should only be used intentionally.

---

# Clean Clone Verification

The project was tested from a fresh GitHub clone.

Verified path:

```text
git clone
→ enter project
→ create .env from .env.example
→ provide required local values
→ start Docker
→ start PostgreSQL
→ build/run pipeline
```

The fresh clone successfully executed through Docker.

This confirms that the repository is portable when its documented prerequisites and environment values are supplied.

---

# Local Docker Port Note

Multiple local copies of the repository may both expose PostgreSQL on:

```text
5432
```

Therefore two database containers cannot bind the same host port simultaneously.

Observed class of error:

```text
port is already allocated
```

When switching between copies:

```text
stop database from active copy
→ switch directory
→ start database in other copy
→ run project
```

Alternative:

Change local:

```env
POSTGRES_PORT=5432
```

to an unused host port such as:

```env
POSTGRES_PORT=5433
```

when appropriate.

This must be included in final troubleshooting documentation.

---

# Scheduling

Sprint 20 implemented local macOS scheduling capability.

Architecture:

```text
macOS launchd
→ scripts/run_scheduled_pipeline.sh
→ Docker Compose
→ existing CLI
→ pipeline
```

Scheduling remains outside Python business logic.

The wrapper reuses the existing execution path rather than introducing a separate pipeline implementation.

---

# Scheduling Configuration

Scheduling configuration is stored in `.env`.

Example:

```env
SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

The scheduled wrapper ultimately executes the same Docker/CLI flow used manually.

---

# Scheduling Overlap Protection

The wrapper includes local overlap protection using:

```text
/tmp/financial_market_data_warehouse.lock
```

Behavior:

```text
scheduled wrapper already active
→ second scheduled invocation skips
```

No scheduler-level retry was added.

Application-level retry behavior remains responsible for transient API failures.

---

# Scheduling Status

The LaunchAgent was tested end-to-end.

Verified:

```text
launchd
→ scheduled shell wrapper
→ Docker Compose
→ existing pipeline
→ successful execution
```

Observed:

```text
runs > 0
last exit code = 0
```

Current status:

```text
scheduling capability = implemented
scheduling capability = tested
automatic daily execution = intentionally disabled
```

There is currently no requirement for the development laptop to fetch market data every day.

---

# Portable Scheduling Status

The machine-specific local LaunchAgent configuration is not intended to be committed directly.

Sprint 23 must add a reusable portable configuration approach, expected to include something such as:

```text
scripts/com.financialmarket.pipeline.plist.example
```

The final documentation must explain:

```text
copy template
→ edit project path
→ install LaunchAgent
→ enable
→ verify
→ run manually
→ disable
```

with complete commands.

---

# Git Ignore / Runtime Files

The repository intentionally excludes:

```text
.venv/
.env
Python cache
pytest cache
macOS metadata
runtime logs
raw API responses
temporary files
```

Raw data rule:

```text
data/raw/*
!data/raw/.gitkeep
```

Secrets and runtime-generated data should not be committed.

---

# Testing

Current suite:

```text
51 tests
```

Coverage includes:

```text
API client behavior
retry behavior
logging
incremental planning
database upserts
provider corrections
warehouse dimensions
warehouse facts
analytical SQL
pipeline state safety
main orchestration
dynamic ticker behavior
multi-ticker behavior
failure isolation
process exit behavior
```

Database integration tests use PostgreSQL.

All tests currently pass.

---

# Sprint 21 — GitHub Actions CI

Sprint 21 is complete.

Workflow:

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
GitHub Actions
→ Ubuntu runner
→ PostgreSQL 18 service
→ checkout repository
→ Python 3.14
→ install requirements.txt
→ configure test environment
→ pytest
→ PASS / FAIL
```

Docker Compose is intentionally not used inside CI.

Python runs directly on the GitHub runner.

PostgreSQL runs as a service container.

---

# CI Environment

The workflow uses test-only environment variables directly.

It does not use the local `.env`.

Test database:

```text
financial_market_test_db
```

The real Twelve Data API key is not required.

A dummy API key exists only because application configuration validation expects the variable to be present.

---

# CI External Dependency Isolation

The test suite does not rely on live Twelve Data requests.

HTTP behavior is mocked.

Therefore CI does not depend on:

```text
Twelve Data uptime
live provider networking
API quota
rate limits
production API credentials
```

No production secrets are required for current CI.

---

# CI Verification

CI was deliberately tested in both healthy and failing states.

Healthy code:

```text
51 passed
→ GitHub Actions PASS
```

Deliberate temporary regression:

```python
assert False
```

Result:

```text
50 passed
1 failed
exit code 1
→ GitHub Actions FAIL
```

After reverting the deliberate failure:

```text
51 passed
→ GitHub Actions PASS
```

Therefore automated regression detection has been verified end-to-end.

---

# Sprint 22 — Portfolio Demonstration

Sprint 22 is complete.

The goal was:

```text
preserve a professional explanation and demonstration layer
for the already-completed technical system
```

The sprint intentionally did not add business features.

No dashboard, frontend, fake demonstration data, or unnecessary architecture was introduced.

The work focused on future recall, demonstration reproducibility, and visual architecture documentation.

---

# Sprint 22 Deliverables

Added:

```text
docs/PROJECT_WALKTHROUGH.md
docs/DEMO_GUIDE.md
docs/diagrams/architecture.png
docs/diagrams/warehouse-schema.png
```

These files form the portfolio/interview reference layer.

---

# PROJECT_WALKTHROUGH.md

Purpose:

```text
quickly rebuild understanding of the project in the future
```

It documents the system from an architectural and decision-making perspective.

Topics include:

```text
project purpose
data flow
run_pipeline(symbol)
full loading
incremental loading
pipeline state
watermark
3-day overlap
provider corrections
raw layer
validation
staging
warehouse
dimensions and fact table
fact grain
run history
multi-ticker execution
failure isolation
analytics
retries
logging
observability
Docker
scheduling
CI
architectural trade-offs
intentional non-goals
```

The document is not intended to be a memorized interview script.

It is a durable project memory aid.

---

# DEMO_GUIDE.md

Purpose:

```text
provide a reproducible live-demo path from a fresh computer
```

The guide assumes a scenario where the repository is opened from GitHub on another machine.

It includes complete operational steps and commands.

Primary demonstration path:

```text
GitHub
→ clone repository
→ configure .env
→ start PostgreSQL
→ run AAPL
→ inspect analytics
→ run AAPL again
→ demonstrate incremental loading
→ inspect pipeline_state
→ inspect pipeline_run
→ inspect staging
→ inspect warehouse
→ run multiple tickers
→ show GitHub Actions CI
```

The guide intentionally avoids relying on knowledge from development conversations.

---

# Prepared Demo Prerequisites

Preferred demonstration path uses Docker.

Fresh-computer prerequisites:

```text
Git
Docker Desktop
Internet connection
Twelve Data API key
```

Local Python installation is not required for the normal Docker-based demonstration.

Local PostgreSQL installation is not required.

---

# Prepared Demo Setup

Create local environment:

```bash
cp .env.example .env
```

Start PostgreSQL:

```bash
docker compose up -d database
```

Check:

```bash
docker compose ps
```

First execution:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

Repeat execution:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

The second run can demonstrate incremental behavior.

---

# Prepared Multi-Ticker Demo

Command:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Concepts to demonstrate:

```text
ticker normalization
duplicate removal
sequential execution
independent state
independent pipeline runs
failure isolation
```

---

# Prepared PostgreSQL Access

Open PostgreSQL inside the running database container:

```bash
docker compose exec database \
  sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

---

# Prepared Pipeline State Query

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
show persistent per-ticker watermark state
```

---

# Prepared Pipeline Run Query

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
show pipeline execution history and operational observability
```

---

# Prepared Staging Query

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
show provider-oriented staging records
```

---

# Prepared Data Coverage Query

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
show historical coverage currently stored per ticker
```

---

# Prepared Warehouse Query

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
demonstrate the dimensional warehouse in actual query form
```

---

# Recommended Demo Length

Prepared target:

```text
5–10 minutes
```

The main demonstration should focus on:

```text
working pipeline
full vs incremental
watermark
warehouse
analytics
multi-ticker behavior
observability
CI
```

The goal is not to walk through every source file.

---

# Demo Non-Goals

Avoid live demonstrations of:

```text
all source files
all 51 tests individually
large raw JSON responses
real .env secrets
forced Twelve Data failure
forced retry behavior
launchd installation
fake demo data
deliberate CI failure
unrelated Docker internals
```

Retry and failure behavior can be explained through the implementation and tests instead of depending on unpredictable external behavior.

---

# Architecture Diagram

Added:

```text
docs/diagrams/architecture.png
```

The diagram intentionally focuses on the core flow:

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
Per-Ticker Watermark
Full / Incremental
3-Day Overlap for Provider Corrections
```

Pipeline state influences:

```text
Extraction Planning
```

rather than being shown as market data flowing into the API.

Supporting runtime capabilities are represented only as compact secondary labels:

```text
Docker Compose
Optional launchd Scheduling
GitHub Actions CI
```

The diagram deliberately does not visualize every reliability or operational detail.

---

# Warehouse Schema Diagram

Added:

```text
docs/diagrams/warehouse-schema.png
```

It shows only the dimensional model.

Tables:

```text
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

Cardinalities:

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

Fact grain:

```text
One Asset + One Trading Date
```

Secondary meaning:

```text
Daily OHLCV measurements
```

The fact table is visually central.

No pipeline, infrastructure, API, scheduling, or CI components appear in this diagram.

---

# Sprint 22 Definition of Done

Sprint 22 is complete because:

```text
✓ project architecture is documented for future recall

✓ project demonstration path is documented

✓ fresh-machine demo assumptions are documented

✓ complete demo commands are prepared

✓ useful SQL inspection queries are prepared

✓ full vs incremental loading is explained

✓ state and watermark behavior are explained

✓ 3-day overlap is explained

✓ provider corrections are explained

✓ staging vs warehouse is explained

✓ dimensional warehouse structure is documented

✓ fact grain is documented

✓ multi-ticker behavior is documented

✓ failure isolation is documented

✓ retries and observability are documented

✓ Docker is included in demonstration planning

✓ scheduling capability is included in demonstration planning

✓ GitHub Actions CI is included in demonstration planning

✓ architecture diagram exists

✓ warehouse schema diagram exists

✓ no unnecessary demo-only feature was introduced
```

No additional Sprint 22 implementation work is required.

---

# Zero-Cost Requirement

The project must remain zero-cost.

Do not add:

```text
AWS
S3
EC2
RDS
paid GCP
paid Azure
paid cloud database
paid deployment service
service that may unexpectedly create charges
```

No paid cloud deployment is required for this portfolio.

---

# Key Architectural Decisions

Do not reopen these without a strong concrete reason:

1. `run_pipeline(symbol)` remains the single-ticker orchestration boundary.
2. Multi-ticker execution remains sequential.
3. Duplicate ticker requests execute once.
4. Pipeline state remains independent per ticker.
5. Pipeline run history remains one run per ticker.
6. No batch parent/child run hierarchy.
7. `overlap_days = 3`.
8. Historical observations may be corrected.
9. Watermark must never move backwards.
10. Analytics remain limited to the current five useful features.
11. Docker must not alter business logic.
12. Scheduling remains external to Python business logic.
13. Scheduler reuses the existing Docker/CLI path.
14. Overlapping scheduled wrapper runs skip.
15. No scheduler-level retry is required.
16. Automatic local scheduling remains disabled.
17. No Airflow.
18. No concurrency.
19. No threading.
20. No multiprocessing.
21. No async.
22. No parallel API calls.
23. No transaction ownership redesign.
24. CI validates tests only; it does not deploy.
25. PostgreSQL 18 remains the CI service dependency.
26. CI must not depend on live Twelve Data.
27. Project must remain zero-cost.
28. Sprint 22 artifacts are documentation/presentation support, not new architecture.
29. Architecture diagrams should remain simple and readable rather than exhaustive.

---

# Intentional Non-Goals

Do not add unless project scope changes substantially:

```text
AWS
cloud deployment
Kubernetes
Airflow
Docker registry publishing
web application
frontend
dashboard
threading
multiprocessing
async
parallel ticker execution
parallel API calls
Kafka
Spark
dbt
transaction ownership refactor
batch parent/child pipeline runs
paid infrastructure
```

---

# Sprint 23 — Documentation & Final Polish

Sprint 23 is now the next and final sprint.

The purpose is:

```text
turn the completed technical project
into a self-contained polished GitHub repository
that another technically capable person can understand
and run without outside context
```

This sprint should not introduce unnecessary architecture.

---

# Required Sprint 23 Work

Expected work includes:

```text
final README
project overview
feature summary
architecture diagram integration
warehouse diagram integration
architecture explanation
technology stack
project structure
environment configuration
fresh-machine setup
Docker setup
PostgreSQL startup
manual execution
single-ticker execution
multi-ticker execution
--start-date explanation
analytics usage
raw output locations
database inspection
testing instructions
GitHub Actions CI explanation
scheduling instructions
portable launchd template
scheduler enable
scheduler disable
run-now instructions
stop / restart instructions
cleanup
troubleshooting
repository cleanup
final portfolio polish
```

---

# Required GitHub-to-Running-Project Guide

The repository must contain a clear step-by-step guide for someone who discovers the project on GitHub and wants to run it from scratch.

It must be available in:

```text
English
+
Hebrew
```

It must be self-contained.

It cannot depend on:

```text
ChatGPT conversation history
developer memory
existing local environment
undocumented machine-specific knowledge
```

---

# Required Fresh-Machine Flow

The final documentation must explain:

```text
clone repository
→ enter project directory
→ create .env from .env.example
→ configure required environment variables
→ provide Twelve Data API key
→ start Docker
→ start PostgreSQL
→ build pipeline image
→ run one ticker
→ run multiple tickers
→ use --start-date
→ inspect outputs if desired
→ stop project
→ start project again later
→ troubleshoot common problems
```

The intended final experience is:

```text
find repository on GitHub
→ follow documentation
→ pipeline runs successfully
```

---

# Docker Documentation Requirement

Sprint 23 must clearly explain:

```bash
docker compose up -d database
```

```bash
docker compose ps
```

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

```bash
docker compose down
```

It must clearly distinguish:

```text
docker compose down
→ preserve database volume
```

from:

```text
docker compose down -v
→ delete database volume
```

---

# Environment Documentation Requirement

Final documentation should clearly explain the purpose of:

```text
TWELVE_DATA_API_KEY
POSTGRES_HOST
POSTGRES_PORT
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
SCHEDULED_SYMBOLS
SCHEDULED_START_DATE
```

It should identify which values are required for normal execution and which belong specifically to optional scheduling.

Real secrets must never be committed.

---

# Portable Scheduling Requirement

Sprint 23 should add a reusable example such as:

```text
scripts/com.financialmarket.pipeline.plist.example
```

or another equally clear portable setup.

Final scheduling documentation should explain the complete macOS workflow.

Expected flow:

```text
copy template
→ update project path
→ install/copy LaunchAgent
→ bootstrap job
→ verify job
→ run if needed
→ disable / bootout job
```

Scheduling must remain optional.

A user who does not want scheduling should still be able to use the project normally.

---

# launchd Documentation Requirement

The final instructions should include complete commands for relevant operations, including the equivalent of:

```text
enable
disable
inspect
run-now
```

They should not assume knowledge from prior development sessions.

The exact final commands must be verified against the repository's portable template before Sprint 23 is closed.

---

# Troubleshooting Requirement

Final documentation should include common problems already discovered during development.

At minimum:

```text
Docker Desktop not running
database not healthy yet
port 5432 already in use
two local project copies conflicting
invalid / missing Twelve Data API key
out-of-date pipeline image
how to view database logs
how to rebuild
```

Port conflict explanation must clearly identify it as a local host-port collision, not a pipeline bug.

---

# Repository Cleanup Requirement

Sprint 23 should inspect the repository for minor issues that do not justify architecture work.

Known examples include:

```text
minor scheduler wrapper duplication / cleanup
stale or misleading code comments
temporary development artifacts
README completeness
portable launchd setup
final docs organization
GitHub presentation
```

Any cleanup should be minimal and targeted.

Do not perform broad refactoring only for style.

---

# Final README Goal

The final README should allow a reviewer to understand quickly:

```text
what the project solves
how the architecture works
what technologies are used
what engineering concepts are demonstrated
how to run the project
how to test it
how to inspect outputs
where to find deeper documentation
```

It should link to the Sprint 22 artifacts where appropriate:

```text
docs/PROJECT_WALKTHROUGH.md
docs/DEMO_GUIDE.md
docs/diagrams/architecture.png
docs/diagrams/warehouse-schema.png
```

---

# Current Portfolio Readiness

Current project status can be summarized as:

```text
working ETL/ELT pipeline
+
PostgreSQL staging
+
dimensional warehouse
+
incremental loading
+
watermark state
+
provider correction handling
+
analytics
+
multi-ticker execution
+
failure isolation
+
retries and observability
+
Docker portability
+
tested scheduling capability
+
51 automated tests
+
GitHub Actions CI
+
project walkthrough
+
demo guide
+
architecture diagram
+
warehouse schema diagram
```

The primary remaining gap is final GitHub documentation and polish.

---

# Final Completion Condition

Project 3 should be considered complete when Sprint 23 is finished and the repository itself is sufficient to:

```text
understand the project
+
run it from a clean machine
+
test it
+
optionally configure scheduling
+
troubleshoot common problems
+
review the architecture
+
prepare for a technical demonstration
```

without requiring any outside development conversation.

---

# Next Action

Begin:

**Sprint 23 — Documentation & Final Polish**
