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

Next:

**Sprint 21 — CI/CD with GitHub Actions**

Planned after Sprint 21:

* Sprint 22 — Portfolio Demonstration
* Sprint 23 — Documentation & Final Polish

---

# Current System

The project is an end-to-end financial market data pipeline using:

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

Current stream configuration:

```text
source_name = twelve_data
interval = 1day
full_load_start_date = 2021-01-01
overlap_days = 3
symbols = selected dynamically
```

The system supports one or multiple tickers per CLI execution.

Processing remains sequential.

---

# Pipeline Orchestration

The reusable single-ticker orchestration boundary remains:

```python
run_pipeline(symbol)
```

It handles one ticker only:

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

Multi-asset execution remains outside this function.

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

CLI example:

```bash
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Docker example:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Ticker normalization:

```text
strip whitespace
→ uppercase
```

Duplicates are removed while preserving order.

Example:

```text
AAPL MSFT AAPL NVDA MSFT
→ AAPL MSFT NVDA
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

# Independent State Per Ticker

Pipeline state grain remains:

```text
source_name
+ symbol
+ interval
```

Therefore each ticker maintains independent progress.

Example:

```text
AAPL
→ existing state
→ incremental load

MSFT
→ existing state
→ incremental load

NVDA
→ no state
→ full load
```

A new ticker receives a full load.

An existing ticker receives an incremental load.

---

# Overlap and Watermark

Current overlap:

```text
overlap_days = 3
```

The overlap intentionally allows recent observations to be requested again so provider corrections can update existing rows through idempotent upserts.

Important invariant:

```text
historical rows may be corrected
but
pipeline watermark must never move backwards
```

The existing overlap/idempotency/state architecture remains unchanged.

---

# Historical Recovery

If a ticker has incomplete older history but already has a recent pipeline state, incremental execution will not automatically recover the missing history.

Current safe recovery:

```text
delete only that ticker's pipeline_state row
→ preserve existing staging and warehouse data
→ rerun ticker
→ full load begins from 2021-01-01
→ idempotent upserts merge existing/new observations
→ new pipeline state is saved
```

Deleting the full database is not required.

---

# Warehouse

Implemented:

* `dim_exchange`
* `dim_asset`
* `dim_date`
* `fact_daily_market_price`

Warehouse loading remains idempotent.

Current fact grain:

```text
one row per asset per trading date
```

The warehouse already supports multiple assets and required no schema redesign for multi-asset execution or scheduling.

---

# Pipeline Run History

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

For:

```text
AAPL MSFT NVDA
```

the system intentionally creates separate runs:

```text
run → AAPL
run → MSFT
run → NVDA
```

Scheduling does not introduce:

```text
batch parent run
scheduler run table
parent/child hierarchy
```

The database does not need to know whether execution was triggered manually or automatically.

---

# Analytics

Implemented analytics remain:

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

---

# Analytics Start Date

CLI option:

```bash
--start-date YYYY-MM-DD
```

This is an analytics argument.

It does not control the ETL full-load start date.

Example:

```bash
python -m src.main AAPL MSFT --start-date 2025-01-01
```

means both tickers calculate return-since analytics using the requested date.

The ETL full-load start remains:

```text
2021-01-01
```

---

# Sprint 20 — Simple Scheduling

Sprint 20 introduced automatic scheduled execution without changing the existing pipeline business logic.

Architecture:

```text
macOS launchd
→ run_scheduled_pipeline.sh
→ Docker Compose
→ existing multi-asset CLI
→ run_pipeline(symbol)
→ PostgreSQL / raw storage / analytics
```

The scheduler remains outside the Python business logic.

The pipeline itself does not know whether it was started:

```text
manually
through Docker
or
through launchd
```

---

# Scheduled Wrapper

Added:

```text
scripts/run_scheduled_pipeline.sh
```

The script:

```text
determines the project root
→ changes to the project root
→ defines a Docker-compatible PATH
→ creates runtime log directory
→ prevents overlapping scheduled executions
→ loads scheduling configuration from .env
→ invokes Docker Compose
→ preserves stdout/stderr
→ propagates process failure correctly
```

The script can be launched from outside the project directory because it resolves its own location before executing Docker Compose.

---

# Scheduling Configuration

Scheduling-specific configuration is stored through environment variables.

Current example:

```env
SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

The same variables are documented in:

```text
.env.example
```

The actual:

```text
.env
```

remains local and is ignored by Git.

Ticker configuration is therefore not hard-coded into `main.py`.

---

# Scheduler Choice

Several options were considered:

```text
local cron
cron → Docker Compose
scheduler inside pipeline container
separate scheduler container
Airflow
macOS launchd
```

Final implementation:

**macOS launchd → scheduled wrapper → Docker Compose**

Reasons:

```text
zero cost
simple workload
one daily pipeline
no DAG dependencies
no need for scheduler metadata database
no need for operational UI
no need for Airflow
reuse of existing Docker execution
minimal new architecture
```

Airflow was intentionally rejected because the current workload does not require:

```text
complex DAGs
task dependency management
backfills
scheduler metadata
Airflow UI
multi-step orchestration platform
```

---

# Scheduling Frequency

The configured schedule is:

```text
Tuesday–Saturday
05:00 local machine time
```

This corresponds to processing daily US market data after the previous trading day has completed.

Conceptually:

```text
Tuesday morning
→ Monday market data

