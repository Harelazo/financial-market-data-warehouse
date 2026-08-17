# Financial Market Data Warehouse

A portfolio-grade financial market data engineering project that extracts daily market data from Twelve Data, preserves raw API responses, validates and transforms records, loads them into PostgreSQL, maintains an incremental dimensional warehouse, and exposes SQL-based market analytics.

The project is designed to demonstrate practical data engineering concepts including ingestion, data quality, incremental loading, idempotency, dimensional modeling, orchestration, observability, containerization, automated testing, CI, and local scheduling.

---

## Project Overview

The pipeline processes financial market data through the following flow:

```text
Twelve Data API
        ↓
Raw JSON Preservation
        ↓
Transformation
        ↓
Validation
        ↓
PostgreSQL Staging
        ↓
Dimensional Warehouse
        ↓
Analytical SQL
```

Each ticker maintains its own pipeline state and watermark, allowing independent incremental execution.

The project supports both single-ticker and multi-ticker execution while intentionally keeping processing sequential and easy to reason about.

---

## Architecture

![Financial Market Data Warehouse Architecture](docs/diagrams/architecture.png)

The architecture separates external data ingestion, raw preservation, transformation and validation, PostgreSQL storage, warehouse loading, state management, and analytical queries.

Important design characteristics:

* raw API responses are preserved before transformation
* each ticker has independent state
* full and incremental extraction are determined automatically
* incremental loads use a 3-day overlap
* provider corrections can update historical rows
* database writes are idempotent
* the pipeline watermark cannot move backward
* pipeline runs are recorded for observability
* scheduling remains outside the Python business logic

For a deeper architecture explanation, see:

[Project Walkthrough](docs/PROJECT_WALKTHROUGH.md)

---

## Warehouse Model

![Financial Market Data Warehouse Schema](docs/diagrams/warehouse-schema.png)

The warehouse uses a small dimensional model centered on:

```text
fact_daily_market_price
```

with dimensions:

```text
dim_asset
dim_date
dim_exchange
```

Relationship overview:

```text
dim_exchange
     ↓
dim_asset ────────┐
                  ↓
          fact_daily_market_price
                  ↑
dim_date ─────────┘
```

The staging layer remains separate from the dimensional warehouse.

---

## Key Features

### Data Ingestion

* Twelve Data API integration
* daily market data
* configurable ticker input
* retry handling
* exponential backoff
* retryable HTTP error handling

### Raw Data Preservation

Every successful API response is stored before transformation.

Raw data is written under:

```text
data/raw/YYYY/MM/DD/
```

This preserves the original provider response for debugging, auditing, and reproducibility.

### Transformation and Validation

API responses are converted into typed market-price records and validated before database loading.

Validation includes checks for:

* negative prices
* negative volume
* invalid OHLC relationships
* future dates
* duplicate records

### PostgreSQL Staging

Validated records are loaded into PostgreSQL using idempotent upserts.

Existing historical rows may be updated when the provider returns corrected market data.

### Dimensional Warehouse

The project contains:

```text
dim_exchange
dim_asset
dim_date
fact_daily_market_price
```

Dimension and fact loading are idempotent.

### Incremental Loading

Each ticker maintains its own stored pipeline state.

For a ticker with no previous state:

```text
full load
→ begins from 2021-01-01
```

For a ticker that has already been loaded:

```text
stored watermark
→ 3-day overlap
→ incremental extraction
```

The overlap allows the pipeline to capture provider corrections without performing a full reload.

The watermark is never allowed to move backward.

### Multi-Ticker Execution

Example:

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

Tickers are:

* normalized with `strip().upper()`
* deduplicated while preserving order
* processed sequentially
* handled independently

A handled failure for one ticker does not prevent later tickers from running.

The CLI exits with:

```text
0 → all tickers succeeded
1 → at least one ticker failed
```

### Pipeline Run History

Every ticker execution receives its own pipeline run record.

Run history captures operational information such as:

* run status
* extracted rows
* inserted rows
* updated rows
* rejected rows
* timestamps

### Analytical SQL

The warehouse supports five analytical capabilities:

* return since a requested date
* moving averages
* daily price change
* distance from all-time high
* rolling volatility

These are exposed through the `MarketAnalytics` aggregation layer after pipeline execution.

