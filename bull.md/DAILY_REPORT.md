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

Next:

**Sprint 20 — Simple Scheduling**

Planned after Sprint 20:

* Sprint 21 — CI/CD with GitHub Actions
* Sprint 22 — Portfolio Demonstration
* Sprint 23 — Documentation & Final Polish

---

# Core Pipeline

Implemented end-to-end flow:

```text
Twelve Data API
→ raw response preservation
→ replay
→ transformation
→ validation
→ PostgreSQL staging
→ incremental upserts
→ warehouse dimensions
→ warehouse fact table
→ pipeline state
→ pipeline run completion
→ analytical SQL
→ user-facing analytics
```

Current stream configuration:

```text
source_name = twelve_data
interval = 1day
symbols = selected dynamically by the user
```

The system is no longer hard-coded to AAPL and can process multiple requested tickers in one CLI execution.

Processing remains sequential.

---

# Pipeline Orchestration Boundary

The reusable single-asset pipeline boundary remains:

```python
run_pipeline(symbol)
```

This function is responsible for one ticker only.

It continues to handle:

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
→ state saving
→ pipeline run success/failure
```

Sprint 19 deliberately did not change this boundary to accept a list of tickers.

Instead:

```text
multi-asset CLI orchestration
→ repeatedly calls run_pipeline(symbol)
```

This keeps the existing pipeline reusable and prevents duplicated business logic.

---

# Dynamic Ticker Execution

Ticker input is normalized before processing:

```text
strip whitespace
→ uppercase
```

Example:

```text
"  aapl  "
→ "AAPL"
```

The pipeline also retains normalization inside `run_pipeline(symbol)` so the reusable pipeline boundary remains safe when called independently of the CLI.

---

# Multi-Asset CLI

Sprint 19 changed the positional CLI argument from one ticker to one-or-more tickers.

Conceptually:

```python
parser.add_argument(
    "symbols",
    nargs="+",
)
```

`nargs="+"` means:

```text
one or more positional values
```

Example:

```bash
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

The parsed symbols are normalized into a list.

Example:

```text
aapl MSFT nvda
↓
AAPL MSFT NVDA
```

---

# Duplicate Ticker Handling

Duplicate requested symbols are removed before execution while preserving the user's original order.

Example:

```text
AAPL MSFT AAPL NVDA MSFT
```

becomes:

```text
AAPL MSFT NVDA
```

A ticker is therefore processed at most once during a single CLI execution.

This prevents unnecessary repeated API extraction, overlap processing, warehouse upserts, and duplicate analytics output.

---

# Sequential Multi-Asset Execution

Sprint 19 intentionally uses sequential processing only.

High-level behavior:

```text
user provides multiple symbols
        ↓
normalize symbols
        ↓
remove duplicates
        ↓
for each symbol in order:
        ↓
    run_pipeline(symbol)
        ↓
    retrieve exchange
        ↓
    calculate analytics
        ↓
    display analytics
```

Example:

```text
AAPL
→ pipeline
→ analytics

MSFT
→ pipeline
→ analytics

NVDA
→ pipeline
→ analytics
```

Not implemented:

```text
threading
multiprocessing
async execution
parallel API requests
concurrent database writes
```

Concurrency remains outside current project scope.

---

# Independent State Per Ticker

Pipeline state continues to be scoped by:

```text
source_name
+ symbol
+ interval
```

Therefore every ticker maintains independent incremental progress.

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

The multi-asset orchestration does not introduce shared asset state.

---

# Full vs Incremental Loading

Current configuration:

```text
full_load_start_date = 2021-01-01
overlap_days = 3
```

For each ticker independently:

```text
no pipeline state
→ full load

pipeline state exists
→ incremental load
```

The existing extraction planner remains responsible for this decision.

Sprint 19 did not add a second full/incremental decision mechanism.

---

# Overlap and Provider Corrections

The 3-day overlap window remains intentional.

Recent historical observations may be re-requested so provider corrections can update existing rows through idempotent upserts.

Important distinction:

```text
overlap
→ may retrieve and overwrite recent historical observations

pipeline watermark
→ represents furthest confirmed successful progress
→ cannot move backwards
```

