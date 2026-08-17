# Project Demo Guide

This document is a practical guide for demonstrating the Financial Market Data Warehouse from a fresh computer.

The intended scenario is:

```text
Open the repository on GitHub
→ clone it to a new computer
→ configure the environment
→ start PostgreSQL
→ run the pipeline
→ demonstrate incremental loading
→ inspect pipeline state and run history
→ inspect the warehouse
→ demonstrate multi-ticker execution
→ explain reliability, scheduling, and CI
```

The purpose is not to show every file or feature.

The purpose is to demonstrate the most important Data Engineering concepts implemented by the project in a clear and reproducible way.

---

# 1. What the Project Does

The project is a financial market ETL/ELT pipeline.

At a high level:

```text
Twelve Data API
→ raw JSON storage
→ transformation
→ validation
→ PostgreSQL staging
→ dimensional warehouse
→ analytics
```

The system also includes:

```text
incremental loading
pipeline state / watermark
3-day overlap
provider correction handling
idempotent upserts
pipeline run history
multi-ticker execution
retries
logging
Docker
local scheduling capability
GitHub Actions CI
```

---

# 2. Recommended Demo Length

Target:

```text
5–10 minutes
```

Do not try to explain the entire codebase.

Recommended order:

```text
1. Clone and configure
2. Start PostgreSQL
3. Run one ticker
4. Show analytics output
5. Run the same ticker again
6. Explain full vs incremental
7. Inspect pipeline_state
8. Inspect pipeline_run
9. Inspect warehouse data
10. Run multiple tickers
11. Briefly explain reliability
12. Briefly explain Docker, scheduling, and CI
```

---

# 3. Requirements on a Fresh Computer

The simplest demo uses Docker for both Python and PostgreSQL.

The computer should have:

```text
Git
Docker Desktop
Internet connection
Twelve Data API key
```

A local Python installation is not required for the Docker-based demo.

A local PostgreSQL installation is not required.

Verify Git:

```bash
git --version
```

Verify Docker:

```bash
docker --version
```

Verify Docker Compose:

```bash
docker compose version
```

Verify that Docker Desktop is running:

```bash
docker info
```

If `docker info` fails, start Docker Desktop before continuing.

---

# 4. Clone the Repository

On the GitHub repository page:

```text
Code
→ HTTPS
→ copy repository URL
```

Then:

```bash
REPO_URL="https://github.com/Harelazo/financial-market-data-warehouse.git"
git clone "$REPO_URL"
cd "$(basename "$REPO_URL" .git)"
```

Confirm the project files are present:

```bash
ls
```

Important files should include:

```text
compose.yaml
Dockerfile
requirements.txt
.env.example
src/
tests/
docs/
scripts/
```

---

# 5. Create the Environment File

Copy the example:

```bash
cp .env.example .env
```

Open it:

```bash
nano .env
```

The structure should be:

```env
TWELVE_DATA_API_KEY=your_real_twelve_data_api_key

POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=financial_market
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_local_postgres_password

SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

For the demo, replace:

```text
TWELVE_DATA_API_KEY
POSTGRES_PASSWORD
```

with real local values.

The Twelve Data key is required for real pipeline execution.

Do not commit `.env`.

Confirm that Git ignores it:

```bash
git status
```

`.env` should not appear as an untracked file.

---

# 6. Start PostgreSQL

Start only the database service:

```bash
docker compose up -d database
```

Check its status:

```bash
docker compose ps
```

The database should eventually show as healthy.

Optional:

```bash
docker compose logs database
```

The project uses:

```text
PostgreSQL 18
```

The database is persisted in a Docker volume:

```text
postgres_data
```

---

# 7. First Pipeline Run

Run one ticker.

For example:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

The first execution uses `--build` to ensure the pipeline image is built from the current repository.

Expected high-level flow:

```text
Processing AAPL

Database health check passed
Database initialized successfully
Market data extraction succeeded
Raw response saved
Market data transformed
Market-price validation passed
Market-price staging load completed
Pipeline completed successfully

