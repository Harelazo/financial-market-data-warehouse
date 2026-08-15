# PROJECT_STATE.md

## Project

Project 3 — Financial Market Data Warehouse

## Last Updated

2026-08-15

---

# Current Status

Completed through:

**Sprint 20 — Simple Scheduling**

Next sprint:

**Sprint 21 — CI/CD with GitHub Actions**

Remaining roadmap:

* Sprint 21 — CI/CD with GitHub Actions
* Sprint 22 — Portfolio Demonstration
* Sprint 23 — Documentation & Final Polish

After Sprint 23, the project should be considered complete.

---

# Project Purpose

Build a production-oriented financial market data pipeline that demonstrates:

* API ingestion
* raw data preservation
* transformation
* validation
* PostgreSQL loading
* incremental extraction
* correction-safe upserts
* dimensional warehouse modeling
* analytical SQL
* pipeline state management
* pipeline run history
* retries and observability
* Dockerized execution
* dynamic multi-asset CLI execution
* automatic scheduled execution
* CI validation
* portfolio-ready documentation

The project remains intentionally focused on data engineering.

It is not intended to become:

* a web application
* a frontend product
* a real-time trading system
* a distributed processing system
* a Kubernetes project
* a paid cloud deployment

---

# Cost Constraint

The project must remain:

**zero-cost**

Explicitly excluded:

* AWS
* S3
* EC2
* RDS
* paid GCP
* paid Azure
* paid cloud hosting
* infrastructure that may create unexpected charges

Local Docker, PostgreSQL, GitHub, and GitHub Actions usage should remain within free usage where applicable.

---

# Current Architecture

```text id="qbhc6n"
Twelve Data API
        ↓
API Client
        ↓
Raw JSON Storage
        ↓
Transformation
        ↓
Validation
        ↓
PostgreSQL Staging
        ↓
Warehouse Dimensions
        ↓
Daily Market Fact
        ↓
Pipeline State
        ↓
Analytical SQL
        ↓
CLI Output
```

Execution can currently be triggered through:

```text id="1oz3ly"
manual local CLI
manual Docker Compose
optional local macOS scheduling
```

---

# Core Configuration

Current source:

```text id="mjp4bg"
source_name = twelve_data
```

Current interval:

```text id="urtet9"
1day
```

Full-load start:

```text id="y7amc0"
2021-01-01
```

Overlap:

```text id="qmdxz3"
overlap_days = 3
```

Symbols are no longer hard-coded.

They are supplied dynamically through the CLI.

---

# Single-Ticker Orchestration Boundary

The main reusable pipeline boundary remains:

```python id="qdg5b6"
run_pipeline(symbol)
```

This function is intentionally responsible for exactly one ticker.

High-level flow:

```text id="uh93f1"
normalize ticker
→ database health check
→ initialize database
→ load ticker-specific pipeline state
→ build extraction plan
→ create pipeline run
→ request market data
→ save raw response
→ reload raw response
→ transform records
→ validate records
→ load staging
→ load warehouse
→ determine latest stored date
→ save pipeline state
→ mark pipeline run success/failure
```

This boundary must remain single-ticker unless a future requirement strongly justifies changing it.

---

# Multi-Asset Execution

Multi-asset support is implemented outside `run_pipeline(symbol)`.

Example:

```bash id="1b5y5w"
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Behavior:

```text id="4fjw2b"
parse CLI
→ normalize symbols
→ remove duplicates
→ process symbols sequentially
```

Normalization:

```text id="gzrjiv"
strip()
upper()
```

Example:

```text id="40g3wf"
aapl
 MSFT
AAPL
nvda

→

