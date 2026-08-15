# PROJECT_STATE.md

## Project

Project 3 — Financial Market Data Warehouse

## Last Updated

2026-08-15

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
* Sprint 12 — Warehouse Modeling and Loading
* Sprint 13 — Analytical SQL
* Reliability, Retries, Logging, and Observability
* Sprint 16 — Testing Gaps
* Sprint 17 — Containerize the Pipeline
* Sprint 18 — Dynamic Ticker + User-Facing Analytics
* Sprint 19 — Multi-Asset Sequential Execution

Current next sprint:

**Sprint 20 — Simple Scheduling**

Planned after Sprint 20:

* Sprint 21 — CI/CD with GitHub Actions
* Sprint 22 — Portfolio Demonstration
* Sprint 23 — Documentation & Final Polish

---

# Current Project Goal

Build a portfolio-ready Financial Market Data Warehouse that demonstrates practical Data Engineering concepts through a complete ETL/ELT system.

The system currently supports:

```text id="ps01"
multiple stock tickers
→ API extraction
→ raw response preservation
→ transformation
→ validation
→ PostgreSQL staging
→ idempotent upserts
→ dimensional warehouse loading
→ ticker-specific pipeline state
→ incremental extraction
→ correction overlap
→ pipeline run history
→ analytical SQL
→ CLI analytics
→ Docker execution
→ sequential multi-asset execution
```

The next operational step is to make this pipeline executable automatically on a simple schedule.

After scheduling, the project will add automated CI validation through GitHub Actions.

---

# Current Architecture

High-level flow:

```text id="ps02"
User / CLI
    ↓
multiple ticker symbols
    ↓
normalize + deduplicate
    ↓
for each ticker sequentially
    ↓
run_pipeline(symbol)
    ↓
database connection check
    ↓
database initialization
    ↓
pipeline state lookup
    ↓
extraction planning
    ↓
Twelve Data API
    ↓
raw response storage
    ↓
raw response reload
    ↓
transformation
    ↓
validation
    ↓
staging upsert
    ↓
warehouse dimensions
    ↓
warehouse fact table
    ↓
latest stored date
    ↓
pipeline state update
    ↓
pipeline run completion
    ↓
exchange lookup
    ↓
analytics aggregation
    ↓
CLI output
```

Future operational layers:

```text id="ps03"
scheduler
→ existing CLI / Docker execution

GitHub Actions
→ automated test validation
```

These layers should reuse the existing application rather than redesigning its business logic.

---

# Main Runtime Boundary

The main reusable pipeline function is:

```python id="ps04"
run_pipeline(symbol)
```

This function represents one ticker execution only.

It should remain independent of multi-asset orchestration.

Responsibilities include:

* ticker normalization
* database connectivity
* database initialization
* state lookup
* extraction planning
* API request
* raw response storage
* raw response replay
* transformation
* validation
* staging loading
* warehouse loading
* latest stored date lookup
* state advancement
* pipeline run success/failure tracking

Multi-asset execution happens outside this function.

Scheduling should also reuse this existing execution path indirectly through the CLI or application entry point.

---

# CLI

The application uses `argparse`.

Current expected local execution:

```bash id="ps05"
python -m src.main AAPL --start-date 2025-01-01
```

Multiple tickers are supported:

```bash id="ps06"
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

The positional ticker argument uses:

```python id="ps07"
nargs="+"
```

meaning one or more ticker symbols.

---

# Symbol Normalization

Requested ticker symbols are normalized using:

```text id="ps08"
strip whitespace
→ uppercase
```

Example:

```text id="ps09"
" aapl "
→ "AAPL"
```

Normalization exists both at the CLI orchestration level and inside `run_pipeline(symbol)`.

This duplication is acceptable for now because `run_pipeline(symbol)` should remain safe if used outside the CLI.

No refactor is currently required.

---

# Duplicate Symbol Handling

Duplicate requested tickers are removed before execution while preserving order.

Example:

```text id="ps10"
AAPL MSFT AAPL NVDA MSFT
```

becomes:

```text id="ps11"
AAPL MSFT NVDA
```

A ticker therefore executes once per CLI invocation.

This prevents redundant:

* API extraction
* overlap extraction
* database upserts
* analytics calculation
* analytics output

---

# Multi-Asset Execution

Sprint 19 introduced multi-asset execution.

Current behavior:

```text id="ps12"
symbols requested
    ↓
