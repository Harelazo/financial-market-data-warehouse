# PROJECT_STATE.md

## Project

Project 3 — Financial Market Data Warehouse

## Last Updated

2026-08-15

---

# Current Status

Completed through:

**Sprint 21 — CI/CD with GitHub Actions**

Next:

**Sprint 22 — Portfolio Demonstration**

Final sprint:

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
```

---

# Core Pipeline Boundary

The reusable orchestration boundary is:

```python
run_pipeline(symbol)
```

It remains responsible for exactly one ticker.

Conceptually:

```text
run_pipeline(symbol)
→ database check / initialization
→ state lookup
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

Multi-ticker orchestration intentionally remains outside this function.

---

# Multi-Ticker Execution

CLI supports multiple symbols:

```bash
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Symbols are normalized using:

```text
strip()
→ upper()
→ duplicate removal
→ original order preserved
```

Execution remains sequential:

```text
AAPL
→ MSFT
→ NVDA
```

No concurrency is implemented or currently planned.

---

# Ticker State

Pipeline state grain:

```text
source_name
+ symbol
+ interval
```

Each ticker therefore progresses independently.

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

Overlap is intentional and allows provider corrections to update previously stored observations.

Important invariant:

```text
historical rows may be corrected
but
pipeline watermark must never move backwards
```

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

Deleting the whole database is not required.

---

# Database and Warehouse

PostgreSQL is the operational database.

Warehouse model includes:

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

Loads are idempotent.

Existing rows may be updated when newer provider data corrects historical values.

---

# Pipeline Run History

Every ticker execution receives its own pipeline run.

For:

```text
AAPL MSFT NVDA
```

the intended run model is:

```text
pipeline_run → AAPL
pipeline_run → MSFT
pipeline_run → NVDA
```

No batch parent/child run hierarchy is implemented.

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

This keeps ticker processing isolated while still exposing overall failure to external automation.

---

# Analytics

Current analytics are intentionally limited to five meaningful features:

1. Return since selected date
2. Moving average information
3. Daily price change
4. Distance from all-time high
5. Rolling volatility

Unified result object:

```python
MarketAnalytics
```

Unified orchestration function:

```python
get_market_analytics(...)
```

No extra analytics should be added merely to increase feature count.

---

# CLI

CLI is implemented with `argparse`.

Supports:

```text
dynamic symbols
multiple symbols
--start-date
```

`--start-date` is used for return-since analytics.

It does not redefine the ETL full-load start date.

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

A transaction ownership redesign was intentionally rejected for the current project scope.

---

# Docker

The project is containerized.

Core setup:

```text
pipeline container
+
PostgreSQL container
```

Current versions used by the project:

```text
Python 3.14
PostgreSQL 18
```

Typical pipeline execution:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT --start-date 2025-01-01
```

Docker does not alter business logic.

---

# Clean Clone Verification

The project was tested from a fresh GitHub clone.

Verified setup path:

```text
git clone
→ enter project
→ create .env from .env.example
→ provide required local values
→ start Docker
→ start PostgreSQL
→ build/run pipeline
```

The cloned project successfully executed through Docker.

This confirms that the repository is portable and does not depend on the already-existing development copy.

---

# Local Docker Port Note

Both the original project copy and a fresh clone expose PostgreSQL on:

```text
5432
```

Therefore their database containers cannot both bind the host port simultaneously.

Observed error:

```text
Bind for 0.0.0.0:5432 failed:
port is already allocated
```

When switching between local copies:

```text
stop the active project's database
→ switch directory
→ start the other project's database
→ run the project
```

This is a local Docker port collision, not a pipeline bug.

This should be included in final troubleshooting/setup documentation where relevant.

---

# Scheduling

Sprint 20 implemented simple local scheduling.

Architecture:

```text
macOS launchd
→ scripts/run_scheduled_pipeline.sh
→ Docker Compose
→ existing CLI
→ pipeline
```

Scheduling configuration comes from `.env`.

Wrapper behavior includes local overlap protection through a lock.

Overlapping scheduled runs are skipped.

No scheduler-level retry is implemented because application-level retries already exist.

---

# Scheduling Status

The LaunchAgent was tested end-to-end.

Verified:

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

The local machine-specific `.plist` remains outside the repository.

Portable launchd setup is deferred to Sprint 23.

---

# Git Ignore / Runtime Files

Current repository intentionally excludes:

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

Relevant raw storage behavior:

```text
data/raw/*
!data/raw/.gitkeep
```

Secrets, runtime outputs, and raw provider responses should not be committed.

---

# Testing