AAPL
MSFT
NVDA
```

Duplicate ticker requests are executed once while preserving original order.

---

# Sequential Processing

Processing remains intentionally sequential.

Current structure:

```text id="ao17sb"
AAPL
↓
MSFT
↓
NVDA
```

Not implemented:

* threading
* multiprocessing
* async
* concurrency
* parallel ticker processing
* parallel API calls

This is intentional.

Current API usage and workload do not justify added concurrency complexity.

---

# Ticker Failure Isolation

Handled ticker-level failures do not prevent later tickers from executing.

Example:

```text id="vucvur"
AAPL → success
INVALIDTICKER → handled failure
MSFT → still runs
```

Current handled failures include the relevant CLI-level:

* `TwelveDataHTTPError`
* `ValueError`

The CLI records whether at least one handled ticker failed.

After all tickers have been attempted:

```text id="b8hwbd"
all requested tickers succeeded
→ process exit code 0

one or more handled ticker failures
→ process exit code 1
```

This preserves:

```text id="gj9qa6"
failure isolation
+
automation-visible failure status
```

Important nuance:

Unexpected exceptions outside the handled CLI failure types may still terminate the entire invocation.

This behavior has not been broadened because doing so was not required for Sprint 20.

---

# Pipeline State

Pipeline state remains independent per ticker.

State grain:

```text id="d4bk84"
source_name
+ symbol
+ interval
```

Therefore:

```text id="31a36y"
AAPL state
MSFT state
NVDA state
```

are independent.

A new ticker receives:

```text id="3z6vqh"
full load
```

An existing ticker receives:

```text id="2ubd4e"
incremental load
```

---

# Incremental Extraction

Incremental extraction remains based on saved pipeline state.

Current overlap:

```text id="wabn3d"
3 days
```

Conceptually:

```text id="omqj3i"
latest successful watermark
↓
move start date backwards by overlap_days
↓
request recent observations again
```

Reason:

The market-data provider may correct recent historical observations.

The pipeline therefore allows recent rows to be updated.

---

# Historical Corrections

Historical rows may be overwritten by newer provider values.

This is intentional.

Existing rows are updated through idempotent upsert logic.

Important invariant:

```text id="xyeyzn"
data may be corrected
but
pipeline watermark must never move backwards
```

This protects future incremental execution while still allowing provider corrections.

---

# Missing Historical Data Recovery

If a ticker already has a recent pipeline state but its stored history is incomplete, normal incremental execution will not automatically retrieve missing older history.

Current recovery procedure:

```text id="hm3n4c"
delete only that ticker's pipeline_state
→ preserve existing database rows
→ rerun ticker
→ full load begins from 2021-01-01
→ upserts merge existing and missing rows
→ state is recreated
```

Deleting the entire database is unnecessary.

---

# Raw Data Layer

Raw API responses are stored under:

```text id="2e5b33"
data/raw/
```

The project preserves raw responses before transformation.

The raw path remains mounted into Docker through the existing Compose volume.

Runtime raw files are ignored by Git except for:

```text id="uw61j2"
data/raw/.gitkeep
```

---

# Transformation

The transformation layer converts Twelve Data API responses into normalized market-price records.

Core model:

```text id="ge7bw1"
MarketPriceRecord
```

Important fields include:

* source_name
* symbol
* interval
* currency
* exchange
* price_date
* open
* high
* low
* close
* volume
* captured_at
* raw_file_path

---

# Validation

Implemented validation includes checks for:

* negative prices
* negative volume
* invalid OHLC relationships
* future price dates
* duplicate records

Validation happens before warehouse persistence.

Rejected/invalid behavior remains part of the existing pipeline design.

---

# PostgreSQL

PostgreSQL remains the database engine.

The project supports:

```text id="4g15a0"
local PostgreSQL-compatible execution
Docker Compose PostgreSQL execution
```

Database connectivity is checked before pipeline processing.

Database initialization remains part of the pipeline startup flow.

---

# Staging Layer

Market-price staging supports idempotent loading.

Existing rows can be updated when newer provider values are retrieved.

The staging layer is intentionally correction-safe.

---

# Warehouse Model

Implemented warehouse tables:

```text id="u2vww9"
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

---

# dim_exchange

Stores exchange-level attributes.

Loading is idempotent.

---

# dim_asset

Stores asset-level attributes.

Asset identity supports multiple tickers.

Relevant attributes include ticker metadata such as:

* symbol
* exchange
* currency

Existing asset rows may be updated when appropriate metadata changes.