normalize
    ↓
remove duplicates
    ↓
for symbol in symbols:
    run_pipeline(symbol)
    get exchange
    calculate analytics
    print analytics
```

Execution is intentionally sequential.

Not implemented:

* concurrency
* threading
* multiprocessing
* async processing
* parallel API requests
* parallel database writes

---

# Failure Handling Across Multiple Tickers

Failure policy:

```text id="ps13"
ticker fails
→ handle its failure
→ continue to next ticker
```

Example:

```text id="ps14"
AAPL
→ success

BAD
→ failure

MSFT
→ still executes
```

`run_pipeline(symbol)` itself still owns the responsibility to:

```text id="ps15"
mark failed pipeline run
→ raise the exception
```

The outer CLI loop decides whether processing continues.

This separation is intentional.

---

# Pipeline Run History

Each ticker execution continues to create an independent pipeline run.

Example:

```text id="ps16"
CLI execution:
AAPL MSFT NVDA

database:
run 201 → AAPL
run 202 → MSFT
run 203 → NVDA
```

No batch-level run model exists.

Not implemented:

* parent batch run
* child pipeline runs
* batch status
* batch-level partial success
* batch metadata

This remains unnecessary complexity for the current project.

---

# Provider

Current provider:

```text id="ps17"
Twelve Data
```

Current market-data interval:

```text id="ps18"
1day
```

The project stays with one provider and one interval.

No provider abstraction expansion is planned unless a real requirement later justifies it.

---

# Current Full Load Configuration

Full-load start date:

```text id="ps19"
2021-01-01
```

For a ticker with no stored pipeline state:

```text id="ps20"
full load
→ start at 2021-01-01
```

For a ticker with existing state:

```text id="ps21"
incremental load
```

This decision remains inside the existing extraction planner.

---

# Incremental Extraction

Incremental loading uses ticker-specific pipeline state.

State is scoped by:

```text id="ps22"
source_name
symbol
interval
```

Therefore:

```text id="ps23"
AAPL state
≠
MSFT state
```

Each symbol progresses independently.

---

# Overlap

Current overlap:

```text id="ps24"
overlap_days = 3
```

Purpose:

Allow recent provider corrections to be re-fetched and merged.

Expected behavior:

```text id="ps25"
stored latest date
→ subtract overlap
→ request recent overlapping period
→ upsert corrected rows if needed
```

This remains a deliberate project decision.

---

# Historical Corrections

The system explicitly allows previously stored historical rows to be updated.

Reason:

Market-data providers can revise recent observations.

Therefore:

```text id="ps26"
same business key
+ newer provider data
→ existing row may be updated
```

This is compatible with the current idempotent upsert architecture.

---

# Watermark Rule

Critical invariant:

**Pipeline watermark must never move backwards.**

Overlap may request older rows, but saved pipeline progress must continue to represent the furthest successfully confirmed point.

Example:

```text id="ps27"
current watermark = 2026-08-14
overlap request starts = 2026-08-11
```

The new saved watermark must not become:

```text id="ps28"
2026-08-11
```

It must remain at least:

```text id="ps29"
2026-08-14
```

unless later successfully processed data advances it further.

---

# Historical Backfill Recovery

If a ticker already has a recent state but incomplete older history, incremental logic will not automatically recover the missing history.

Current recovery approach:

```text id="ps30"
remove only that ticker's pipeline_state row
→ keep existing warehouse data
→ rerun ticker
→ full extraction starts from 2021-01-01
→ idempotent upserts merge safely
→ state is recreated
```

No full database deletion is required.

---

# Raw Data Layer

Raw API responses are preserved before transformation.

Purpose:

* auditability
* reproducibility
* debugging
* replay
* future reprocessing

General flow:

```text id="ps31"
API response
→ save raw JSON
→ reload raw JSON
→ transform
```

Raw storage remains part of the architecture.

The raw layer remains local/persisted through the current project setup.

No cloud object storage will be introduced in this project.

---

# Transformation

API observations are transformed into the project market-price model.

Current normalized record includes fields such as:

* source name
* symbol
* interval
* currency
* exchange
* price date
* open
* high
* low
* close
* volume
* captured time
* raw file path

Transformation remains separate from extraction and loading.

---

# Validation

Implemented validation includes checks for:

* negative prices
* negative volume
* invalid OHLC relationships
* future dates
* duplicate records

Invalid records are rejected before normal loading.

Validation remains a dedicated pipeline stage.

---

# PostgreSQL Staging

Staging supports idempotent insert/update behavior.

Repeated execution does not blindly duplicate observations.

Business keys are used so later provider corrections can safely update existing records.

This behavior is essential for:

* overlap
* reruns
* recovery
* scheduled execution

---

# Warehouse Model

Current warehouse model:

```text id="ps32"
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