Current test suite:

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
analytics
pipeline state safety
main orchestration
dynamic ticker behavior
multi-ticker behavior
failure isolation
process exit behavior
```

A significant portion of the suite uses real PostgreSQL integration tests.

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

CI execution:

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

Python executes directly on the GitHub runner.

PostgreSQL runs as a GitHub Actions service container.

---

# CI Environment

CI uses environment variables directly.

It does not depend on the local `.env`.

Test database:

```text
financial_market_test_db
```

CI uses test-only PostgreSQL credentials.

The real Twelve Data API key is not required.

A dummy API key value is supplied only because configuration validation expects the variable to exist.

---

# CI External Dependency Isolation

The test suite does not rely on live Twelve Data requests.

HTTP behavior is mocked in API tests.

Therefore CI does not depend on:

```text
provider uptime
network access to Twelve Data
API quota
rate limits
production API credentials
```

No production secrets are required for the current CI workflow.

---

# CI Verification

CI was tested in both success and failure states.

Healthy version:

```text
51 passed
→ GitHub Actions PASS
```

Deliberate temporary failure:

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

After removing the intentional failure:

```text
51 passed
→ GitHub Actions PASS
```

Therefore automated regression detection is verified end-to-end.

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
paid deployment platform
service that may unexpectedly create charges
```

GitHub Actions usage for the current project remains within the intended zero-cost scope.

---

# Key Architectural Decisions

Do not reopen these without a strong reason:

1. `run_pipeline(symbol)` remains single-ticker.
2. Multi-ticker execution remains sequential.
3. Duplicate ticker requests execute once.
4. Pipeline state is independent per ticker.
5. Pipeline run history remains one run per ticker.
6. `overlap_days = 3`.
7. Historical observations may be corrected.
8. Watermark cannot move backwards.
9. Analytics remain limited to the current five.
10. Docker must not change business logic.
11. Scheduling remains outside Python business logic.
12. Scheduler uses existing Docker/CLI execution.
13. Overlapping scheduled wrapper runs skip.
14. No scheduler-level retry currently.
15. Automatic local scheduling remains disabled.
16. No Airflow.
17. No concurrency.
18. No async.
19. No parallel API calls.
20. No transaction ownership redesign.
21. CI is test validation only, not deployment.
22. PostgreSQL service is required for full CI testing.
23. CI must not depend on live Twelve Data.
24. Project must remain zero-cost.

---

# Intentional Non-Goals

Do not add unless project scope changes substantially:

```text
deployment
AWS
Kubernetes
Airflow
Docker registry publishing
web application
frontend
threading
multiprocessing
async
parallel ticker execution
parallel API calls
transaction ownership refactor
batch parent/child pipeline run model
paid cloud infrastructure
```

---

# Sprint 22 — Portfolio Demonstration

Next sprint.

Goal:

Demonstrate the existing project professionally without adding unnecessary architecture.

The sprint should focus on making the system easy to understand and showcase.

Expected topics may include:

```text
project problem
pipeline architecture
data flow
incremental loading
warehouse model
reliability
analytics
multi-ticker support
Docker
scheduling capability
GitHub Actions CI
```

The goal is demonstration, not feature expansion.

---

# Sprint 23 — Documentation & Final Polish

Final sprint.

Expected work:

```text
final README
project architecture
project structure
environment setup
Docker setup
manual execution instructions
multi-ticker usage
analytics usage
scheduling instructions
portable launchd template
enable scheduler
disable scheduler
run scheduler manually
cleanup of remaining temporary/scratch files
final repository polish
portfolio presentation support
```

## Required GitHub-to-Running-Project Guide

A required final deliverable is a clear step-by-step setup guide for a person who discovers the repository on GitHub and wants to run it from scratch.

The guide must be available in:

```text
English
+
Hebrew
```

It must not rely on knowledge from the development conversations.

It should cover at minimum:

```text
prerequisites
→ cloning the GitHub repository
→ entering the project directory
→ creating .env from .env.example
→ required environment variables
→ providing a Twelve Data API key
→ starting Docker
→ starting PostgreSQL
→ building/running the pipeline
→ running one ticker
→ running multiple tickers
→ using --start-date
→ understanding local runtime files
→ stopping the project
→ starting it again later
→ common troubleshooting
```

It should also explain the PostgreSQL `5432` port conflict that can occur when multiple local copies of the project are running.

The intended outcome is:

```text
find repository on GitHub
→ follow documentation
→ configure local environment
→ run project successfully
```

The exact bilingual documentation structure can be chosen during Sprint 23, but both languages must be complete and easy to find.

---

# Next Action

Begin:

**Sprint 22 — Portfolio Demonstration**
