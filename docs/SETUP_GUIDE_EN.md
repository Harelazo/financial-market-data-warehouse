# Financial Market Data Warehouse — Setup Guide

This guide explains how to run the Financial Market Data Warehouse from a fresh machine.

The recommended setup uses Docker for both the Python pipeline and PostgreSQL, so a local Python or PostgreSQL installation is not required for normal pipeline execution.

---

## 1. Prerequisites

Install:

* Git
* Docker Desktop
* A Twelve Data API key
* Internet access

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

Make sure Docker Desktop is running:

```bash
docker info
```

If `docker info` fails, start Docker Desktop before continuing.

---

## 2. Clone the Repository

Clone the repository:

```bash
git clone https://github.com/Harelazo/financial-market-data-warehouse.git
```

Enter the project directory:

```bash
cd financial-market-data-warehouse
```

Important project files include:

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

## 3. Create the Environment File

Create your local `.env` file from the provided template:

```bash
cp .env.example .env
```

Open it:

```bash
nano .env
```

The file contains:

```env
TWELVE_DATA_API_KEY=your_twelve_data_api_key_here

POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=financial_market
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_postgres_password_here

SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

### Required variables

`TWELVE_DATA_API_KEY`

Your Twelve Data API key. A real key is required for real pipeline execution.

`POSTGRES_HOST`

Use:

```env
POSTGRES_HOST=localhost
```

for local access.

When the pipeline runs inside Docker Compose, this value is automatically overridden to:

```text
database
```

so that the pipeline container can communicate with the PostgreSQL container through Docker's internal network.

`POSTGRES_PORT`

The host port used to access PostgreSQL:

```env
POSTGRES_PORT=5432
```

`POSTGRES_DB`

The PostgreSQL database name:

```env
POSTGRES_DB=financial_market
```

`POSTGRES_USER`

The PostgreSQL user:

```env
POSTGRES_USER=postgres
```

`POSTGRES_PASSWORD`

Choose a local PostgreSQL password.

### Scheduling variables

These are used only by the optional macOS scheduling script:

```env
SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

They do not enable scheduling by themselves.

Do not commit `.env`.

---

## 4. Start PostgreSQL

Start the database service:

```bash
docker compose up -d database
```

Check its status:

```bash
docker compose ps
```

Wait until the database is reported as healthy.

If necessary, inspect its logs:

```bash
docker compose logs database
```

---

## 5. Run the Pipeline for One Ticker

For the first run, build the pipeline image and run one ticker:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

This will:

1. Connect to PostgreSQL.
2. Initialize the required database tables.
3. Determine whether the ticker requires a full or incremental load.
4. Request market data from Twelve Data.
5. Preserve the raw API response.
6. Transform the response.
7. Validate the records.
8. Load staging data.
9. Load the dimensional warehouse.
10. Update the ticker's pipeline state.
11. Record pipeline run history.
12. Print analytics for the ticker.

After the image has already been built, later runs can use:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

---

## 6. Run Multiple Tickers

Multiple ticker symbols can be supplied in one command:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Tickers are processed sequentially.

Each ticker has:

* independent pipeline state
* an independent pipeline run
* independent failure handling

Ticker input is normalized with `strip().upper()`.

Duplicate tickers are removed while preserving their original order.

For example:

```bash
docker compose run --rm pipeline \
  python -m src.main aapl AAPL MSFT MSFT NVDA --start-date 2025-01-01
```

runs:

```text
AAPL
MSFT
NVDA
```

once each.

---

## 7. Understanding `--start-date`

`--start-date` is required:

```bash
--start-date YYYY-MM-DD
```

Example:

```bash
--start-date 2025-01-01
```

This date is used for the user-facing return calculation in the analytics output.

It does **not** control the pipeline's extraction start date.

Extraction dates are determined internally by the incremental-loading logic and each ticker's stored pipeline state.

A ticker with no previous state starts with the project's full-load history.

A ticker with existing state uses incremental loading with a 3-day overlap.

---

## 8. Full and Incremental Loading

For a ticker that has never been loaded before, the pipeline performs a full load starting from:

```text
2021-01-01
```

After a successful run, the latest successfully stored date is saved as the ticker's watermark.

Future runs use that watermark to build an incremental extraction plan.

The project intentionally uses:

```text
overlap_days = 3
```

This means an incremental run re-requests the last three days of market data.

The overlap allows provider corrections to previously returned historical rows to be captured.

Database upserts make these repeated rows idempotent.

The pipeline watermark is never allowed to move backward.

---

## 9. Raw API Output

Raw Twelve Data responses are preserved under:

```text
data/raw/
```

Files are organized by UTC capture date:

```text
data/raw/YYYY/MM/DD/
```

Each API response has:

* a raw JSON file
* a corresponding metadata JSON file

Example:

```text
AAPL_1day_20260817T120000000000Z.json
AAPL_1day_20260817T120000000000Z.metadata.json
```

List raw files:

```bash
find data/raw -type f
```

The raw directory is mounted from the host into the pipeline container, so the files remain available after the temporary pipeline container exits.

---

## 10. Analytics Output

After a successful ticker run, the CLI prints market analytics including:

* Daily price change
* Return since the requested `--start-date`
* 20-day moving average
* 50-day moving average
* 100-day moving average
* 150-day moving average
* 200-day moving average
* Distance from all-time high
* 20-day rolling volatility

The analytics are calculated from data stored in PostgreSQL.

---

## 11. Inspect PostgreSQL

Open an interactive PostgreSQL shell:

```bash
docker compose exec database \
  sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

List project tables:

```sql
\dt market_data.*
```

### Pipeline state

```sql
SELECT *
FROM market_data.pipeline_state
ORDER BY symbol;
```

### Pipeline run history

```sql
SELECT *
FROM market_data.pipeline_run
ORDER BY run_id DESC;
```

### Staging data

```sql
SELECT *
FROM market_data.daily_prices
ORDER BY price_date DESC
LIMIT 20;
```

### Assets

```sql
SELECT *
FROM market_data.dim_asset
ORDER BY symbol;
```

### Exchanges

```sql
SELECT *
FROM market_data.dim_exchange;
```

### Fact table

```sql
SELECT *
FROM market_data.fact_daily_market_price
ORDER BY date_key DESC
LIMIT 20;
```

Exit PostgreSQL:

```text
\q
```

---

## 12. Run the Test Suite

The repository contains 51 automated tests.

GitHub Actions runs the complete test suite automatically on:

```text
push
pull_request
```

The CI environment creates its own PostgreSQL 18 service and does not call the real Twelve Data API.

### Running tests locally

Local test execution requires Python 3.14.

Create a virtual environment:

```bash
python3.14 -m venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Make sure the PostgreSQL container is running:

```bash
docker compose up -d database
```

The tests use a separate database named:

```text
financial_market_test_db
```

Create it once if it does not already exist:

```bash
docker compose exec database \
  sh -lc 'createdb -U "$POSTGRES_USER" financial_market_test_db'
```

If PostgreSQL reports that the database already exists, no additional action is required.

Run all tests:

```bash
pytest
```

For verbose output:

```bash
pytest -v
```

---

## 13. GitHub Actions CI

The CI workflow is located at:

```text
.github/workflows/tests.yml
```

The CI flow is:

```text
push / pull request
→ GitHub Actions
→ Ubuntu runner
→ PostgreSQL 18 service
→ Python 3.14
→ install requirements.txt
→ pytest
→ PASS / FAIL
```

Docker Compose is not used inside CI.

A dummy Twelve Data API key is used only to satisfy configuration validation.

The real Twelve Data API is not called by the automated test suite.

---

## 14. Stop the Project

Stop the Docker Compose services:

```bash
docker compose down
```

This stops and removes the containers and network.

The PostgreSQL named volume is preserved, so your database data remains available.

Raw JSON files under:

```text
data/raw/
```

also remain on the host.

---

## 15. Start the Project Again Later

Start PostgreSQL again:

```bash
docker compose up -d database
```

Verify:

```bash
docker compose ps
```

Then run the pipeline:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

Because pipeline state is stored in PostgreSQL, the ticker continues with incremental loading rather than starting from scratch.

---

## 16. Completely Reset the Database

If you intentionally want to delete the local PostgreSQL data and start from a completely fresh database:

```bash
docker compose down -v
```

Then start PostgreSQL again:

```bash
docker compose up -d database
```

The next ticker execution will behave like a first run because the stored pipeline state has been removed.

Warning:

```bash
docker compose down -v
```

deletes the project's PostgreSQL volume.

It does not delete raw JSON files stored under `data/raw/`.

---

## 17. Optional macOS Scheduling

The repository includes optional scheduling support using macOS `launchd`.

Scheduling is not enabled automatically.

The pipeline can always be run manually without configuring this section.

### Requirements

Scheduling requires:

* macOS
* Docker Desktop
* a working `.env`
* the project already tested manually

Docker Desktop must be available when the scheduled run starts.

### Create the LaunchAgent

Create the user LaunchAgents directory if necessary:

```bash
mkdir -p ~/Library/LaunchAgents
```