Historical rows may legitimately be updated when newer provider information is received.

---

# Historical Data Recovery

If a ticker has incomplete historical data but already has a recent pipeline-state watermark, future executions correctly behave as incremental and will not automatically backfill the entire missing history.

Previously verified recovery procedure:

```text
delete only the affected ticker's pipeline_state row
→ keep staging and warehouse data
→ execute ticker again
→ no state exists
→ full load from 2021-01-01
→ idempotent upserts safely merge data
→ new state is saved
```

The database does not need to be deleted.

This demonstrates safe replay and recovery using the existing idempotent architecture.

---

# Warehouse

Implemented:

* `dim_exchange`
* `dim_asset`
* `dim_date`
* `fact_daily_market_price`

Warehouse loading remains idempotent.

The existing dimensional model already supports multiple assets, so Sprint 19 required no warehouse schema changes.

Current project scope remains:

```text
daily market data
single provider
multiple ticker symbols
```

Multiple intervals are not being introduced.

---

# Asset Exchange Lookup

Analytics require the asset's exchange.

The application retrieves it from the warehouse rather than relying on the latest extraction result.

High-level lookup:

```text
dim_asset
→ exchange_key
→ dim_exchange
→ exchange_name
```

This remains important because a successful incremental run may produce no newly inserted rows while historical warehouse data still exists.

---

# Analytical SQL

Five analytical features remain intentionally implemented:

1. `get_return_since_date(...)`
2. `get_moving_average_info(...)`
3. `get_daily_price_change(...)`
4. `get_distance_from_all_time_high(...)`
5. `get_rolling_volatility_info(...)`

Concepts practiced:

* CTEs
* aggregate functions
* `CASE`
* `FILTER`
* `ROW_NUMBER`
* `LAG`
* window functions
* rolling windows
* `STDDEV_SAMP`
* trading-row versus calendar-day reasoning

Decision:

Do not add analytics merely to increase feature count.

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

High-level flow:

```text
get_market_analytics(...)
        ↓
get_return_since_date(...)
get_moving_average_info(...)
get_daily_price_change(...)
get_distance_from_all_time_high(...)
get_rolling_volatility_info(...)
        ↓
MarketAnalytics
```

This prevents the application entry point from coordinating five analytical functions individually.

Sprint 19 reused this layer unchanged for each ticker.

---

# `--start-date`

The CLI accepts:

```bash
--start-date YYYY-MM-DD
```

Important distinction:

`--start-date` is currently an **analytics argument**, not the ETL full-load start date.

Example:

```bash
python -m src.main AAPL MSFT --start-date 2025-01-01
```

means:

```text
process AAPL pipeline
→ calculate AAPL return since 2025-01-01

process MSFT pipeline
→ calculate MSFT return since 2025-01-01
```

The same requested analytical start date applies to all symbols in the execution.

The pipeline's full-load start remains:

```text
2021-01-01
```

---

# User-Facing Analytics Output

After each successful ticker pipeline execution, the CLI displays its analytics.

Displayed information includes:

* latest daily price change
* latest price
* previous close
* return since selected date
* 20-day moving average
* 50-day moving average
* 100-day moving average
* 150-day moving average
* 200-day moving average
* above/below moving-average status
* all-time high
* distance from all-time high
* 20-day rolling volatility

Sprint 19 added clearer separation between tickers.

Conceptually:

```text
==================================================
Processing AAPL
==================================================

=== AAPL Analytics ===
...

==================================================
Processing MSFT
==================================================

=== MSFT Analytics ===
...
```

The presentation layer remains in `main.py`.

Analytical SQL functions remain responsible only for retrieving/calculating data.

---

# Insufficient Historical Data

Some analytics require minimum historical depth.

Examples:

```text
20-day moving average
→ at least 20 observations

200-day moving average
→ at least 200 observations

20-day volatility
→ sufficient return history
```

Unavailable analytical values are displayed as:

```text
N/A
```

rather than causing formatting failures.

---

# Multi-Asset Failure Handling

Sprint 19 introduced explicit partial-failure behavior.

Decision:

```text
one ticker fails
→ record/handle its failure
→ show readable error
→ continue to the next ticker
```

Example:

```text
AAPL
→ success

BAD
→ failure

MSFT
→ still executes
```

This is handled at the multi-ticker orchestration layer.

`run_pipeline(symbol)` itself retains its existing responsibility:

```text
ticker pipeline fails
→ mark its pipeline run failed
→ raise the exception
```

The outer sequential loop decides whether execution continues.

This separation keeps single-ticker pipeline semantics unchanged.

---

# Invalid Ticker Handling

Invalid or unsupported ticker errors use the existing `TwelveDataHTTPError` handling path.

Expected behavior:

```text
invalid ticker
→ pipeline run fails
→ concise user-facing error
→ next requested ticker continues
```

Unexpected failures retain diagnostic logging behavior.

Important distinction:

```text
expected invalid/unsupported ticker
→ user-friendly message

unexpected application failure
→ diagnostic logging / traceback behavior
```

---

# Pipeline Run History

Sprint 19 did not introduce a batch-run data model.

Each ticker execution continues to create its own pipeline run.

Example:

```text
CLI execution:
AAPL MSFT NVDA

pipeline_runs:
run 101 → AAPL
run 102 → MSFT
run 103 → NVDA
```

Not introduced:

```text
parent batch run
child run hierarchy
batch status
batch-level partial-success schema
```

This avoids unnecessary architecture.

A CLI execution containing several tickers does not need to equal one database pipeline run.

---

# Reliability, Retries, Logging, and Observability

Implemented:

* retry on `Timeout`
* retry on `ConnectionError`
* retry on HTTP `429`
* retry on HTTP `500`
* retry on HTTP `502`
* retry on HTTP `503`
* retry on HTTP `504`
* exponential backoff
* no retry for permanent failures such as HTTP `401`
* structured logging using Python `logging`
* retry warnings
* success observability
* failure observability using `logger.exception`
* no-data observability
* `pytest caplog` coverage
* user-facing expected error handling

Transaction boundaries were reviewed.

Decision remains:

**Do not perform transaction ownership refactor now.**

Reason:

The current system already has strong recovery characteristics through:

```text
idempotent upserts
overlap extraction
safe reruns
pipeline state
```

A broad transaction redesign is not justified for the current project scope.

---

# Sprint 16 — Testing Gaps

Completed a focused testing-gap analysis.

Added only high-value tests around orchestration and state safety.

Important behaviors protected:

```text
successful run
→ state advances only to confirmed stored data

failed run
→ state does not advance

no-data / no-work
→ zero-row success path
→ state does not advance

older watermark
→ cannot replace a newer watermark
```

The tests deliberately avoided duplicating lower-level coverage already present elsewhere.

---

# Sprint 17 — Containerize the Pipeline

Implemented Docker support for:

```text
Python pipeline
+
PostgreSQL
```

through Docker Compose.

Added:

* Dockerfile
* `.dockerignore`
* Compose pipeline service
* Compose PostgreSQL service
* database health check
* environment-based runtime configuration
* `.env.example`
* persistent PostgreSQL volume
* persistent raw-response storage

Docker does not change pipeline business logic.

The pipeline container is intentionally a short-lived batch process:

```text
start
→ execute pipeline
→ exit
```

---

# Docker Execution

The current Dockerfile uses:

```text
CMD ["python", "-m", "src.main"]
```

rather than `ENTRYPOINT`.

Therefore the working explicit execution format is:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT --start-date 2025-01-01
```

After source changes, the image can be rebuilt and run using:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT --start-date 2025-01-01
```

Equivalent single-line command:

```bash
docker compose run --rm --build pipeline python -m src.main AAPL MSFT --start-date 2025-01-01
```

No Dockerfile change was made merely to shorten this command.

---

# Sprint 18 — Dynamic Ticker + User-Facing Analytics

Sprint 18 removed the hard-coded AAPL dependency.

Implemented:

* `run_pipeline(symbol)` orchestration boundary
* CLI with `argparse`
* dynamic ticker input
* ticker normalization
* new ticker → full load
* existing ticker → incremental load
* independent ticker state
* warehouse exchange lookup
* `MarketAnalytics`
* `get_market_analytics(...)`
* reuse of existing five analytical SQL functions
* user-facing analytics output
* safe `None` handling
* friendly invalid/unsupported ticker handling

Verified locally and through Docker.

---

# Sprint 18 Tests

Added focused tests for:

* ticker normalization
* new ticker → full-load behavior
* existing ticker → incremental behavior
* unified analytics aggregation

The existing extraction planner remained responsible for the actual full/incremental calculation.

No duplicate decision logic was introduced.

---

# Sprint 19 — Multi-Asset Sequential Execution

## Goal

Allow the user to provide multiple tickers in one CLI execution while reusing the existing single-ticker pipeline.

## Implemented

### Multiple positional tickers

CLI now accepts:

```bash
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

### Normalization

Each requested symbol is normalized:

```text
strip()
upper()
```

### Duplicate removal

Duplicate symbols are removed while preserving order.

### Sequential processing

Symbols are processed one at a time.

No concurrency was introduced.

### Existing pipeline reuse

Every ticker uses:

```python
run_pipeline(symbol)
```

The pipeline was not rewritten to accept collections.

### Independent full/incremental behavior

Each ticker independently uses its own pipeline state.

### Shared analytics start date

The same CLI `--start-date` is used for each ticker's analytics.

### Failure isolation

One failed ticker does not prevent later tickers from running.

### Clear output separation

Each ticker's processing and analytics are visually separated in the CLI.

### Pipeline run history

Each ticker continues to create a separate pipeline run.

No batch-run schema was introduced.

---

# Sprint 19 Tests

Added focused tests for the new orchestration behavior.

## Multiple Symbols Sequentially

Verified:

```text
input:
AAPL MSFT NVDA

calls:
run_pipeline("AAPL")
run_pipeline("MSFT")
run_pipeline("NVDA")
```

and verified the order is preserved.

## Duplicate Symbols

Verified input such as:

```text
aapl MSFT AAPL msft
```

results in processing only:

```text
AAPL
MSFT
```

once each.

## Continue After Failure

Verified:

```text
AAPL → success
BAD → TwelveDataHTTPError
MSFT → success
```

and confirmed MSFT is still processed after the failure.

## Shared Start Date

Verified:

```bash
AAPL MSFT --start-date 2025-01-01
```

passes:

```python
date(2025, 1, 1)
```

to analytics for both assets.

---

# Sprint 19 Manual Verification

Verified local multi-asset execution.

Example:

```bash
python -m src.main AAPL MSFT --start-date 2025-01-01
```

Verified duplicate handling:

```bash
python -m src.main AAPL MSFT AAPL --start-date 2025-01-01
```

AAPL is processed once.

---

# Sprint 19 Docker Verification

Initially, Docker still used an older image and therefore exposed the previous single-symbol CLI.

The image was rebuilt.

Verified working execution:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT AAPL --start-date 2025-01-01
```

The rebuilt container correctly uses the multi-symbol CLI and duplicate removal behavior.

This confirmed that Sprint 19 works both locally and inside Docker.

---

# Sprint 19 Result

Sprint 19 is complete.

The execution model is now:

```text
CLI
↓
multiple requested tickers
↓
normalize
↓
remove duplicates
↓
process sequentially
    ↓
    run_pipeline(symbol)
        ↓
        independent state
        ↓
        full or incremental
        ↓
        ETL + warehouse
    ↓
    exchange lookup
    ↓
    existing analytics
    ↓
    user-facing output
↓
continue even if one ticker has an expected failure
```

Important properties:

* multiple tickers per CLI execution
* sequential processing only
* no duplicated pipeline logic
* independent state per ticker
* independent full/incremental decisions
* overlap behavior preserved
* same analytical start date per execution
* duplicate symbols skipped
* one ticker failure does not stop later tickers
* separate pipeline run history per ticker
* analytics reused unchanged
* Docker execution verified
* focused tests added

No unnecessary architecture was introduced.

---

# Current Important Decisions