Wednesday morning
→ Tuesday market data

...

Saturday morning
→ Friday market data
```

The scheduler does not implement an exchange holiday calendar.

The existing incremental/no-data behavior remains responsible for runs where no new market data is available.

---

# launchd

A local macOS LaunchAgent was created and tested through:

```text
~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

The LaunchAgent was verified with:

```bash
plutil -lint
```

and successfully loaded using:

```bash
launchctl bootstrap gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

Manual scheduler execution was successfully tested using:

```bash
launchctl kickstart -k \
  gui/$(id -u)/com.financialmarket.pipeline
```

The end-to-end scheduled run completed successfully.

Observed launchd result:

```text
runs > 0
last exit code = 0
```

The local LaunchAgent is currently intentionally **disabled** because the project does not need to consume API requests and produce runtime data every day.

It can be enabled again locally with:

```bash
launchctl bootstrap gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

It can be disabled with:

```bash
launchctl bootout gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

It can be triggered immediately while enabled with:

```bash
launchctl kickstart -k \
  gui/$(id -u)/com.financialmarket.pipeline
```

---

# Scheduler Portability

The LaunchAgent installed on the development Mac is machine-local.

A Git clone does **not** automatically install or activate scheduling.

This is intentional.

Current distinction:

```text
repository
→ contains scheduling capability

local macOS configuration
→ activates scheduling on one machine
```

A portable `launchd` template and polished setup instructions for another machine are intentionally deferred to:

**Sprint 23 — Documentation & Final Polish**

A future user should explicitly opt in to installing scheduling on their own machine.

---

# Scheduled Logs

The scheduled wrapper writes runtime output to:

```text
logs/scheduled_pipeline.log
```

The LaunchAgent also defines:

```text
logs/launchd.log
logs/launchd_error.log
```

The scheduled pipeline log contains the existing Python logging/output plus scheduled-run markers.

Example:

```text
Scheduled pipeline started.
...
Processing AAPL
...
Processing MSFT
...
Processing NVDA
...
Scheduled pipeline completed successfully.
```

`launchd_error.log` was empty after the successful end-to-end verification.

No new Python logging framework was introduced.

The existing application logging continues to use standard Python `logging`.

---

# Git Ignore

Runtime/local files remain outside version control.

Current relevant `.gitignore` entries:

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

Therefore:

```text
.env
runtime logs
raw API responses
Python caches
pytest cache
```

are not committed.

The scheduling script remains part of the repository.

---

# Overlap Protection

Scheduled execution must not start a second scheduled run while one is already active.

Implemented through a local lock directory:

```text
/tmp/financial_market_data_warehouse.lock
```

High-level behavior:

```text
scheduled run starts
→ create lock

another scheduled run starts
→ lock already exists
→ skip execution
→ exit successfully

original run finishes
→ lock removed
```

Cleanup uses a shell `trap`.

The lock protects scheduled-wrapper executions from each other.

It does not prevent a user from manually bypassing the wrapper and directly running:

```bash
python -m src.main ...
```

or:

```bash
docker compose run ...
```

This limitation is accepted because adding a global application-level lock would expand the scope beyond the scheduling layer.

---

# Automation Exit Codes

Sprint 20 improved the multi-asset CLI contract for automation.

Previously, a handled ticker failure could still allow `main()` to reach the end normally and return process exit code:

```text
0
```

even though one ticker failed.

Current behavior:

```text
AAPL → success
INVALIDTICKER → failure
MSFT → success
```

The system still processes later tickers.

However, `main()` records that at least one handled failure occurred.

After all requested symbols have been processed:

```text
no failures
→ exit code 0

one or more handled failures
→ exit code 1
```

This allows schedulers and future CI/automation tooling to correctly identify partial failure.

---

# Multi-Asset Failure Isolation

Current verified behavior:

```text
ticker failure
→ later tickers continue
```

For handled ticker-level failures such as an unsupported ticker:

```text
AAPL
→ success

INVALIDTICKER
→ failure

MSFT
→ still executes
```

At the end of the whole invocation:

```text
exit code = 1
```

A test was updated to protect both contracts:

```text
later tickers still run
+
process reports failure after completion
```

Unexpected exception behavior should continue to be reviewed separately if future requirements require broader CLI-level isolation.

---

# Job-Level Retry

No scheduler-level/job-level retry was added.

Reason:

The API client already implements retry behavior for transient failures:

```text
Timeout
ConnectionError
HTTP 429
HTTP 500
HTTP 502
HTTP 503
HTTP 504
```

with:

```text
maximum attempts = 3
exponential backoff
```

Retrying an entire scheduled job would add another retry layer and is not currently justified.

Safe reruns remain possible because of:

```text
idempotent upserts
overlap
independent state
watermark safety
```

---

# Manual Execution Remains Unchanged

Local manual execution remains available:

```bash
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Docker execution remains available:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Scheduling is an additional trigger.