---

# dim_date

Stores calendar date attributes.

Current integer key pattern:

```text id="gqjtvw"
YYYYMMDD
```

Example:

```text id="k3v10p"
20260815
```

---

# fact_daily_market_price

Current fact grain:

```text id="5fyk2u"
one row
per asset
per trading date
```

Fact loading remains idempotent.

Existing daily rows can be updated when provider corrections are retrieved.

---

# Warehouse Multi-Asset Support

No warehouse schema redesign was required for multi-asset execution.

The dimensional model already naturally supports multiple assets.

This was confirmed during Sprint 19.

---

# Pipeline Run History

Each ticker execution receives its own pipeline run.

Conceptually:

```text id="d3gbrz"
CLI request:
AAPL MSFT NVDA

→ run AAPL
→ run MSFT
→ run NVDA
```

Current pipeline run tracking includes fields such as:

* run_id
* started_at
* finished_at
* status
* run_type
* requested_assets
* rows_extracted
* rows_inserted
* rows_updated
* rows_rejected
* error_message

No batch parent/child hierarchy exists.

This is intentional.

---

# Pipeline Run Design Decision

The project intentionally does not introduce:

* batch_run table
* parent run
* child run hierarchy
* scheduler_run table
* multi-asset batch metadata model

The existing per-ticker pipeline run remains sufficient.

---

# Analytical SQL

Sprint 13 implemented five analytical features.

No additional analytics should be added unless they provide clear value.

Implemented functions:

```text id="a25wzp"
get_return_since_date
get_moving_average_info
get_daily_price_change
get_distance_from_all_time_high
get_rolling_volatility_info
```

---

# Return Since Date

Returns:

* effective start date
* start close
* latest close
* return percentage

Invalid date ranges are rejected.

---

# Moving Average Info

Provides:

* current price
* MA20
* MA50
* MA100
* MA150
* MA200
* above/below indicators

Moving averages return `None` when insufficient history exists.

---

# Daily Price Change

Compares:

```text id="87ilub"
latest close
vs
previous close
```

Returns:

* absolute change
* percentage change

Insufficient history raises an error.

---

# Distance From All-Time High

Provides:

* all-time-high close
* all-time-high date
* latest close
* absolute distance
* percentage distance
* days since high

---

# Rolling Volatility

Current volatility window:

```text id="vjvt6q"
20 trading days
```

Returns `None` when insufficient history exists.

---

# MarketAnalytics

Analytics are unified through:

```python id="tvfsvr"
@dataclass
class MarketAnalytics:
    ...
```

and:

```python id="6yu3an"
get_market_analytics(...)
```

The CLI retrieves the analytics object once per successful ticker.

---

# User-Facing Analytics Output

After a successful ticker pipeline execution, the CLI:

```text id="tupkbd"
looks up exchange
→ calculates analytics
→ prints formatted output
```

Output currently includes:

* daily price change
* return since requested date
* moving averages
* distance from all-time high
* rolling volatility

---

# Analytics Start Date

CLI option:

```text id="7jygv5"
--start-date
```

Example:

```bash id="87s0pi"
python -m src.main AAPL MSFT --start-date 2025-01-01
```

This controls analytics only.

It does not change the ETL full-load start date.

Current ETL full-load start remains:

```text id="yczj2c"
2021-01-01
```

---

# API Reliability

The Twelve Data client includes retries for transient failures.

Current retryable categories include:

* timeout
* connection failure
* HTTP 429
* HTTP 500
* HTTP 502
* HTTP 503
* HTTP 504

Current retry behavior includes:

```text id="msuyqm"
maximum attempts = 3
exponential backoff
```

Non-retryable failures remain non-retryable.

---

# API Exceptions

Existing domain-specific exceptions include:

```text id="bs2ryh"
TwelveDataNoDataError
TwelveDataAPIError
TwelveDataConnectionError
TwelveDataHTTPError
```

No scheduler-level retry layer was added.

---

# Logging and Observability

The project uses Python standard logging.

Current format:

```text id="qqxcyz"
timestamp | level | logger | message
```