AAPL Analytics
...
```

The exact row counts and prices depend on the current API response.

---

# 8. What the First Run Demonstrates

If AAPL does not yet have pipeline state, this is a full load.

The application checks:

```text
pipeline_state
```

No state:

```text
last_successful_date = None
```

Therefore the extraction plan becomes:

```text
full load
```

The ETL full-load start date is defined by the application as:

```text
2021-01-01
```

Important:

```text
--start-date 2025-01-01
```

does NOT change the ETL full-load start date.

`--start-date` is used for the user-facing:

```text
Return Since <date>
```

analytics calculation.

This distinction is important.

---

# 9. Analytics Output to Show

After a successful run, the CLI prints analytics.

The current analytics are:

```text
Daily Change
Return Since selected date
Moving Averages
Distance from All-Time High
20-Day Volatility
```

The unified analytics object is:

```python
MarketAnalytics
```

This demonstrates that the warehouse is not only storing data.

The stored data is also queried and transformed into useful analytical information.

There is no need to show the implementation of every analytics query during the main demo.

---

# 10. Run the Same Ticker Again

Run:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

This time the system already has state for AAPL.

Therefore the run becomes incremental.

Conceptually:

```text
existing pipeline_state
→ read last_successful_date
→ subtract 3 overlap days
→ request recent data
→ upsert data
→ calculate latest stored date
→ advance watermark safely
```

---

# 11. Why the Incremental Run Uses an Overlap

The project uses:

```text
overlap_days = 3
```

Suppose the watermark is:

```text
2026-08-14
```

The next extraction can intentionally begin approximately three days earlier:

```text
2026-08-11
```

instead of requesting only data after the watermark.

Why?

Because a market data provider may correct recently published historical observations.

The overlap allows the project to retrieve those observations again.

The database upsert then decides whether anything actually changed.

---

# 12. Provider Corrections and Idempotency

The staging table uses a business-key uniqueness constraint based on:

```text
source
symbol
interval
price_date
```

When the same observation arrives again:

```text
same values
→ no duplicate

corrected provider values
→ existing row updated
```

Therefore rerunning the pipeline is safe.

This supports:

```text
incremental reruns
3-day overlap
provider corrections
idempotency
```

The watermark is also protected from moving backwards.

---

# 13. Open PostgreSQL

Enter PostgreSQL directly inside the database container:

```bash
docker compose exec database \
  sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

You should now see the PostgreSQL prompt.

List the project tables:

```sql
\dt market_data.*
```

Expected important tables include:

```text
daily_prices
pipeline_run
pipeline_state
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

---

# 14. Show Pipeline State

Run:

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

This is one of the most important queries in the demo.

It demonstrates persistent pipeline state.

Explain:

```text
one state per ticker
+
source
+
interval
```

The important column is:

```text
last_successful_date
```

This is the pipeline watermark.

The watermark tells the next run where successful ingestion previously reached.

---

# 15. Show Pipeline Run History

Run:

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

This demonstrates operational observability.

Each ticker receives its own pipeline run.

Typical run types:

```text
full
incremental
```

Typical statuses:

```text
running
success
failed
```

The table also records:

```text
rows extracted
rows inserted
rows updated
rows rejected
timestamps
error message
```

This means pipeline execution history is stored in the database rather than existing only in terminal logs.

---

# 16. Show Staging Data

Run:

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

The staging table retains provider-oriented market records before the dimensional warehouse representation.

To show how much data exists:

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

---

# 17. Show the Dimensional Warehouse

The warehouse contains:

```text
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

The fact-table grain is:

```text
one asset
+
one trading date
```

Inspect assets:

```sql
SELECT
    a.asset_key,
    a.source_name,
    a.symbol,
    a.currency,
    e.exchange_name
FROM market_data.dim_asset AS a
JOIN market_data.dim_exchange AS e
    ON a.exchange_key = e.exchange_key
ORDER BY a.symbol;
```

---

# 18. Show Fact Data Through the Dimensions

Run:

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

This query demonstrates the dimensional model working as intended.

Explain:

```text
dim_asset
→ asset identity

dim_exchange
→ exchange information

dim_date
→ calendar attributes

fact_daily_market_price
→ daily market measurements
```

---

# 19. Optional Date Dimension Demonstration

If useful, run:

```sql
SELECT
    date_key,
    full_date,
    year,
    quarter,
    month,
    day_of_month,
    day_of_week,
    day_name,
    is_weekend
FROM market_data.dim_date
ORDER BY full_date DESC
LIMIT 10;
```

This demonstrates why a date dimension is useful for analytical workloads.

This query is optional.

Do not spend too much demo time on it.

---

# 20. Exit PostgreSQL

Run:

```sql
\q
```

---

# 21. Demonstrate Multiple Tickers

Run:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

The CLI normalizes each ticker with:

```text
strip
+
uppercase
```

Duplicates are removed while preserving order.

Execution is sequential:

```text
AAPL
→ MSFT
→ NVDA
```

Each ticker independently executes:

```python
run_pipeline(symbol)
```

This is intentional.

The project does not use:

```text
threading
multiprocessing
async
parallel API requests
```

because the project scale does not justify the additional complexity.

Sequential processing also provides predictable behavior with external API rate limits.

---

# 22. Optional Duplicate-Ticker Demonstration

This is not necessary during the main demo.

If desired:

```bash
docker compose run --rm pipeline \
  python -m src.main aapl AAPL MSFT MSFT NVDA --start-date 2025-01-01
```

The effective execution order becomes:

```text
AAPL
MSFT
NVDA
```

Each duplicate ticker executes only once.

---

# 23. Failure Isolation

The multi-ticker CLI is designed so that one handled ticker failure does not stop later tickers.

Conceptually:

```text
AAPL
→ success

invalid ticker
→ handled failure

MSFT
→ still executes
```

Final process behavior:

```text
all tickers successful
→ exit code 0

at least one handled ticker failure
→ exit code 1
```

Do not intentionally depend on a live provider failure during an interview.

The behavior is already covered by automated tests and is safer to explain from the implementation/test suite.

---

# 24. Reliability

The API client includes retries for transient failures.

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

The retry strategy uses:

```text
maximum attempts
+
exponential backoff
```

Non-transient failures should not be blindly retried.

Do not try to force the real API to fail during the live demo.

Instead, explain that retry behavior is verified through tests.

---

# 25. Logging and Observability

The pipeline produces structured log messages for major stages such as:

```text
database health check
database initialization
extraction
raw storage
transformation
validation
staging load
pipeline completion
no-data result
failure
```

Operational state is available in two places:

```text
terminal/application logs
+
market_data.pipeline_run
```

Persistent ingestion position is stored separately in:

```text
market_data.pipeline_state
```

---

# 26. Raw Storage

Successful API responses are written under:

```text
data/raw/
```

For example:

```text
data/raw/YYYY/MM/DD/
```

The exact filename includes ticker, interval, and timestamp.

The raw layer provides:

```text
replayability
traceability
separation between extraction and transformation
```

Runtime raw responses are intentionally excluded from Git.

The repository retains only the directory placeholder.

Optional terminal inspection:

```bash
find data/raw -type f | head
```

Do not open a huge raw JSON file during the main demo unless specifically asked.

---

# 27. Docker Architecture

The Docker Compose environment contains two services:

```text
pipeline
database
```

The database service uses:

```text
postgres:18
```

The pipeline service is built from the project Dockerfile.

Inside Docker:

```text
pipeline
→ connects to hostname "database"
→ PostgreSQL port 5432
```

On the host:

```text
${POSTGRES_PORT}
→ container port 5432
```

Docker changes deployment/runtime packaging.

It does not change pipeline business logic.

---

# 28. Show Running Containers

Optional:

```bash
docker compose ps
```

This should show the PostgreSQL database service.

Pipeline containers created with:

```bash
docker compose run --rm pipeline ...
```

are temporary and removed after the command completes.

---

# 29. Scheduling Capability

The project also supports local macOS scheduling.

Architecture:

```text
macOS launchd
→ scripts/run_scheduled_pipeline.sh
→ Docker Compose
→ existing CLI
→ pipeline
```

The scheduler does not introduce a second pipeline implementation.

It reuses the same Docker and CLI execution path.

Scheduling configuration comes from:

```env
SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

The wrapper also uses a local lock:

```text
/tmp/financial_market_data_warehouse.lock
```

If another scheduled wrapper run is already active:

```text
new scheduled run
→ skip
```

Automatic daily scheduling is intentionally disabled in the current development environment.

There is no need to configure `launchd` on the interviewer's computer for the normal project demo.

---

# 30. GitHub Actions CI

Open:

```text
.github/workflows/tests.yml
```

The CI pipeline is:

```text
push / pull request
→ GitHub Actions Ubuntu runner
→ PostgreSQL 18 service
→ Python 3.14
→ install requirements.txt
→ pytest
→ PASS / FAIL
```

Important design decision:

```text
Docker Compose is not used inside CI.
```

Python runs directly on the GitHub runner.

PostgreSQL runs as a GitHub Actions service container.

The real Twelve Data API is also not used by the automated test suite.

HTTP behavior is mocked.

Therefore CI does not depend on:

```text
Twelve Data uptime
API quota
rate limits
production API credentials
```

A dummy API key exists only because configuration validation requires the environment variable.

---

# 31. Show the Test Suite

The project currently contains:

```text
51 automated tests
```

Tests cover areas including:

```text
API behavior
retry behavior
logging
incremental planning
database upserts
provider corrections
warehouse dimensions
warehouse facts
analytics
pipeline state
main orchestration
multi-ticker behavior
failure isolation
exit behavior
```

The normal interview demo does not need to execute every test locally.

The GitHub Actions green run is stronger evidence that CI is operational.

If local test execution is specifically requested, it can be performed separately.

---

# 32. Recommended Live Demo Sequence

For a normal interview, use this order.

## Step 1 — Show the Repository

Briefly show:

```text
src/
tests/
docs/
scripts/
compose.yaml
Dockerfile
.github/workflows/tests.yml
```

Do not open every source file.

---

## Step 2 — Start PostgreSQL

```bash
docker compose up -d database
```

Then:

```bash
docker compose ps
```

---

## Step 3 — Run AAPL

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

Point out:

```text
extraction
raw storage
transformation
validation
database load
analytics
```

---

## Step 4 — Run AAPL Again

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

Explain:

```text
first run
→ full

second run
→ incremental

incremental
→ watermark - 3-day overlap
```

---

## Step 5 — Open PostgreSQL

```bash
docker compose exec database \
  sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

---

## Step 6 — Show State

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

---

## Step 7 — Show Run History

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
    finished_at
FROM market_data.pipeline_run
ORDER BY run_id DESC
LIMIT 10;
```

---

## Step 8 — Show Warehouse Data

```sql
SELECT
    a.symbol,
    e.exchange_name,
    d.full_date,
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

Exit:

```sql
\q
```

---

## Step 9 — Run Multiple Tickers

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Explain:

```text
normalization
duplicate removal
sequential execution
independent ticker state
independent pipeline runs
failure isolation
```

---

## Step 10 — Show CI

Open:

```text
.github/workflows/tests.yml
```

Then show a green GitHub Actions run in the repository.

Explain:

```text
push / PR
→ PostgreSQL 18
→ Python 3.14
→ pytest
→ regression detection
```

---

# 33. What NOT to Show During the Main Demo

Avoid spending time on:

```text
every Python file
every SQL query
all 51 tests individually
huge raw JSON files
.env secrets
forcing the provider to fail
forcing retry behavior live
setting up launchd
creating fake data
deliberate CI failures
Docker internals unrelated to the project
```

The project should be demonstrated through real normal execution.

Failure and retry behavior can be explained using the code and tests.

---

# 34. Stop the Project

After the demo:

```bash
docker compose down
```

This stops and removes the project's containers and network.

It does NOT remove the PostgreSQL data volume.

Therefore the stored database remains available for later use.

---

# 35. Start the Project Again Later

Return to the repository:

```bash
cd /path/to/financial-market-data-warehouse
```

Start the database again:

```bash
docker compose up -d database
```

Check it:

```bash
docker compose ps
```

Then run the pipeline:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

Because the PostgreSQL volume was preserved, existing:

```text
market data
pipeline state
pipeline history
warehouse data
```

remain available.

The next AAPL run should therefore continue incrementally rather than starting from scratch.

---

# 36. Completely Reset the Local Database

This is NOT part of the normal demo.

Only do this if a completely fresh database is intentionally required.

Stop the project and delete its volumes:

```bash
docker compose down -v
```

Then restart:

```bash
docker compose up -d database
```

The next pipeline execution will rebuild the database tables automatically.

Example:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

Warning:

```text
docker compose down -v
```

deletes the local PostgreSQL volume for this Compose project.

Do not use it when you want to preserve existing data.

---

# 37. Common Troubleshooting

## Docker Is Not Running

Symptom:

```text
Cannot connect to the Docker daemon
```

Solution:

```text
Start Docker Desktop
```

Then verify:

```bash
docker info
```

---

## PostgreSQL Port 5432 Is Already in Use

Possible error:

```text
Bind for 0.0.0.0:5432 failed:
port is already allocated
```

Check running Docker containers:

```bash
docker ps
```

A different PostgreSQL container or another copy of this project may already be using port:

```text
5432
```

Stop the conflicting Compose project from its directory:

```bash
docker compose down
```

Then return to this repository and start its database:

```bash
docker compose up -d database
```

Alternatively, change:

```env
POSTGRES_PORT=5432
```

in `.env` to another unused host port, for example:

```env
POSTGRES_PORT=5433
```

Then:

```bash
docker compose up -d database
```

The pipeline container still communicates internally with:

```text
database:5432
```

because Docker Compose overrides the pipeline's internal database configuration.

---

## Database Is Not Healthy Yet

Check:

```bash
docker compose ps
```

View logs:

```bash
docker compose logs database
```

Restart if needed:

```bash
docker compose down
docker compose up -d database
```

---

## Invalid Twelve Data API Key

Check:

```text
.env
```

Verify:

```env
TWELVE_DATA_API_KEY=...
```

Then rerun the pipeline.

Do not commit the real API key.

---

## Pipeline Image Is Out of Date

Rebuild it:

```bash
docker compose build pipeline
```

Then:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

Or combine the build with execution:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

---

## Inspect Pipeline Logs

The live CLI output already contains pipeline logging.

For PostgreSQL logs:

```bash
docker compose logs database
```

---

# 38. Key Architectural Decisions to Remember

If asked why the system was designed this way:

### Why incremental loading?

Avoid repeatedly requesting and processing the entire historical dataset.

---

### Why a watermark?

Persist where successful ingestion reached so future runs can continue from that point.

---

### Why a 3-day overlap?

Allow recent historical provider corrections to be captured.

---

### Why upserts?

Make reruns safe and allow corrected observations to replace stale values.

---

### Why staging?

Keep a provider-oriented operational representation separate from the analytical warehouse model.

---

### Why dimensions and a fact table?

Create an analytics-friendly dimensional model with a clear grain.

---

### Why one state per ticker?

Each asset may be loaded independently and may have a different ingestion position.

---

### Why one pipeline run per ticker?

Simple and clear operational history without adding unnecessary batch parent/child architecture.

---

### Why sequential multi-ticker execution?

The current scale does not justify concurrency complexity, especially around an external rate-limited API.

---

### Why raw JSON storage?

Preserve the original provider response for traceability and replayability.

---

### Why retries?

Transient network/provider errors should not immediately fail an otherwise valid pipeline run.

---

### Why Docker?

Provide a reproducible runtime environment and simplify running Python + PostgreSQL on another machine.

---

### Why no Airflow?

The scheduling requirements are simple enough that Airflow would add infrastructure and operational complexity without meaningful benefit.

---

### Why GitHub Actions?

Automatically validate the project on every push and pull request and catch regressions before changes are accepted.

---

### Why no live Twelve Data in CI?

CI should be deterministic and should not depend on API availability, quota, rate limits, or production secrets.

---

# 39. Short Demo Summary

The strongest version of the project story is:

```text
I built a financial market data pipeline that extracts daily market data,
stores the original raw response, transforms and validates it, loads it
idempotently into PostgreSQL, and then models it in a dimensional warehouse.

The pipeline maintains an independent watermark for each ticker, supports
full and incremental loading, deliberately overlaps the previous three days
to capture provider corrections, and records every pipeline execution.

It supports multiple tickers sequentially with failure isolation, includes
SQL analytics, retries and structured logging, runs through Docker, can be
scheduled locally, and is automatically tested with PostgreSQL through
GitHub Actions.
```

---

# 40. Demo Checklist

Before an actual interview:

* [ ] Docker Desktop is installed and running.
* [ ] Git is installed.
* [ ] Repository can be cloned.
* [ ] A valid Twelve Data API key is available.
* [ ] `.env` is configured.
* [ ] Port `5432` is available or an alternative `POSTGRES_PORT` is configured.
* [ ] `docker compose up -d database` succeeds.
* [ ] AAPL pipeline execution succeeds.
* [ ] A second AAPL run demonstrates incremental behavior.
* [ ] `pipeline_state` contains the expected watermark.
* [ ] `pipeline_run` contains recent execution history.
* [ ] Warehouse query returns data.
* [ ] Multi-ticker execution succeeds.
* [ ] GitHub Actions has a recent green run.
* [ ] No secrets are visible during screen sharing.

---

# Final Principle

The demo should prove:

```text
the project works
+
the data model makes sense
+
incremental behavior is real
+
reruns are safe
+
operations are observable
+
the project is portable
+
automated testing protects it
```

Do not add features only to make the demonstration look more complex.

The existing architecture is the demonstration.