The model already supports multiple ticker symbols.

Sprint 19 therefore required no warehouse schema changes.

---

# `dim_exchange`

Purpose:

Store normalized exchange information.

Loading is idempotent.

Existing exchange rows are reused.

---

# `dim_asset`

Purpose:

Represent a market asset/ticker.

Contains ticker-related metadata and exchange relationship.

Existing assets are reused.

Metadata such as currency may be updated when appropriate.

---

# `dim_date`

Purpose:

Date dimension for warehouse analytical queries.

Uses deterministic date keys such as:

```text id="ps33"
YYYYMMDD
```

Example:

```text id="ps34"
2026-08-15
→ 20260815
```

Loading is idempotent.

---

# `fact_daily_market_price`

Stores daily market-price facts linked to warehouse dimensions.

Supports idempotent insert/update behavior.

Historical rows may update when provider corrections arrive.

---

# Analytical SQL

Current analytical functions:

1. `get_return_since_date(...)`
2. `get_moving_average_info(...)`
3. `get_daily_price_change(...)`
4. `get_distance_from_all_time_high(...)`
5. `get_rolling_volatility_info(...)`

No additional analytics are currently planned.

Decision:

Do not add analytical features only to increase feature count.

---

# SQL Concepts Covered

The analytical layer demonstrates:

* joins
* CTEs
* aggregates
* `CASE`
* `FILTER`
* ordering
* `ROW_NUMBER`
* `LAG`
* window functions
* rolling windows
* `STDDEV_SAMP`
* latest-row logic
* previous-row logic
* trading-row versus calendar-day reasoning

---

# Unified Analytics Object

Implemented:

```python id="ps35"
@dataclass
class MarketAnalytics:
    ...
```

and:

```python id="ps36"
get_market_analytics(...)
```

Purpose:

Provide one application-facing analytics call instead of coordinating five independent analytics functions inside `main()`.

High-level flow:

```text id="ps37"
get_market_analytics(...)
    ↓
five existing analytics queries
    ↓
MarketAnalytics
```

---

# Exchange Lookup

Analytics require an exchange.

The exchange is retrieved from the warehouse using existing asset metadata.

High-level relationship:

```text id="ps38"
symbol
→ dim_asset
→ exchange_key
→ dim_exchange
→ exchange name
```

This lookup happens after the pipeline execution and before analytics calculation.

---

# Analytics Start Date

CLI option:

```bash id="ps39"
--start-date YYYY-MM-DD
```

Current meaning:

**Analytics calculation start date.**

It does not control the ETL full-load start date.

Example:

```bash id="ps40"
python -m src.main AAPL MSFT --start-date 2025-01-01
```

means both ticker analytics use:

```text id="ps41"
2025-01-01
```

for `get_return_since_date(...)`.

The ETL full-load start remains:

```text id="ps42"
2021-01-01
```

---

# User-Facing Output

The CLI displays analytics after each ticker finishes.

Output includes:

* latest close
* previous close
* daily absolute change
* daily percentage change
* return since selected date
* moving averages
* above/below moving averages
* all-time high
* distance from all-time high
* days since high
* rolling volatility

Unavailable metrics are shown safely rather than crashing the application.

---

# Insufficient Data Handling

Some analytical metrics require minimum observation counts.

Examples:

```text id="ps43"
20-day MA
→ needs sufficient rows

200-day MA
→ needs approximately 200 trading observations

rolling volatility
→ requires sufficient return history
```

When data is insufficient:

```text id="ps44"
None
→ displayed as N/A
```

This is expected behavior.

---

# Reliability

Implemented retry behavior for transient failures.

Retryable:

* timeout
* connection error
* HTTP 429
* HTTP 500
* HTTP 502
* HTTP 503
* HTTP 504

Not all failures are retried.

Permanent failures such as invalid authentication should fail immediately.

---

# Retry Strategy

Current retry strategy:

```text id="ps45"
maximum attempts = 3
base delay = 1 second
exponential backoff
```

General behavior:

```text id="ps46"
attempt 1 fails
→ wait

attempt 2 fails
→ longer wait

attempt 3 fails
→ raise final error
```

---

# Logging and Observability

Implemented structured logging with Python `logging`.

Important logged behaviors include:

* database health
* successful extraction
* retry warnings
* raw file storage
* transformation counts
* validation result
* staging load result
* warehouse completion
* pipeline success
* pipeline failure
* no-data situations

Unexpected failures use diagnostic logging.

Scheduled execution in Sprint 20 must preserve or improve visibility of these logs.

---

# Pipeline State Safety

Important rules:

```text id="ps47"
failed run
→ do not advance state

successful run
→ state advances only to confirmed stored data

no work
→ do not falsely advance state

older candidate watermark
→ must not replace newer watermark
```

These behaviors are covered by tests.

---

# Transaction Decision

Transaction boundaries were reviewed.

Current decision:

**Do not perform a transaction ownership refactor.**

Reason:

Current architecture already has strong rerun and recovery properties through:

* idempotent upserts
* overlap
* pipeline state
* safe reruns
* run history

A broader transaction redesign would increase complexity without enough benefit for current project scope.

---

# Testing

The project has unit and integration-style tests covering multiple layers.

Important tested areas include:

* extraction planning
* validation
* staging loading
* warehouse dimensions
* warehouse facts
* analytical SQL
* retries
* observability
* main orchestration
* state safety
* dynamic ticker behavior
* multi-asset CLI behavior

The test suite is currently run manually.

Sprint 21 will automate this validation through GitHub Actions.

---

# Sprint 16 Testing Gaps

Focused tests were added for high-value orchestration gaps.

Covered behaviors include:

* successful main orchestration
* failure does not advance state
* no-work path skips extraction
* state cannot move backwards

The goal was intentionally not 100% coverage.

Testing remains focused on correctness and important business logic.

---

# Docker

The project supports Docker execution.

Current Docker architecture:

```text id="ps48"
Docker Compose
├── PostgreSQL service
└── pipeline service
```

The PostgreSQL service is long-running.

The pipeline service is a short-lived batch process.

---

# Dockerfile

Current Dockerfile uses:

```text id="ps49"
CMD
```

rather than:

```text id="ps50"
ENTRYPOINT
```

This decision has been intentionally left unchanged.

---

# Docker Execution

Current explicit command:

```bash id="ps51"
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT --start-date 2025-01-01
```

After source changes:

```bash id="ps52"
docker compose run --rm --build pipeline \
  python -m src.main AAPL MSFT --start-date 2025-01-01
```

Single-line form:

```bash id="ps53"
docker compose run --rm --build pipeline python -m src.main AAPL MSFT --start-date 2025-01-01
```

---

# Docker Data Persistence

Database data persists through Docker volume storage.

Raw-response data also remains accessible across pipeline executions according to the current Compose configuration.

Containers can be recreated without intentionally deleting persisted database state.

---

# Environment Configuration

Runtime secrets/configuration use environment variables.

The repository should not contain real secrets.

`.env.example` exists to show required configuration.

Important principle:

```text id="ps54"
code in Git
+
environment-specific configuration outside Git
```

This supports portability to another machine.

The same principle will matter in Sprint 21 when tests run in a clean GitHub Actions environment.

---

# Sprint 18 Final State

Sprint 18 completed dynamic ticker support.

Key result:

```text id="ps55"
hard-coded AAPL
→ removed
```

Current single-ticker reusable path:

```text id="ps56"
ticker supplied
→ run_pipeline(symbol)
→ ticker-specific extraction decision
→ analytics
```

New ticker:

```text id="ps57"
no existing state
→ full load
```

Existing ticker:

```text id="ps58"
existing state
→ incremental load
```

---

# Sprint 19 Final State

Sprint 19 added multiple tickers per CLI execution.

Current example:

```bash id="ps59"
python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

High-level behavior:

```text id="ps60"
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

Processing remains sequential.

---