Existing observability covers:

* database connectivity
* extraction success
* retry warnings
* raw response persistence
* transformation counts
* validation
* staging load
* pipeline success
* pipeline failure
* no-data behavior

Unexpected pipeline failures use exception logging where appropriate.

---

# Transaction Decision

A transaction ownership redesign was evaluated previously.

Decision:

**do not refactor transaction ownership now**

Reason:

The existing architecture is already protected by:

* idempotent upserts
* overlap
* safe reruns
* pipeline state control
* run history

A full transaction boundary redesign would introduce disproportionate complexity.

This decision remains active.

---

# Testing

The project has broad automated test coverage.

Areas covered include:

* API parsing
* retry behavior
* HTTP handling
* logging
* transformation
* validation
* PostgreSQL staging
* correction-safe updates
* pipeline state
* incremental planning
* state advancement safety
* watermark safety
* warehouse dimensions
* warehouse fact loading
* analytical SQL
* main orchestration
* failure behavior
* no-work behavior
* dynamic ticker parsing
* symbol normalization
* duplicate removal
* multi-asset sequential execution
* ticker failure continuation
* automation exit-code behavior

The full test suite passes after Sprint 20.

---

# Docker

Implemented Docker support includes:

```text id="vs0svr"
Dockerfile
compose.yaml
.dockerignore
```

Current services:

```text id="yaacoj"
pipeline
database
```

The pipeline service depends on PostgreSQL health.

Docker does not change business logic.

---

# Dockerfile

The Dockerfile continues to use:

```dockerfile id="5p0dx4"
CMD ["python", "-m", "src.main"]
```

The project intentionally does not switch to `ENTRYPOINT` merely to shorten runtime commands.

---

# Docker Execution

Current example:

```bash id="mmzpcs"
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

The pipeline container remains a short-lived batch process:

```text id="x4fqnc"
container starts
→ pipeline executes
→ container exits
```

No scheduler daemon runs inside the application container.

---

# Docker Volumes

Raw storage remains persisted through a host-mounted volume.

PostgreSQL remains persisted through the Compose database volume.

Scheduling reuses the same Docker storage model.

No separate scheduled-data storage exists.

---

# Sprint 18 — Dynamic Ticker + User-Facing Analytics

Completed.

Key result:

The pipeline is no longer hard-coded to AAPL.

Users can provide tickers dynamically.

New ticker:

```text id="ophzct"
full load
```

Existing ticker:

```text id="bq8q5u"
incremental load
```

Analytics output is shown after successful processing.

---

# Sprint 19 — Multi-Asset Sequential Execution

Completed.

Implemented:

* multiple positional symbols
* sequential execution
* normalization
* duplicate removal
* independent ticker state
* independent pipeline runs
* exchange lookup per successful ticker
* analytics per successful ticker
* handled ticker failure does not stop later tickers

Intentionally not implemented:

* concurrency
* parallel API calls
* batch run hierarchy

---

# Sprint 20 — Simple Scheduling

Completed.

Goal:

Allow the existing pipeline to execute automatically at defined times without changing the pipeline business logic.

---

# Scheduling Architecture

Current scheduling architecture:

```text id="iqmwon"
macOS launchd
        ↓
scripts/run_scheduled_pipeline.sh
        ↓
Docker Compose
        ↓
existing src.main multi-asset CLI
        ↓
run_pipeline(symbol)
```

Scheduling is intentionally outside Python business logic.

---

# Scheduled Wrapper Script

Added:

```text id="0y136y"
scripts/run_scheduled_pipeline.sh
```

Responsibilities:

```text id="59t1ka"
resolve script location
→ determine project root
→ move into project root
→ set Docker-compatible PATH
→ create logs directory
→ check overlap lock
→ load .env
→ run Docker Compose pipeline
→ capture output
→ preserve exit status
```

The script can be launched from any working directory.

---

# Scheduled Environment Configuration

Current scheduled configuration uses:

```text id="1nphcs"
SCHEDULED_SYMBOLS
SCHEDULED_START_DATE
```

Example:

```env id="zbsxz7"
SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