---

## Technology Stack

| Area                | Technology     |
| ------------------- | -------------- |
| Language            | Python 3.14    |
| Database            | PostgreSQL 18  |
| API                 | Twelve Data    |
| Containerization    | Docker         |
| Local orchestration | Docker Compose |
| Testing             | pytest         |
| CI                  | GitHub Actions |
| Scheduling          | macOS launchd  |
| SQL                 | PostgreSQL SQL |
| Version Control     | Git / GitHub   |

---

## Project Structure

```text
financial-market-data-warehouse/
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── data/
│   └── raw/
│
├── docs/
│   ├── DEMO_GUIDE.md
│   ├── PROJECT_WALKTHROUGH.md
│   ├── SETUP_GUIDE_EN.md
│   ├── SETUP_GUIDE_HE.md
│   │
│   └── diagrams/
│       ├── architecture.png
│       └── warehouse-schema.png
│
├── scripts/
│   ├── run_scheduled_pipeline.sh
│   └── com.financialmarket.pipeline.plist.example
│
├── src/
│   ├── analytics.py
│   ├── config.py
│   ├── database.py
│   ├── extraction.py
│   ├── loading.py
│   ├── main.py
│   ├── models.py
│   ├── raw_storage.py
│   ├── transformation.py
│   └── validation.py
│
├── tests/
│
├── .env.example
├── compose.yaml
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## Quick Start

### 1. Clone

```bash
git clone https://github.com/Harelazo/financial-market-data-warehouse.git
cd financial-market-data-warehouse
```

### 2. Create `.env`

```bash
cp .env.example .env
```

Edit `.env` and provide:

```env
TWELVE_DATA_API_KEY=your_real_api_key
POSTGRES_PASSWORD=your_local_password
```

### 3. Start PostgreSQL

```bash
docker compose up -d database
```

### 4. Run One Ticker

```bash
docker compose run --rm --build pipeline \
  python -m src.main AAPL --start-date 2025-01-01
```

### 5. Run Multiple Tickers

```bash
docker compose run --rm pipeline \
  python -m src.main AAPL MSFT NVDA --start-date 2025-01-01
```

For complete fresh-machine instructions:

**English:**
[Setup Guide — English](docs/SETUP_GUIDE_EN.md)

**עברית:**
[מדריך התקנה והרצה — עברית](docs/SETUP_GUIDE_HE.md)

---

## Understanding `--start-date`

Example:

```bash
python -m src.main AAPL --start-date 2025-01-01
```

`--start-date` is used for the user-facing return calculation in the analytics output.

It does **not** determine the extraction start date.

The extraction range is determined internally from:

```text
ticker pipeline state
+
full / incremental loading logic
+
3-day overlap
```

This keeps data ingestion state separate from analytical presentation choices.

---

## Inspecting Raw Data

Raw API responses are stored under:

```text
data/raw/
```

List them with:

```bash
find data/raw -type f
```

The raw files remain on the host even though pipeline execution uses temporary Docker containers.

---

## Inspecting PostgreSQL

Open PostgreSQL:

```bash
docker compose exec database \
  sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

Example pipeline state query:

```sql
SELECT *
FROM market_data.pipeline_state
ORDER BY symbol;
```

Pipeline history:

```sql
SELECT *
FROM market_data.pipeline_run
ORDER BY run_id DESC;
```

Warehouse fact data:

```sql
SELECT *
FROM market_data.fact_daily_market_price
ORDER BY date_key DESC
LIMIT 20;
```

---

## Testing

The project contains:

```text
51 automated tests
```

Run all tests locally:

```bash
pytest
```

Verbose mode:

```bash
pytest -v
```

The test suite covers areas including:

* transformation
* validation
* incremental extraction planning
* staging loads
* dimensional warehouse loads
* analytics
* pipeline orchestration
* failure behavior
* state protection
* multi-ticker execution

For local testing requirements, see the setup guides.

---

## GitHub Actions CI

The workflow is located at:

```text
.github/workflows/tests.yml
```

CI runs automatically on:

```text
push
pull_request
```

Flow:

```text
GitHub event
→ Ubuntu runner
→ PostgreSQL 18 service
→ Python 3.14
→ dependency installation
→ pytest
→ PASS / FAIL
```