# Sprint 19 Duplicate Behavior

Example:

```bash id="ps61"
python -m src.main AAPL MSFT AAPL --start-date 2025-01-01
```

Actual processing:

```text id="ps62"
AAPL
MSFT
```

AAPL is not processed twice.

---

# Sprint 19 Failure Behavior

Example:

```text id="ps63"
AAPL
BAD
MSFT
```

Expected:

```text id="ps64"
AAPL
→ success

BAD
→ failure handled

MSFT
→ still runs
```

One expected ticker failure does not terminate the whole multi-asset CLI execution.

---

# Sprint 19 Tests

Added focused tests for:

## Sequential Execution

Verifies:

```text id="ps65"
AAPL
MSFT
NVDA
```

are passed to `run_pipeline(...)` in exactly that order.

## Duplicate Removal

Verifies normalized duplicates are executed once.

## Continue After Failure

Verifies a `TwelveDataHTTPError` for one ticker does not stop later requested symbols.

## Shared Analytics Start Date

Verifies all ticker analytics receive the same CLI `--start-date`.

---

# Sprint 19 Verification

Verified locally.

Verified with Docker after rebuilding the image.

Multi-ticker Docker execution works.

Duplicate handling works.

Sequential execution works.

Analytics display works.

---

# Current Design Decisions

Keep:

* Twelve Data
* daily interval
* raw response preservation
* PostgreSQL
* dimensional warehouse
* idempotent upserts
* ticker-specific state
* pipeline run history
* `overlap_days = 3`
* historical provider corrections
* non-decreasing watermark
* existing analytical SQL
* `MarketAnalytics`
* CLI application
* Docker execution
* `run_pipeline(symbol)` boundary
* sequential multi-asset execution
* one pipeline run per ticker
* expected failure isolation between tickers

Add next:

* simple scheduling
* CI/CD with GitHub Actions

---

# Explicitly Not Doing Now

Do not implement:

* concurrency
* threading
* multiprocessing
* asyncio
* parallel API extraction
* parallel database loading
* Kubernetes
* paid cloud infrastructure
* web application
* frontend
* broad provider abstraction
* analytics expansion for quantity
* transaction ownership redesign
* batch-run hierarchy

---

# Cloud / AWS Decision

A Cloud Fundamentals sprint was considered.

Possible learning goals included:

* object storage
* Amazon S3
* buckets
* object keys
* IAM
* least privilege
* cloud credentials
* Python cloud SDK usage

However, the project has a strict requirement:

**The project must remain zero-cost and should not create even a small risk of a cloud charge.**

Therefore:

**Do not add AWS or another potentially billable cloud platform to Project 3.**

Do not introduce:

* S3
* EC2
* RDS
* ECS
* Lambda
* Redshift
* Glue
* paid GCP resources
* paid Azure resources
* any other infrastructure that may generate charges

This is an intentional project decision.

Cloud skills may be learned in a future project where a genuinely zero-cost setup is available or where cost is intentionally accepted.

Do not add fake/local cloud emulation merely to claim cloud experience unless it provides a real learning benefit.

---

# Airflow Decision

Airflow is not automatically required.

Only use Airflow if Sprint 20 reveals genuine needs such as:

* DAG dependencies
* multiple dependent tasks
* backfills
* orchestration metadata
* scheduling UI
* operational workflow visibility
* task-level retry requirements

The current project contains one main pipeline with sequential asset processing.

If a simpler scheduler is enough, use the simpler solution.

---

# CI/CD Decision

A new sprint has been added:

**Sprint 21 — CI/CD with GitHub Actions**

Reason:

The project already includes a meaningful automated test suite.

Currently:

```text id="ps66"
developer changes code
↓
developer manually runs pytest
↓
developer manually verifies result
```

Desired future behavior:

```text id="ps67"
git push / pull request
↓
GitHub Actions
↓
clean Python environment
↓
install dependencies
↓
configure PostgreSQL if required
↓
run pytest
↓
PASS / FAIL visible automatically
```

This sprint adds practical experience with:

* Continuous Integration
* GitHub Actions
* workflow YAML
* CI triggers
* clean runners
* automated dependency installation
* test automation
* environment variables in CI
* PostgreSQL service containers
* repository quality signals

The goal is CI only.

Do not turn this into a large DevOps or deployment sprint.