These settings are also represented in:

```text id="i6rqcm"
.env.example
```

The local `.env` remains ignored by Git.

---

# Scheduled Symbols

Scheduled tickers are intentionally not hard-coded in `main.py`.

The wrapper converts:

```text id="nndxb8"
SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
```

into separate CLI arguments.

The normal CLI normalization and duplicate-removal behavior still applies.

---

# Scheduler Choice

Options evaluated:

* local cron
* cron invoking Docker Compose
* scheduler inside application container
* dedicated scheduler container
* Airflow
* macOS launchd

Final choice for current development machine:

```text id="6dghzj"
macOS launchd
```

Reasons:

* built into macOS
* zero-cost
* appropriate for a local project
* no additional runtime platform
* no scheduler daemon added to Docker
* no Airflow complexity
* reuses the existing Docker execution path

---

# Airflow Decision

Airflow is intentionally not used.

The project currently has:

```text id="o74o58"
one scheduled pipeline invocation
→ sequential tickers
```

It does not currently need:

* DAG dependency management
* task-level retries
* backfills
* scheduler metadata
* orchestration UI
* executor configuration
* distributed task management

Adding Airflow would currently increase complexity without solving a real project need.

---

# Scheduling Frequency

Configured local schedule:

```text id="f3ihsv"
Tuesday–Saturday
05:00 local machine time
```

Purpose:

Process the previous US trading day's daily market data.

The scheduler itself does not understand exchange holidays.

No exchange-calendar scheduling layer was added.

---

# Local LaunchAgent

A macOS LaunchAgent was created at:

```text id="qezwkn"
~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

It invokes:

```text id="ndt3l5"
/bin/bash
scripts/run_scheduled_pipeline.sh
```

through the project's absolute local path.

---

# LaunchAgent Validation

The plist was checked successfully using:

```bash id="faeb4j"
plutil -lint ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

The LaunchAgent was loaded successfully through:

```bash id="nw64iv"
launchctl bootstrap gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

The service was inspected through:

```bash id="7cx3td"
launchctl print gui/$(id -u)/com.financialmarket.pipeline
```

The configured calendar triggers were present.

---

# End-to-End Scheduled Verification

The scheduler was manually triggered through:

```bash id="lf6vuw"
launchctl kickstart -k \
  gui/$(id -u)/com.financialmarket.pipeline
```

Verified flow:

```text id="b88p92"
launchd
→ Bash wrapper
→ Docker Compose
→ Python CLI
→ AAPL
→ MSFT
→ NVDA
→ successful completion
```

Observed scheduler status included:

```text id="7c1pg0"
runs > 0
last exit code = 0
```

This confirmed successful scheduled execution.

---

# Current Scheduler State

The LaunchAgent was intentionally disabled after successful verification.

Current intended state:

```text id="krw0qq"
scheduling capability = implemented
scheduling capability = tested
automatic daily execution = disabled
```

Reason:

The project does not currently need to consume API requests and generate local runtime data every day.

The scheduling feature remains available for demonstration or future use.

---

# Enable Scheduling Locally

The existing local LaunchAgent can be re-enabled using:

```bash id="iw9whc"
launchctl bootstrap gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

---

# Disable Scheduling Locally

```bash id="68u5dz"
launchctl bootout gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

---

# Trigger Scheduled Job Immediately

When the LaunchAgent is loaded:

```bash id="6lktnw"
launchctl kickstart -k \
  gui/$(id -u)/com.financialmarket.pipeline