It does not replace either existing execution method.

---

# Scheduling Operational Constraints

The implemented scheduler is local, not a hosted production scheduler.

For automatic execution to succeed:

```text
the Mac must be available
the user's macOS environment must be available
Docker must be available
the project must remain at the configured path
the local .env must exist
```

The solution should be understood as:

```text
zero-cost local automated scheduling
```

not:

```text
24/7 cloud-hosted production scheduling
```

This tradeoff is intentional because the project must remain zero-cost.

---

# Scheduling Verification

Sprint 20 was verified manually end-to-end.

Confirmed:

* scheduled wrapper works manually
* wrapper works when invoked outside the project directory
* `.env` scheduling configuration is loaded correctly
* Docker Compose is invoked successfully
* `AAPL`, `MSFT`, and `NVDA` process successfully
* overlap lock correctly skips a second scheduled invocation
* successful scheduled execution returns exit code `0`
* partial ticker failure returns exit code `1`
* later tickers continue after handled ticker failure
* scheduled output is written to logs
* `launchd` successfully invokes the wrapper
* `launchd_error.log` remains empty after successful execution
* full pytest suite passes

The local automatic schedule was then intentionally disabled after verification.

---

# Docker

Current architecture:

```text
Docker Compose
├── pipeline
└── PostgreSQL
```

The pipeline remains a short-lived batch container:

```text
start
→ execute
→ exit
```

The Dockerfile continues to use:

```dockerfile
CMD ["python", "-m", "src.main"]
```

No `ENTRYPOINT` change was made solely to shorten commands.

No scheduler was added inside the container.

---

# Reliability

Existing reliability behavior remains:

* HTTP/network retries
* exponential backoff
* structured logging
* pipeline run success/failure tracking
* no-data handling
* idempotent staging loads
* idempotent warehouse loads
* safe reruns
* independent ticker state
* watermark protection
* overlap-based correction handling

The existing transaction ownership architecture remains unchanged.

No transaction redesign was introduced during Sprint 20.

---

# Testing

The project has broad coverage across:

```text
API behavior
retries
logging
validation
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

Sprint 20 intentionally did not add artificial tests for `launchd` itself.

The scheduler integration was verified end-to-end on macOS.

The Python test suite passes after the Sprint 20 changes.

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

The project remains intentionally zero-cost.

---

# Key Architectural Decisions

Current decisions that should not be reopened without a clear reason:

1. `run_pipeline(symbol)` remains the single-ticker orchestration boundary.
2. Multi-asset processing remains sequential.
3. Duplicate requested tickers run only once per invocation.
4. Each ticker maintains independent pipeline state.
5. Each ticker receives an independent `pipeline_run`.
6. Historical provider corrections may update existing rows.
7. `overlap_days = 3` remains.
8. The pipeline watermark must never move backwards.
9. Analytics remain limited to the five meaningful existing features.
10. Docker does not change business logic.
11. Scheduling remains outside Python business logic.
12. Scheduling uses the existing Docker/CLI execution path.
13. No job-level retry is currently required.
14. Overlapping scheduled runs are skipped rather than queued or parallelized.
15. The local active schedule is intentionally disabled after verification.
16. Portable scheduler setup documentation is deferred to Sprint 23.
17. Airflow is not justified by the current workload.
18. The project must remain zero-cost.

---

# Next Sprint

## Sprint 21 — CI/CD with GitHub Actions

Goal:

Add a small professional CI workflow.

Target flow:

```text
git push / pull request
→ GitHub Actions
→ install dependencies
→ provide PostgreSQL test service if required
→ configure test environment
→ run pytest
→ PASS / FAIL
```

Sprint 21 should remain focused on CI.

It should not introduce:

```text
deployment
cloud hosting
AWS
CD infrastructure
Kubernetes
broad DevOps work
```

The purpose is to demonstrate that repository changes are automatically validated before integration.

---

# Remaining Roadmap

## Sprint 21 — CI/CD with GitHub Actions

Automated test validation on push / pull request.

## Sprint 22 — Portfolio Demonstration

Prepare a clear demonstration of the system's capabilities and end-to-end architecture.

## Sprint 23 — Documentation & Final Polish

Final repository cleanup and documentation.

Expected work includes:

```text
README
architecture explanation
setup instructions
manual execution
Docker execution
scheduled execution
portable launchd template/setup
enable/disable scheduler instructions
environment configuration
project structure
portfolio presentation
final cleanup
```

After Sprint 23, Project 3 should be considered complete.