* Keep Twelve Data as the provider.
* Keep daily market data.
* Preserve raw API responses.
* Maintain idempotent staging and warehouse upserts.
* Keep `overlap_days = 3`.
* Allow historical rows to be updated by newer provider corrections.
* Never move the pipeline watermark backwards.
* Maintain independent state per ticker.
* Keep five meaningful analytical features only.
* Reuse existing analytics instead of adding features for quantity.
* Keep `run_pipeline(symbol)` as the single-ticker orchestration boundary.
* Multi-asset execution remains sequential.
* Duplicate symbols should execute only once per CLI invocation.
* One ticker failure should not stop later tickers.
* Pipeline runs remain one run per ticker.
* Do not introduce batch-run hierarchy.
* Do not perform transaction ownership refactor now.
* Docker must not alter pipeline business logic.
* Do not introduce concurrency.
* Do not introduce threading.
* Do not introduce multiprocessing.
* Do not introduce async execution.
* Do not introduce parallel API calls.
* Do not introduce Kubernetes.
* Do not build a web application.
* Do not build a frontend.
* Use Airflow only if later requirements genuinely justify it.
* Keep the project focused on transferable Data Engineering concepts.

---

# Cloud / AWS Decision

A possible Cloud Fundamentals sprint was considered.

The proposed idea was to move the raw JSON storage layer from the local filesystem to an object-storage service such as Amazon S3.

This would have provided experience with:

```text
object storage
buckets
object keys
cloud credentials
IAM
least privilege
Python cloud SDKs
```

However, the project has a strict requirement:

**The project must remain zero-cost and must not introduce even a small possibility of a cloud charge.**

Therefore:

**Do not add an AWS / paid-cloud sprint to this project.**

This is an intentional scope decision, not an overlooked feature.

Do not introduce:

* AWS S3
* EC2
* RDS
* ECS
* Lambda
* Redshift
* Glue
* paid Azure resources
* paid GCP resources
* any other service that could create a charge

Cloud fundamentals may be learned later in a different project or through a genuinely zero-cost environment.

The absence of cloud infrastructure does not justify replacing it with unnecessary local emulation simply to claim cloud experience.

---

# CI/CD Decision

A new sprint has been intentionally added to the roadmap:

**Sprint 21 — CI/CD with GitHub Actions**

Reason:

The project already has a meaningful automated test suite, Docker support, PostgreSQL integration and a Git repository.

The next useful engineering step after scheduling is to make those tests run automatically when the repository changes.

High-level goal:

```text
git push / pull request
        ↓
GitHub Actions
        ↓
create clean Python environment
        ↓
install dependencies
        ↓
start test dependencies if required
        ↓
run pytest
        ↓
PASS / FAIL visible in GitHub
```

This adds practical experience with:

* Continuous Integration
* GitHub Actions
* workflow configuration
* CI triggers
* clean runners
* dependency installation
* automated test enforcement
* environment variables in CI
* PostgreSQL service containers if required
* repository quality checks

Sprint 21 should remain focused on CI.

It should not become a broad DevOps project.

---

# Remaining Roadmap

## Sprint 20 — Simple Scheduling

### Goal

Add automatic scheduled execution without changing the existing pipeline business logic.

Scheduling should be intentionally small.

The objective is to demonstrate that the pipeline can operate as a recurring job rather than only through manual CLI execution.

Expected direction:

```text
simple scheduler
        ↓
existing CLI / Docker command
        ↓
multiple tickers
        ↓
existing sequential execution
        ↓
existing ticker-specific state
        ↓
incremental processing
```

### Questions to Resolve

Before implementation:

```text
what scheduling mechanism should be used?
which tickers should scheduled runs process?
how frequently should the job execute?
which timezone should define the schedule?
should scheduling happen inside or outside Docker?
how should logs from scheduled runs be inspected?
how should manual execution remain available?
is an additional job-level retry policy necessary?
how should overlapping scheduled executions be prevented?
```

Use the simplest appropriate scheduling solution.

### Airflow

Airflow is not the default choice.

It should only be introduced if the project genuinely needs concepts such as:

```text
DAGs
task dependencies
scheduler metadata
backfills
operational UI
workflow orchestration
```