```

---

# Inspect Scheduler Status

```bash id="8dlwkh"
launchctl print gui/$(id -u)/com.financialmarket.pipeline
```

These commands are also documented as comments in the scheduled wrapper script for local reference.

---

# Scheduler Portability

The local `.plist` is not part of the repository.

It contains machine-specific absolute paths.

Therefore:

```text id="gdslgq"
git clone
```

does not install or enable scheduling automatically.

This is intentional.

A cloned repository should never silently install a background scheduler on another person's computer.

---

# Future Scheduling Portability Work

Deferred to:

**Sprint 23 — Documentation & Final Polish**

Expected work:

* portable macOS launchd template
* setup instructions for another machine
* enable/disable instructions
* project-path placeholder
* scheduling section in README

The underlying scheduling capability itself is already complete.

---

# Scheduled Run Logging

Runtime scheduled output is stored in:

```text id="k4aukb"
logs/scheduled_pipeline.log
```

LaunchAgent paths also include:

```text id="6t0n8g"
logs/launchd.log
logs/launchd_error.log
```

Scheduled execution reuses the existing Python logs.

No separate logging architecture was introduced.

---

# Git Ignore State

Current relevant `.gitignore`:

```gitignore id="fse2nn"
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

Runtime logs are therefore not committed.

Raw API runtime data is not committed.

The local `.env` is not committed.

The scheduled wrapper script is committed.

---

# Scheduling Overlap Protection

Scheduled runs use a local lock:

```text id="y7ey1b"
/tmp/financial_market_data_warehouse.lock
```

Behavior:

```text id="lm2j7b"
first scheduled wrapper
→ creates lock
→ runs pipeline

second scheduled wrapper while first is active
→ lock creation fails
→ job is skipped
→ exit code 0
```

The lock is cleaned using:

```text id="3f3303"
trap
```

when the wrapper exits normally or through a handled shell exit.

---

# Overlap Protection Scope

The lock protects:

```text id="ngfyid"
scheduled wrapper
vs
scheduled wrapper
```

It does not prevent a developer from manually bypassing the wrapper and running:

```bash id="p69g5v"
python -m src.main ...
```

or:

```bash id="nmso4l"
docker compose run ...
```

at the same time.

This limitation is accepted.

Adding application-wide locking would expand the scope beyond simple scheduling.

---

# Scheduled Exit Codes

The multi-asset CLI now returns automation-friendly exit codes.

Current behavior:

```text id="26zkij"
all handled tickers successful
→ exit 0
```

```text id="dyvdee"
one or more handled tickers fail
→ continue remaining tickers
→ exit 1 after loop
```

This was required so a scheduler or future CI process can detect partial failure.

---

# Shell Failure Propagation

The scheduled wrapper uses shell behavior that preserves failures through logging pipelines.

It includes:

```bash id="hm51pu"
set -e
set -o pipefail
```

This prevents a successful logging command such as `tee` from hiding a failed Docker/Python process.

---

# Docker PATH for launchd

The scheduled wrapper explicitly sets a PATH that includes:

```text id="98d283"
/usr/local/bin
```

because Docker on the development Mac is located at:

```text id="gzfqvr"
/usr/local/bin/docker
```

This prevents `launchd`'s minimal default PATH from causing:

```text id="4i150m"
docker: command not found
```

---

# Job-Level Retry Decision

No scheduled job retry was added.

Current reasoning:

API-level transient failures already have retries.

The entire pipeline remains safe to rerun because of:

* idempotent staging
* idempotent fact loading
* overlap
* independent state
* watermark protection

Whole-job retry would currently duplicate retry responsibility without a strong need.

---

# Manual Execution

Manual local execution remains:

```bash id="f99ugr"
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Manual Docker execution remains:

```bash id="yyjdhs"
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Scheduling is optional.

It does not replace manual execution.

---

# Local Scheduling Limitations

The current scheduler is local.

Successful automatic execution depends on:

* the Mac being available
* the user's environment being available
* Docker being available
* the project remaining at the configured filesystem path
* `.env` remaining present
* network access being available
* Twelve Data being reachable

This is not intended to be an always-on production scheduler.

---

# Zero-Cost Tradeoff

The local scheduling approach intentionally trades cloud availability for zero cost.

Current model:

```text id="eujtfw"
local machine
+
launchd
+
Docker
```

not:

```text id="ai0ubp"
always-on cloud service
```

If future requirements demand execution independent of the developer laptop, infrastructure strategy would need to be reconsidered.

That is outside current project scope.

---

# CI/CD Status

Not yet implemented.

This is the next sprint.