---

# Next Sprint

## Sprint 20 — Simple Scheduling

Primary goal:

Run the existing pipeline automatically on a defined schedule.

Scheduling must reuse the existing system rather than rewriting it.

Desired conceptual flow:

```text id="ps68"
scheduler
    ↓
existing CLI / pipeline entry point
    ↓
AAPL MSFT ...
    ↓
existing sequential execution
    ↓
existing ticker-specific state
    ↓
incremental processing
```

Scheduling should be a small operational layer around the existing application.

---

# Sprint 20 Questions to Resolve Before Coding

Before implementation, determine:

1. Which tickers should scheduled runs process?
2. How frequently should scheduled execution run?
3. At what time should it run?
4. Which timezone should control that time?
5. Should scheduling happen inside Docker or outside Docker?
6. What is the simplest realistic scheduler for this project?
7. How will scheduled-run logs be inspected?
8. Should manual CLI execution remain exactly as it is?
9. Does job-level retry add value beyond existing API retries?
10. How do we prevent overlapping scheduled executions if one run takes unusually long?

Do not assume Airflow before answering these questions.

---

# Sprint 20 Constraints

Do not introduce:

* concurrency
* parallel ticker processing
* async execution
* paid cloud deployment
* Kubernetes
* frontend
* web application
* new analytics
* broad pipeline refactoring

The scheduler should invoke the existing pipeline.

Sprint 20 should remain intentionally small.

---

# Sprint 21 — CI/CD with GitHub Actions

## Primary Goal

Automatically run the project's test suite when relevant repository changes occur.

Conceptually:

```text id="ps69"
push / pull request
↓
GitHub Actions workflow
↓
checkout repository
↓
configure Python
↓
install requirements
↓
start PostgreSQL test service if required
↓
run pytest
↓
PASS / FAIL
```

---

# Sprint 21 Expected Scope

## GitHub Actions Workflow

Expected repository structure:

```text id="ps70"
.github/
└── workflows/
    └── tests.yml
```

The workflow should:

* checkout the repository
* configure the required Python version
* install dependencies
* provide required test environment variables
* provide PostgreSQL if integration tests require it
* execute `pytest`
* fail automatically if tests fail

---

# Sprint 21 Triggers

Initial triggers should remain simple.

Likely:

```text id="ps71"
push
pull_request
```

Manual triggering may be added only if useful.

---

# Sprint 21 PostgreSQL Support

If the current test suite requires a PostgreSQL instance, GitHub Actions should provide a service container.

Conceptually:

```text id="ps72"
GitHub Actions runner
├── Python test process
└── PostgreSQL service
```

Use safe test-only configuration.

Do not require production database credentials.

---

# Sprint 21 Environment Configuration

The CI workflow must respect the existing configuration principle:

```text id="ps73"
repository code
≠
secret environment configuration
```

Use environment variables for test configuration.

Use GitHub Secrets only when an actual secret is required.

Do not store real credentials in workflow files.

---

# Sprint 21 Expected Result

Each relevant repository change should produce an automatic status:

```text id="ps74"
✓ tests passed
```

or:

```text id="ps75"
✗ tests failed
```

The test suite will therefore become an enforced repository quality gate rather than a manual developer step.

---

# Sprint 21 Optional Addition

A CI status badge may be added later to the README.

This is optional and can be handled during the final documentation sprint.

---

# Sprint 21 Explicit Non-Goals

Do not add:

* automatic deployment
* paid cloud deployment
* Kubernetes
* Jenkins
* complex release pipelines
* artifact registries without a real need
* infrastructure-as-code expansion
* unrelated DevOps tooling

The goal is **Continuous Integration**, not full Continuous Deployment.

---

# After Sprint 21

## Sprint 22 — Portfolio Demonstration

Prepare the project for technical demonstration.

Expected material:

* architecture diagram
* warehouse schema diagram
* end-to-end pipeline diagram
* full-load demonstration
* incremental-load demonstration
* overlap/provider-correction explanation
* failure/retry demonstration
* state/watermark explanation
* dynamic ticker demonstration
* multi-asset demonstration
* analytics demonstration
* Docker demonstration
* scheduled execution demonstration
* CI/CD demonstration

The goal is to make the architecture and engineering decisions easy to explain to another engineer or interviewer.