Copy the provided template:

```bash
cp scripts/com.financialmarket.pipeline.plist.example \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

Find the absolute path of the project:

```bash
pwd
```

Example:

```text
/Users/example/projects/financial-market-data-warehouse
```

Open the copied LaunchAgent:

```bash
nano ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

Replace:

```text
__PROJECT_ROOT__
```

with the absolute path returned by `pwd`.

For example:

```xml
<string>/Users/example/projects/financial-market-data-warehouse/scripts/run_scheduled_pipeline.sh</string>
```

The template also contains the scheduled hour and minute.

Change them if desired.

### Validate the plist

```bash
plutil -lint \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

It should report:

```text
OK
```

### Enable scheduling

```bash
launchctl bootstrap gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

### Verify the job

```bash
launchctl print \
  gui/$(id -u)/com.financialmarket.pipeline
```

### Run it immediately

To test the installed scheduler without waiting for the scheduled time:

```bash
launchctl kickstart -k \
  gui/$(id -u)/com.financialmarket.pipeline
```

The scheduling wrapper writes pipeline output to:

```text
logs/scheduled_pipeline.log
```

### Disable scheduling

```bash
launchctl bootout gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

Disabling the LaunchAgent does not remove the project or its database.

### Enable it again later

```bash
launchctl bootstrap gui/$(id -u) \
  ~/Library/LaunchAgents/com.financialmarket.pipeline.plist
```

### Scheduled tickers

The scheduler uses:

```env
SCHEDULED_SYMBOLS="AAPL MSFT NVDA"
SCHEDULED_START_DATE="2025-01-01"
```

from `.env`.

For example:

```env
SCHEDULED_SYMBOLS="AAPL MSFT"
```

causes the scheduling wrapper to run both tickers sequentially.

The scheduling wrapper also uses a local lock to prevent overlapping scheduled runs.

If another scheduled wrapper run is already active, the new run is skipped.

---

## 18. Troubleshooting

### Docker Desktop Is Not Running

Check:

```bash
docker info
```

If the command fails, start Docker Desktop.

---

### PostgreSQL Port 5432 Is Already in Use

The default configuration exposes PostgreSQL on:

```text
localhost:5432
```

Check whether another process or Docker container is already using the port.

On macOS:

```bash
lsof -i :5432
```

Also check Docker:

```bash
docker ps
```

If another copy of this project is running, stop its database first:

```bash
docker compose down
```

Then return to the desired project copy and start its database:

```bash
docker compose up -d database
```

Alternatively, change:

```env
POSTGRES_PORT=5432
```

to an unused host port such as:

```env
POSTGRES_PORT=5433
```

The database container itself still uses PostgreSQL port `5432` internally.

---

### Database Is Not Healthy

Check:

```bash
docker compose ps
```

Then:

```bash
docker compose logs database
```

Restart if necessary:

```bash
docker compose down
docker compose up -d database
```

---

### Invalid Twelve Data API Key

Check:

```env
TWELVE_DATA_API_KEY=...
```

inside `.env`.

Make sure the placeholder from `.env.example` has been replaced with a valid Twelve Data API key.

---

### Pipeline Image Is Out of Date

Rebuild the image:

```bash
docker compose build pipeline
```

Then run:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

Or rebuild and run in one command:

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

---

### Inspect Database Logs

```bash
docker compose logs database
```

---

### Inspect Scheduled Pipeline Logs

```bash
cat logs/scheduled_pipeline.log
```

---

## 19. Architecture Documentation

For a deeper explanation of the project architecture and design decisions, see:

```text
docs/PROJECT_WALKTHROUGH.md
```

For a technical interview demonstration sequence, see:

```text
docs/DEMO_GUIDE.md
```

Architecture diagram:

```text
docs/diagrams/architecture.png
```

Warehouse schema diagram:

```text
docs/diagrams/warehouse-schema.png
```

---

## 20. Typical Fresh-Machine Flow

For reference, the complete basic setup is:

```text
clone repository
→ enter project directory
→ copy .env.example to .env
→ add Twelve Data API key
→ configure PostgreSQL password
→ start Docker Desktop
→ start PostgreSQL
→ build the pipeline image
→ run a ticker
→ inspect raw output and PostgreSQL
→ run additional or multiple tickers
→ stop the project when finished
```

Minimal command sequence:

```bash
git clone https://github.com/Harelazo/financial-market-data-warehouse.git
cd financial-market-data-warehouse

cp .env.example .env

docker compose up -d database

docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

After editing `.env` with a valid Twelve Data API key and PostgreSQL password, the project is ready for normal use.