Docker Compose is intentionally not used inside CI.

The automated tests do not call the real Twelve Data API.

A dummy API key is used only for configuration validation.

---

## Reliability and Observability

The project includes:

* structured logging
* pipeline run history
* retry handling
* exponential backoff
* per-ticker failure isolation
* idempotent database writes
* state protection
* provider-correction handling
* overlap protection for scheduled runs

The pipeline is designed so that operational failures do not silently advance ticker state.

---

## Optional macOS Scheduling

The project includes optional local scheduling using:

```text
macOS launchd
```

Scheduling is intentionally disabled by default.

The repository includes:

```text
scripts/run_scheduled_pipeline.sh
scripts/com.financialmarket.pipeline.plist.example
```

The template allows another macOS user to configure their own machine-specific LaunchAgent without committing local absolute paths to Git.

The scheduling flow is:

```text
launchd
→ run_scheduled_pipeline.sh
→ Docker Compose
→ existing CLI
```

The scheduler does not introduce separate Python business logic.

Detailed installation, verification, run-now, disable, and re-enable instructions are available in both setup guides.

---

## Stop the Project

Stop containers:

```bash
docker compose down
```

The PostgreSQL volume remains preserved.

Start again later:

```bash
docker compose up -d database
```

Then run the pipeline normally.

---

## Full Local Reset

To intentionally remove the local PostgreSQL volume:

```bash
docker compose down -v
```

This removes database state.

It does not remove raw files under:

```text
data/raw/
```

---

## Troubleshooting

Common issues covered by the setup guides include:

* Docker Desktop not running
* PostgreSQL not healthy
* port `5432` already in use
* multiple local repository copies
* invalid Twelve Data API key
* outdated pipeline Docker image
* scheduler installation and verification
* scheduled-run log inspection

Full troubleshooting:

* [English Setup Guide](docs/SETUP_GUIDE_EN.md)
* [Hebrew Setup Guide](docs/SETUP_GUIDE_HE.md)

---

## Documentation

### Setup

* [English Setup Guide](docs/SETUP_GUIDE_EN.md)
* [Hebrew Setup Guide](docs/SETUP_GUIDE_HE.md)

### Architecture

* [Project Walkthrough](docs/PROJECT_WALKTHROUGH.md)
* [Architecture Diagram](docs/diagrams/architecture.png)
* [Warehouse Schema Diagram](docs/diagrams/warehouse-schema.png)

### Interview Demonstration

* [Demo Guide](docs/DEMO_GUIDE.md)

---

## Important Design Decisions

Several choices are intentional rather than missing features.

### Sequential Multi-Ticker Processing

Tickers are processed sequentially.

The project intentionally does not use:

* threading
* multiprocessing
* async execution
* parallel API calls

The goal is deterministic execution and clear per-ticker state handling.

### Scheduling Outside Business Logic

Scheduling is handled by the operating system and shell wrapper rather than being embedded into Python.

This keeps:

```text
business logic
```

separate from:

```text
execution scheduling
```

### Provider Corrections

Historical market rows may be updated when the provider returns corrected values.

This is intentional.

The 3-day overlap and idempotent upserts work together to support those corrections.

### Independent Ticker State

Each ticker owns its own watermark.

A failure for one ticker does not affect the extraction state of another ticker.

---

## Intentional Non-Goals

This project intentionally does not include:

* Airflow
* Kubernetes
* parallel processing
* distributed execution
* web application
* frontend
* paid cloud infrastructure
* AWS
* S3
* EC2
* RDS

These technologies were not required for the scale or learning goals of the project.

---

## Zero-Cost Scope

The project is designed to remain runnable without paid infrastructure.

The core environment uses:

```text
local machine
+
Docker
+
PostgreSQL
+
GitHub Actions
+
Twelve Data
```

No paid cloud deployment is required.

---

## Portfolio Demonstration

For a structured technical interview walkthrough, use:

[Demo Guide](docs/DEMO_GUIDE.md)

It includes a demonstration sequence covering:

```text
fresh clone
→ configuration
→ Docker
→ pipeline execution
→ incremental behavior
→ database inspection
→ analytics
→ tests
→ CI
→ architecture
```