Focus on:

```text id="ps76"
problem
→ design
→ implementation
→ guarantees
→ tradeoffs
```

Do not merely list technologies.

---

# Sprint 23 — Documentation and Final Polish

Expected work:

* final professional README
* project overview
* architecture description
* architecture diagram
* setup instructions
* environment setup
* database setup
* Docker setup
* local execution commands
* multi-asset commands
* scheduling commands
* CI/CD explanation
* analytical SQL explanation
* warehouse schema explanation
* reliability design
* incremental-loading explanation
* overlap/provider-correction explanation
* failure-handling explanation
* known limitations
* design tradeoffs
* explicit non-goals
* clean repository
* final test suite
* final CI run
* clean-environment verification
* final portfolio readiness

After this sprint, Project 3 should be considered complete unless a concrete defect or missing requirement is discovered.

---

# Technologies Intentionally Not Added

## Kafka / Streaming

Not justified for daily market-price ingestion.

The current workload does not require an event-streaming architecture.

## Spark

Not justified by data volume.

Distributed processing would add complexity without solving a real problem in this project.

## dbt

Relevant Data Engineering / Analytics Engineering technology, but introducing it now would duplicate significant warehouse and SQL work already implemented manually.

Better suited to a future project.

## Airflow

Potentially useful later, but excessive unless Sprint 20 exposes a real orchestration requirement.

## Kubernetes

Not justified for the project's operational needs.

## Cloud Infrastructure

Intentionally excluded because the project must remain zero-cost.

---

# Learning Strategy

Remaining work should follow:

```text id="ps77"
real project need
+
transferable concept
+
small justified implementation
```

Avoid:

```text id="ps78"
adding technology only to increase the technology list
```

The remaining roadmap is designed to add operational maturity without turning the project into unnecessary infrastructure work.

---

# Current Project Coverage

The project currently demonstrates:

```text id="ps79"
Python
API ingestion
raw data preservation
data transformation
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
Docker Compose
environment configuration
dynamic ticker execution
multi-asset sequential execution
```

Planned remaining concepts:

```text id="ps80"
basic scheduling
CI/CD
GitHub Actions
portfolio communication
technical documentation
```

This is considered sufficient scope for Project 3.

---

# Current Project Assessment

The core Data Engineering system is already built.

Completed engineering areas include:

```text id="ps81"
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

```text id="ps82"
operational scheduling
automated CI validation
portfolio demonstration
documentation
final polish
```

The project should remain focused and avoid unnecessary architectural expansion.

---

# Final Roadmap

```text id="ps83"
Sprint 20 — Simple Scheduling
        ↓
Sprint 21 — CI/CD with GitHub Actions
        ↓
Sprint 22 — Portfolio Demonstration
        ↓
Sprint 23 — Documentation & Final Polish
        ↓
Project Complete
```

No Cloud/AWS sprint will be added to this project.

---

# Next Session Start Point

Begin directly with:

**Sprint 20 — Simple Scheduling**

Before writing code:

* inspect the current repository
* inspect Dockerfile
* inspect `docker-compose.yml`
* inspect `main.py`
* confirm final Sprint 19 behavior
* read `PROJECT_STATE.md`
* read `DAILY_REPORT.md`
* read `PROJECT_3_PLAN.md`
* compare realistic scheduling options
* decide which tickers should run automatically
* decide frequency
* decide execution time
* decide timezone
* determine how logs will be inspected
* preserve manual execution
* preserve Docker execution
* preserve ticker-specific state
* preserve overlap and safe reruns
* determine whether job-level retry is necessary
* choose the smallest justified scheduling solution

Do not redesign the existing pipeline unless scheduling exposes a concrete requirement that cannot be solved cleanly otherwise.

---

# Session After Sprint 20

Begin:

**Sprint 21 — CI/CD with GitHub Actions**

Before writing the workflow:

* inspect the complete test suite
* inspect `pytest.ini`
* inspect `requirements.txt`
* identify tests that require PostgreSQL
* inspect test database configuration
* inspect required environment variables
* determine the minimum GitHub Actions workflow
* configure Python
* install dependencies
* configure PostgreSQL service if required
* run `pytest`
* verify workflow failure on a failing test
* verify workflow success when the suite passes

Do not add deployment.

Do not add paid cloud infrastructure.