The current project contains one main pipeline with sequential ticker processing.

Therefore a simpler scheduling mechanism is likely more appropriate.

### Existing Foundations

The system already provides strong foundations for recurring execution:

```text
incremental extraction
idempotent upserts
overlap
safe reruns
pipeline run history
ticker-specific state
multi-asset CLI
Docker execution
logging
```

### Scope

Keep Sprint 20 small.

Do not turn scheduling into a large infrastructure sprint.

Estimated purpose:

Demonstrate recurring operation and learn basic job scheduling concepts.

---

## Sprint 21 — CI/CD with GitHub Actions

### Goal

Automatically validate the repository whenever relevant code changes are pushed or submitted through a pull request.

The objective is:

```text
code change
↓
GitHub
↓
automatic test environment
↓
pytest
↓
visible PASS / FAIL
```

### Phase 1 — Basic CI

Create a GitHub Actions workflow that:

* checks out the repository
* configures Python
* installs project dependencies
* runs the test suite
* fails automatically when tests fail
* succeeds automatically when tests pass

Expected repository addition:

```text
.github/
└── workflows/
    └── tests.yml
```

### Phase 2 — PostgreSQL Test Support

If the existing test suite requires a real PostgreSQL instance, configure a PostgreSQL service for the CI job.

Conceptually:

```text
GitHub Actions runner
├── Python application/tests
└── PostgreSQL service
```

The CI environment should provide only test configuration.

No production credentials should be required.

### Environment Variables

Learn how CI provides configuration without committing secrets.

Relevant concepts:

```text
environment variables
test credentials
repository secrets only when genuinely required
configuration separation
```

For local/test database credentials, prefer safe test-only values where possible rather than unnecessary secret management.

### CI Triggers

Initial triggers should remain simple.

Likely candidates:

```text
push
pull_request
```

Manual workflow triggering may be considered if useful.

### Expected Result

Every relevant repository change should have an automatic status:

```text
✓ tests passed
```

or:

```text
✗ tests failed
```

This proves that tests are not only present but automatically enforced.

### Optional

A CI status badge may later be added to the README during documentation polish.

### Do Not Add

Sprint 21 should not include:

* automatic production deployment
* cloud deployment
* Jenkins
* Kubernetes
* complex release pipelines
* artifact registries unless genuinely required
* unnecessary DevOps tooling
* infrastructure-as-code expansion

The goal is **CI**, not a complete enterprise delivery platform.

---

## Sprint 22 — Portfolio Demonstration

Prepare a clear demonstration of the completed system.

Expected deliverables:

* architecture diagram
* warehouse/schema diagram
* full-load example
* incremental-load example
* overlap/provider-correction explanation
* retry/failure example
* dynamic ticker example
* multi-asset execution example
* analytical SQL output
* Docker execution example
* scheduled execution example
* CI/CD demonstration
* explanation of important design decisions

The focus should be:

```text
what problem existed
→ what was built
→ why it was designed this way
→ what engineering guarantees it provides
```

Do not merely list technologies.

The portfolio demonstration should make it easy for another engineer or interviewer to understand the system quickly.

---

## Sprint 23 — Documentation & Final Polish

Final project preparation.

Expected work:

* professional README
* project overview
* architecture explanation
* pipeline flow
* setup instructions
* environment-variable documentation
* local execution commands
* Docker execution commands
* multi-asset CLI examples
* scheduling instructions
* CI/CD explanation
* database schema explanation
* analytical SQL explanation
* incremental-loading explanation
* overlap/provider-correction explanation
* retry and failure-handling explanation
* design decisions
* tradeoffs
* known limitations
* explicit non-goals
* clean-environment verification
* repository cleanup
* final test run
* final CI verification
* final portfolio-ready presentation

The project should finish after this sprint unless a real missing requirement is discovered.

Do not continue adding technologies only to increase the technology list.

---

# Technologies Intentionally Not Added

The following technologies may be useful Data Engineering skills, but are intentionally not being forced into this project:

## Kafka / Streaming

Not justified because the project processes daily market data rather than a genuine event-streaming workload.

## Spark