Target:

```text id="dqznti"
git push / pull request
→ GitHub Actions
→ install dependencies
→ PostgreSQL test service if needed
→ test environment configuration
→ pytest
→ PASS / FAIL
```

No deployment is planned.

---

# Sprint 21 — Next

## CI/CD with GitHub Actions

Primary goal:

Automatically run the project's tests when repository changes are pushed or submitted through a pull request.

Expected scope:

* GitHub Actions workflow
* Python setup
* dependency installation
* required environment variables
* PostgreSQL service if database tests require it
* test database initialization if needed
* `pytest`

Expected result:

```text id="cn9j5q"
code change
→ GitHub
→ CI
→ automated validation
```

---

# Sprint 21 Non-Goals

Do not introduce:

* cloud deployment
* AWS
* production CD
* Kubernetes
* Docker registry publishing unless clearly justified
* infrastructure-as-code
* broad DevOps work
* scheduled GitHub pipeline execution
* web hosting

The sprint should remain focused on automated test validation.

---

# Sprint 22 — Portfolio Demonstration

Planned after CI.

Purpose:

Demonstrate the completed data-engineering system clearly.

Likely topics:

* architecture walkthrough
* ingestion
* raw layer
* incremental behavior
* warehouse
* analytics
* retries
* multi-asset execution
* scheduling
* Docker
* CI

Exact implementation scope will be decided when Sprint 22 begins.

---

# Sprint 23 — Documentation & Final Polish

Final project cleanup.

Expected topics:

* final README
* architecture diagram/explanation
* local setup
* environment setup
* database setup
* Docker setup
* manual CLI usage
* multi-asset examples
* scheduling setup
* portable launchd template
* enable/disable instructions
* CI explanation
* project structure
* final repository cleanup
* portfolio presentation quality
* removal of stale documentation
* verification that a new user can understand how to run the project

---

# Final Architectural Decisions

The following decisions are currently considered settled:

1. `run_pipeline(symbol)` remains the single-ticker orchestration boundary.
2. CLI multi-asset execution remains outside `run_pipeline`.
3. Multi-asset execution remains sequential.
4. Duplicate requested tickers run once.
5. Ticker state remains independent.
6. Pipeline runs remain per ticker.
7. No batch parent/child run model.
8. `overlap_days = 3` remains.
9. Historical rows may be updated using newer provider corrections.
10. Pipeline watermark must never move backwards.
11. No additional analytics purely for feature count.
12. The five current analytics are sufficient.
13. Docker does not change pipeline business logic.
14. Dockerfile remains `CMD`-based.
15. No transaction ownership refactor currently.
16. No concurrency.
17. No threading.
18. No multiprocessing.
19. No async.
20. No parallel API calls.
21. No Kubernetes.
22. No web application.
23. No frontend.
24. No paid cloud deployment.
25. No AWS.
26. Scheduling remains outside Python business logic.
27. Scheduled execution reuses Docker Compose and the existing CLI.
28. `launchd` is the current local scheduler implementation.
29. Automatic scheduling is currently disabled after successful verification.
30. Scheduler activation remains explicit and machine-local.
31. Whole-job scheduler retry is not currently needed.
32. Overlapping scheduled-wrapper runs are skipped.
33. Airflow is not justified by the current workload.
34. Portable launchd packaging/documentation is deferred to Sprint 23.
35. The project remains zero-cost.

---

# Current Project State Summary

The system currently supports:

```text id="v4rs7p"
dynamic ticker input
multiple tickers
sequential processing
ticker normalization
duplicate removal
full loads
incremental loads
3-day overlap
provider correction updates
independent ticker state
independent run history
raw data storage
transformation
validation
PostgreSQL staging
dimensional warehouse
analytical SQL
five user-facing analytics
retries
exponential backoff
structured logging
observability
Docker Compose
scheduled execution capability
launchd integration
scheduled overlap protection
scheduled logs
automation-friendly exit codes
broad automated tests
```

The full test suite currently passes.

The next implementation task is:

**Sprint 21 — CI/CD with GitHub Actions**
