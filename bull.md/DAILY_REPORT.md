# DAILY_REPORT.md

## Project

Project 3 — Financial Market Data Warehouse

## Last Updated

2026-08-15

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

Next:

**Sprint 22 — Portfolio Demonstration**

Final sprint:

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

# Documentation Requirement for Sprint 23

A new explicit requirement has been added for the final documentation sprint.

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

The exact documentation structure will be decided in Sprint 23.

Possible approaches include:

```text
main README in English
+ Hebrew setup section/file
```

or another clean bilingual structure.

The important requirement is that both English and Hebrew instructions are easy to find and complete.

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

# Next Sprint

## Sprint 22 — Portfolio Demonstration

Goal:

Prepare a clear, professional demonstration of what the system does and how its architecture fits together.

The sprint should focus on demonstrating existing capabilities rather than adding unnecessary new architecture.

---

# Final Sprint

## Sprint 23 — Documentation & Final Polish

Expected work includes:

```text
final README
architecture explanation
project structure
environment configuration
clean-machine setup
Docker instructions
manual execution
multi-ticker execution
scheduled execution
portable launchd template
scheduler enable / disable / run-now
final cleanup
portfolio presentation
```

A required deliverable is a clear **English + Hebrew step-by-step guide** explaining how someone who finds the repository on GitHub can clone, configure, and successfully run the project from scratch.

After Sprint 23, Project 3 should be considered complete.