Not justified by the current dataset size or processing requirements.

Distributed computation would add complexity without solving a real project problem.

## dbt

Relevant technology, but introducing it now would overlap heavily with warehouse transformation and analytical SQL work already implemented manually.

Better suited for a future project designed around analytics engineering.

## Airflow

Relevant orchestration technology, but likely excessive for one primary recurring pipeline with sequential multi-asset processing.

May be learned in a future project with multiple dependent workflows.

## Kubernetes

No current operational requirement justifies container orchestration.

## Cloud Infrastructure

Intentionally excluded due to the zero-cost constraint.

---

# Learning Strategy Going Forward

The remaining project work should optimize for:

```text
transferable concept
+
real project need
+
reasonable implementation size
```

Avoid:

```text
technology for technology's sake
```

The project already demonstrates significant Data Engineering depth.

Remaining additions should improve operational maturity, reproducibility and presentation.

---

# Current Project Coverage

The project now covers:

```text
Python
API ingestion
raw data preservation
transformation
validation
PostgreSQL
SQL
staging
idempotent loading
incremental extraction
watermarks
overlap
provider corrections
pipeline state
pipeline run history
dimensional modeling
analytical SQL
window functions
retries
exponential backoff
logging
observability
testing
failure handling
Docker
environment configuration
dynamic ticker execution
multi-asset sequential execution
```

Planned remaining learning areas:

```text
basic scheduling
CI/CD
portfolio communication
technical documentation
```

This is considered sufficient scope for Project 3.

---

# Current Project Assessment

The core Data Engineering system is already built.

The difficult core engineering areas are complete:

```text
API ingestion
raw layer
transformation
validation
PostgreSQL
staging
incremental loading
state management
idempotency
correction handling
warehouse modeling
analytical SQL
retries
logging
observability
testing
Docker
dynamic ticker execution
multi-asset execution
```

Remaining work is primarily:

```text
operational scheduling
automated CI validation
portfolio demonstration
documentation
final polish
```

The project should remain focused and avoid unnecessary architectural expansion.

---

# Next Session

Begin:

**Sprint 20 — Simple Scheduling**

Primary goal:

Run the existing multi-asset pipeline automatically on a defined schedule without changing its business logic.

Before implementation:

1. inspect the current repository and code
2. inspect Dockerfile
3. inspect `docker-compose.yml`
4. inspect the final Sprint 19 `main.py`
5. read `PROJECT_STATE.md`
6. read `DAILY_REPORT.md`
7. read `PROJECT_3_PLAN.md`
8. confirm current manual CLI behavior
9. confirm current Docker execution
10. compare simple scheduling approaches
11. decide which tickers scheduled runs should process
12. decide execution frequency
13. decide execution time
14. decide timezone
15. decide whether the scheduler should invoke Docker or local Python
16. preserve manual CLI execution
17. preserve ticker-specific state
18. preserve safe reruns and overlap
19. determine how scheduled logs will be inspected
20. determine whether job-level retry is actually necessary
21. prevent overlapping scheduled executions if appropriate

Do not begin:

* concurrency
* threading
* multiprocessing
* async pipeline execution
* parallel API calls
* paid cloud infrastructure
* AWS
* Kubernetes
* web application
* frontend
* new analytics
* broad pipeline refactor
* transaction redesign
* batch-run hierarchy

Airflow remains optional and should only be used if its orchestration features are genuinely justified.

---

# Session After Sprint 20

Begin:

**Sprint 21 — CI/CD with GitHub Actions**

Primary goal:

Automatically run the existing test suite on repository changes.

Before implementation:

1. inspect the complete current test suite
2. identify which tests require PostgreSQL
3. inspect `requirements.txt`
4. inspect `pytest.ini`
5. inspect environment-variable requirements
6. determine the minimum GitHub Actions workflow
7. configure a clean Python runner
8. install dependencies
9. configure PostgreSQL service if required
10. run `pytest`
11. confirm failure behavior
12. confirm successful workflow status in GitHub

Do not add deployment.

Do not add paid cloud infrastructure.

Do not expand the sprint beyond CI unless a concrete requirement appears.
