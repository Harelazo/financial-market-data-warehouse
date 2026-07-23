 

# PROJECT_STATE.md

# Project Name

Financial Market Data Warehouse

---

# Project Goal

Build a production-style Data Engineering pipeline:

```text
Twelve Data API
→ Raw JSON Storage
→ Transformation and Validation
→ PostgreSQL Staging
→ Pipeline Run and State Tracking
→ Incremental Extraction
→ Upserts and Deduplication
→ Analytical Warehouse
→ SQL Analytics
→ Reports and Portfolio Outputs
```

The project should demonstrate:

* external API ingestion
* secrets management
* raw data preservation
* replayability
* transformation and normalization
* explicit data validation
* PostgreSQL
* database constraints
* transactional loading
* incremental loading
* upserts and deduplication
* idempotent execution
* pipeline run and state tracking
* data warehouse modeling
* analytical SQL
* automated testing
* Docker
* scheduled execution
* professional documentation

---

# Current Status

Completed:

```text
Sprint 1 — Feasibility
Sprint 2 — Repository Setup and Configuration
Sprint 3 — API Client
Sprint 4 — Raw Data Layer
Sprint 5 — Transformation and Normalization
Sprint 6 — Validation
Sprint 7 — PostgreSQL Fundamentals and Docker Database
Sprint 8 — Staging Schema and Initial Load
```

Next:

```text
Sprint 9 — Pipeline Run History and State
```

The current working flow is:

```text
Twelve Data API
→ validated raw dictionary
→ immutable raw JSON
→ metadata sidecar
→ replayable Python dictionary
→ typed MarketPriceRecord objects
→ structured validation issues
→ PostgreSQL health check
→ schema and table initialization
→ initial-load existence check
→ transactional batch insert
→ market_data.daily_prices
```

Current deliverable:

```text
Successful market-data responses can be preserved, replayed, normalized,
validated and loaded into PostgreSQL staging.

PostgreSQL 18 runs reproducibly through Docker Compose.

The staging table protects required fields and business-key uniqueness.

Repeated pipeline execution currently skips the initial load when staging
already contains data.
```

Not started:

```text
pipeline run history
pipeline state
watermarks
incremental API extraction
overlap windows
upserts
warehouse modeling
analytical SQL
```

---

# Completed Sprints

## Sprint 1 — Feasibility

Twelve Data passed the feasibility gate.

Verified with the real account:

```text
API credits per minute: 8
API credits per day: 800
```

Verified:

* `/time_series` is available
* the `1day` interval works
* historical daily OHLCV data is available
* stocks and ETFs are supported
* the selected initial assets are available
* real provider error behavior was observed

Approved initial assets:

```text
AAPL
MSFT
NVDA
AMZN
GOOGL
META
JPM
SPY
QQQ
```

---

## Sprint 2 — Repository Setup and Configuration

Project location:

```text
~/Project/Pytrying/financial_market_data_warehouse
```

Environment:

```text
.venv
Python 3.14.6
```

Run command:

```bash
python -m src.main
```

Implemented:

```python
get_twelve_data_api_key() -> str
```

Configuration behavior:

* loads `.env`
* reads `TWELVE_DATA_API_KEY`
* raises a clear error when missing
* never prints or commits the API key
* keeps `.env` outside Git

---

## Sprint 3 — API Client

Created:

```text
src/api_client.py
```

Implemented:

```python
request_time_series(
    symbol: str,
    interval: str,
) -> dict
```

The API client:

1. validates local inputs
2. loads the API key
3. builds controlled query parameters
4. sends a Twelve Data request
5. uses a timeout
6. checks the HTTP status
7. decodes JSON
8. detects provider errors
9. validates the outer response structure
10. returns the unmodified successful provider dictionary

Custom exceptions:

```text
TwelveDataAPIError
TwelveDataConnectionError
TwelveDataHTTPError
```

`TwelveDataHTTPError` preserves:

```python
status_code: int
```

Secret-bearing request URLs are not exposed through chained HTTP exceptions.

Current successful response contract:

```python
{
    "meta": {...},
    "values": [...],
    "status": "ok",
}
```

The API client does not transform individual observations.

---

## Sprint 4 — Raw Data Layer

Created:

```text
src/raw_storage.py
```

Implemented:

```python
save_raw_response()
validate_filename_component()
build_raw_filename()
build_raw_file_path()
store_raw_response()
load_raw_response()
build_raw_metadata()
build_raw_metadata_path()
store_raw_metadata()
```

Raw responses are stored under:

```text
data/raw/YYYY/MM/DD/
```

Each storage event creates:

```text
<symbol>_<interval>_<timestamp>.json
<symbol>_<interval>_<timestamp>.metadata.json
```

Raw and metadata files use one shared timezone-aware UTC timestamp.

Atomic writing behavior:

```text
temporary .tmp file
→ complete JSON serialization
→ replace final path
```

Existing final files are not silently overwritten.

Pipeline metadata:

```text
source
endpoint
symbol
interval
captured_at
raw_file_path
```

Committed fixture:

```text
tests/fixtures/twelve_data_aapl_daily_sample.json
```

The fixture supports deterministic replay without consuming API credits.

---

## Sprint 5 — Transformation and Normalization

Created:

```text
src/transform.py
```

Typed record contract:

```python
@dataclass
class MarketPriceRecord:
    source_name: str
    symbol: str
    interval: str
    currency: str
    exchange: str
    price_date: date
    open_price: Decimal
    high_price: Decimal
    low_price: Decimal
    close_price: Decimal
    volume: int
    captured_at: datetime
    raw_file_path: str
```

Transformation functions:

```python
parse_price_date()
parse_price()
parse_volume()
parse_captured_at()
transform_observation()
transform_time_series_response()
```

Transformation behavior:

```text
provider metadata
+ raw observation
+ ingestion metadata
→ one typed normalized record
```

Conversion contract:

```text
date string        → datetime.date
price strings      → Decimal
volume string      → int
captured_at string → timezone-aware datetime
```

Every record preserves lineage to its source raw file.

Verified:

```text
live response → 30 MarketPriceRecord objects
fixture       → 3 MarketPriceRecord objects
```

---

## Sprint 6 — Validation

Created:

```text
src/validate.py
```

Validation issue contract:

```python
@dataclass
class MarketDataValidationIssue:
    symbol: str
    price_date: date
    field_name: str
    issue: str
```

Record-level checks:

```text
negative prices
negative volume
high below low
high below open
high below close
low above open
low above close
future price date
```

Collection-level check:

```text
duplicate symbol + price_date
```

Implemented:

```python
check_negative_prices()
check_negative_volume()
check_ohlc_relationships()
check_future_date()
check_duplicate_records()
validate_market_price_record()
validate_market_price_records()
```

Current validation duplicate key:

```python
(symbol, price_date)
```

Validation:

* returns structured issues
* does not silently modify records
* does not silently delete invalid records
* receives the current date explicitly
* separates record-level and collection-level rules

Verified:

```text
valid live records       → 0 issues
intentionally broken row → 6 issues
intentional duplicate    → duplicate_record
```

---

## Sprint 7 — PostgreSQL Fundamentals and Docker Database

Status:

```text
Completed
```

Goal achieved:

```text
Run a local PostgreSQL database reproducibly and connect to it safely.
```

### Concepts Learned

```text
PostgreSQL versus SQLite
embedded database versus database server
client-server architecture
database server versus logical database
database clients
connection parameters
Docker image
Docker container
Docker service
port mapping
named volumes
Docker Compose
environment-variable interpolation
container readiness
health checks
PostgreSQL data types
Psycopg driver
connection lifecycle
cursor lifecycle
query execution
fetchone()
PostgreSQL schemas
basic DDL
transactional schema initialization
```

### Docker Environment

Installed and verified:

```text
Docker Desktop
Docker Engine 29.6.2
Docker Compose v5.3.1
```

Architecture:

```text
Apple Silicon
aarch64
```

Verified Docker through:

```text
hello-world image
temporary hello-world container
Compose service lifecycle
```

### PostgreSQL Compose Service

Created:

```text
compose.yaml
```

Current service:

```yaml
services:
  database:
    image: postgres:18
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    ports:
      - "${POSTGRES_PORT}:5432"
    volumes:
      - postgres_data:/var/lib/postgresql
    healthcheck:
      test:
        - CMD-SHELL
        - pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  postgres_data:
```

PostgreSQL 18 volume mount:

```text
/var/lib/postgresql
```

Current resources:

```text
service: database
image: postgres:18
container port: 5432
host port: 5432
named volume: postgres_data
health check: pg_isready
```

Verified:

```text
container → running
health    → healthy
port      → localhost:5432
volume    → persistent
```

Named volume:

```text
financial_market_data_warehouse_postgres_data
```

Do not run:

```bash
docker compose down -v
```

unless intentionally deleting the local PostgreSQL data.

### PostgreSQL Configuration

Required local variables:

```text
POSTGRES_USER
POSTGRES_PASSWORD
POSTGRES_DB
POSTGRES_HOST
POSTGRES_PORT
```

Current non-secret values:

```text
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=financial_market_db
POSTGRES_USER=harry
```

The password remains local and must not be committed or printed.

### PostgreSQL Settings Contract

Added to `src/config.py`:

```python
@dataclass(frozen=True)
class PostgresSettings:
    host: str
    port: int
    dbname: str
    user: str
    password: str
```

Implemented:

```python
get_postgres_settings() -> PostgresSettings
```

Behavior:

```text
read required variables
→ detect missing values
→ convert POSTGRES_PORT to int
→ return immutable settings object
```

Configuration failures raise:

```python
RuntimeError
```

### Database Connection

Created:

```text
src/database.py
```

Implemented:

```python
create_connection() -> psycopg.Connection
```

Connection flow:

```text
get_postgres_settings()
→ psycopg.connect(...)
→ PostgreSQL connection
```

Implemented a real health query:

```python
check_database_connection() -> bool
```

Health-check flow:

```text
open connection
→ create cursor
→ execute SELECT 1
→ fetch one row
→ verify returned value equals 1
→ close cursor
→ commit/close connection
```

The function now proves that PostgreSQL can execute and return SQL results, not only that a network connection opened.

### Basic Schema Initialization

Implemented:

```python
initialize_database() -> None
```

Created:

```text
market_data
```

using:

```sql
CREATE SCHEMA IF NOT EXISTS market_data;
```

Verified through `psql`:

```sql
SELECT schema_name
FROM information_schema.schemata
WHERE schema_name = 'market_data';
```

Initialization is safely repeatable.

---

## Sprint 8 — Staging Schema and Initial Load

Status:

```text
Completed
```

Goal achieved:

```text
Store validated historical daily market data in PostgreSQL staging.
```

### Concepts Learned

```text
staging data layer
table grain
business key
surrogate key
primary key
composite unique constraint
NOT NULL constraints
parameterized SQL
DML versus DDL
executemany()
batch loading
transaction ownership
atomic rollback
SELECT EXISTS
database type adaptation
initial-load guard
```

### Staging Namespace

Current PostgreSQL namespace:

```text
market_data
```

Current staging table:

```text
market_data.daily_prices
```

Dedicated `staging`, `warehouse`, `operations` and `analytics` schemas have not yet been introduced.

### Table Grain

One row represents:

```text
one market-price observation
per data source
per symbol
per interval
per price date
```

Database business key:

```text
source_name
+ symbol
+ interval
+ price_date
```

`captured_at` is ingestion metadata and is not part of business identity.

Two extractions of the same source observation may have different capture times but still represent the same market observation.

### Table Definition

Implemented:

```python
create_market_prices_table(
    cursor: psycopg.Cursor,
) -> None
```

The table contains:

```text
price_id      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY
source_name   TEXT NOT NULL
symbol        TEXT NOT NULL
interval      TEXT NOT NULL
currency      TEXT NOT NULL
exchange      TEXT NOT NULL
price_date    DATE NOT NULL
open_price    NUMERIC NOT NULL
high_price    NUMERIC NOT NULL
low_price     NUMERIC NOT NULL
close_price   NUMERIC NOT NULL
volume        BIGINT NOT NULL
captured_at   TIMESTAMPTZ NOT NULL
raw_file_path TEXT NOT NULL
```

Business-key constraint:

```sql
CONSTRAINT uq_daily_prices_business_key UNIQUE (
    source_name,
    symbol,
    interval,
    price_date
)
```

The table uses both:

```text
price_id
→ generated technical row identity

source_name + symbol + interval + price_date
→ real business uniqueness
```

### Transactional Initialization

`initialize_database()` owns one connection and one cursor.

Initialization order:

```text
open transaction
→ create market_data schema
→ create daily_prices table
→ successful exit
→ commit
```

If table creation fails, the initialization transaction rolls back.

### Batch Loading

Implemented:

```python
load_market_price_records(
    records: list[MarketPriceRecord],
) -> None
```

Behavior:

```text
empty records list
→ return without opening a connection

non-empty records list
→ build parameter tuples
→ open one connection
→ open one cursor
→ cursor.executemany()
→ commit once
```

The insert excludes:

```text
price_id
```

because PostgreSQL generates it automatically.

The insert uses Psycopg `%s` parameters rather than string interpolation.

Python values remain typed:

```text
str
date
Decimal
int
timezone-aware datetime
```

Psycopg adapts them to PostgreSQL types.

### Initial Load

Verified:

```text
30 validated AAPL records
→ 30 rows in market_data.daily_prices
```

Verified generated IDs after a clean development load:

```text
minimum price_id → 1
maximum price_id → 30
```

### Duplicate Protection

The same historical batch was deliberately loaded again.

PostgreSQL raised:

```text
psycopg.errors.UniqueViolation
```

The violated constraint was:

```text
uq_daily_prices_business_key
```

Example conflicting key:

```text
(twelve_data, AAPL, 1day, 2026-07-22)
```

After the failed batch:

```text
row count remained 30
```

This proves:

```text
database-level uniqueness works
one failed row aborts the batch
the complete transaction rolls back
partial inserts are not committed
```

Current duplicate protection exists at two levels:

```text
Python validation
→ detects duplicates inside the current record collection

PostgreSQL unique constraint
→ detects conflicts with already stored records
```

### Database Read Verification

A temporary read function was used to fetch the latest stored row.

Verified Psycopg read-back mappings:

```text
PostgreSQL DATE        → Python date
PostgreSQL NUMERIC     → Python Decimal
PostgreSQL BIGINT      → Python int
PostgreSQL TIMESTAMPTZ → timezone-aware datetime
```

The temporary read helper can be removed because analytical reads will later receive a deliberate architecture.

### Initial-Load Guard

Implemented:

```python
market_prices_exist() -> bool
```

SQL:

```sql
SELECT EXISTS (
    SELECT 1
    FROM market_data.daily_prices
);
```

Behavior:

```text
(False,) → False
(True,)  → True
None     → False
```

Current pipeline rule:

```text
validation issues found
→ skip database load

no validation issues
+ staging table empty
→ perform initial historical load

no validation issues
+ staging table contains rows
→ skip initial historical load
```

This avoids duplicate errors during repeated development runs.

Important limitation:

```text
This is only an initial-load guard.
It is not incremental extraction.
It is not an upsert.
It does not compare stored dates with provider dates.
```

---

# Current Configuration Contract

## Twelve Data

```python
get_twelve_data_api_key() -> str
```

Reads:

```text
TWELVE_DATA_API_KEY
```

## PostgreSQL

```python
get_postgres_settings() -> PostgresSettings
```

Reads:

```text
POSTGRES_HOST
POSTGRES_PORT
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD
```

No connection value is hard-coded into database logic.

---

# Current Transformation Contract

Input:

```python
data: dict
ingestion_metadata: dict
```

Output:

```python
list[MarketPriceRecord]
```

The transformation layer assumes the required provider fields exist.

Malformed dates, numeric values or missing keys currently raise their original Python exceptions.

---

# Current Validation Contract

Input:

```python
records: list[MarketPriceRecord]
current_date: date
```

Output:

```python
list[MarketDataValidationIssue]
```

An empty list means:

```text
none of the currently implemented validation rules were violated
```

It does not prove that every possible market-data rule was checked.

Current validation duplicate key:

```text
symbol + price_date
```

Current PostgreSQL uniqueness key is stronger:

```text
source_name + symbol + interval + price_date
```

This difference may be reviewed later if validation becomes provider- or interval-aware.

---

# Current Database Contract

Configuration:

```python
PostgresSettings
```

Connection:

```python
create_connection() -> psycopg.Connection
```

SQL health check:

```python
check_database_connection() -> bool
```

Initialization:

```python
initialize_database() -> None
```

Table DDL:

```python
create_market_prices_table(
    cursor: psycopg.Cursor,
) -> None
```

Batch load:

```python
load_market_price_records(
    records: list[MarketPriceRecord],
) -> None
```

Initial-load existence check:

```python
market_prices_exist() -> bool
```

Current connection path:

```text
src/main.py
→ src/database.py
→ src/config.py
→ Psycopg
→ localhost:5432
→ Docker port mapping
→ PostgreSQL 18
→ financial_market_db
→ market_data.daily_prices
```

No general query-execution abstraction exists.

No upsert helper exists.

No pipeline-run or pipeline-state tables exist.

---

# Current Pipeline

```text
src/main.py
    ↓
src/api_client.py
    ├── src/config.py
    └── Twelve Data API
    ↓
validated raw dictionary
    ↓
src/raw_storage.py
    ├── safe filenames
    ├── UTC capture timestamp
    ├── date-partitioned paths
    ├── atomic raw writing
    ├── immutable source preservation
    ├── metadata sidecar
    └── replay loading
    ↓
raw response + ingestion metadata
    ↓
src/transform.py
    ├── metadata extraction
    ├── observation normalization
    ├── date conversion
    ├── Decimal conversion
    ├── volume conversion
    └── lineage preservation
    ↓
list[MarketPriceRecord]
    ↓
src/validate.py
    ├── negative-value checks
    ├── OHLC relationship checks
    ├── future-date check
    ├── duplicate-key check
    └── structured issues
    ↓
list[MarketDataValidationIssue]
    ↓
src/database.py
    ├── load PostgresSettings
    ├── open PostgreSQL connection
    ├── execute SELECT 1 health query
    ├── initialize schema
    ├── initialize staging table
    ├── check whether staging contains rows
    └── batch insert validated records
    ↓
PostgreSQL 18 through Docker Compose
    ↓
market_data.daily_prices
```

---

# Current `main.py` Responsibilities

`main.py` currently coordinates:

```text
request market data
→ print response summary
→ save raw response and metadata
→ replay raw response
→ load metadata sidecar
→ transform observations
→ validate records
→ print validation summary
→ check PostgreSQL availability
→ initialize schema and table
→ skip load when validation fails
→ check whether initial data already exists
→ perform or skip initial staging load
```

Current repeated-run behavior:

```text
market_data.daily_prices contains rows
→ initial load skipped
→ no UniqueViolation
```

Current limitation:

```text
main.py still performs a real Twelve Data API request on every run
and consumes API credits even when the staging load is skipped.
```

This will be addressed through pipeline state and incremental extraction in later sprints.

`main.py` should not own:

* API implementation
* secret loading
* filename construction
* JSON serialization
* field-conversion rules
* validation business rules
* PostgreSQL connection details
* SQL statements
* table definitions
* warehouse logic

---

# Current Repository Structure

```text
financial_market_data_warehouse/
├── bull.md/
│   ├── DAILY_REPORT.md
│   ├── PROJECT_STATE.md
│   └── LEARNING_PROFILE.md
│
├── data/
│   └── raw/
│       └── .gitkeep
│
├── src/
│   ├── __init__.py
│   ├── api_client.py
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── raw_storage.py
│   ├── transform.py
│   └── validate.py
│
├── tests/
│   └── fixtures/
│       └── twelve_data_aapl_daily_sample.json
│
├── .env
├── .env.example
├── .gitignore
├── compose.yaml
├── requirements.txt
└── .venv/
```

Do not assume additional modules exist.

Files should be added only when their responsibility becomes necessary.

---

# Responsibility Boundaries

## `config.py`

Owns:

* environment loading
* required configuration validation
* Twelve Data API key
* PostgreSQL connection settings
* conversion of PostgreSQL port to `int`

Must not:

* perform API requests
* open database connections
* execute SQL
* save raw files
* transform records
* validate financial data

---

## `api_client.py`

Owns:

* provider endpoint
* request parameters
* timeout
* HTTP handling
* JSON decoding
* provider error detection
* outer response validation

Must not:

* save raw files
* transform observations
* connect to PostgreSQL
* contain database SQL

---

## `raw_storage.py`

Owns:

* safe raw filenames
* date-partitioned paths
* raw serialization
* atomic file writing
* metadata sidecars
* replay loading

Must not:

* call the API
* transform records
* validate market values
* connect to PostgreSQL

---

## `transform.py`

Owns:

* typed normalized record contract
* provider metadata extraction
* observation conversion
* date and numeric parsing
* lineage preservation

Must not:

* call the API
* write raw files
* decide financial validity
* connect to PostgreSQL
* create SQL schemas or tables

---

## `validate.py`

Owns:

* validation issue contract
* record-level validation
* collection-level duplicate detection
* issue aggregation

Must not:

* transform source strings
* modify normalized records
* connect to PostgreSQL
* decide transaction behavior

---

## `database.py`

Currently owns:

* opening PostgreSQL connections through Psycopg
* using validated PostgreSQL settings
* executing the SQL health query
* cursor and connection lifecycle
* schema initialization
* staging-table initialization
* staging-table constraints
* parameterized staging inserts
* transactional batch loading
* staging-row existence checks

Must not currently own:

* environment-variable loading
* API logic
* raw-file storage
* transformation
* validation
* incremental API extraction
* warehouse modeling
* analytical reporting

Its responsibility will continue to expand gradually as operational tables and state logic become necessary.

---

## `main.py`

Owns orchestration only.

It should call stage-specific functions without containing their implementation details.

---

# Security Rules

* Never expose or log the Twelve Data API key.
* Never expose or log the PostgreSQL password.
* Keep `.env` ignored by Git.
* Keep secrets out of `compose.yaml`.
* Do not paste complete `docker compose config` output publicly because it resolves environment values.
* Never preserve secret-bearing request URLs in tracebacks.
* Do not put secrets in raw files or metadata.
* Do not commit PostgreSQL data volumes.
* Validate external values before using them in paths.
* Do not silently overwrite raw source files.
* Keep sanitized fixtures free of secrets.
* Do not interpolate untrusted values directly into SQL.
* Use parameterized SQL for data values.

---

# Data Integrity Principles

* Preserve raw provider responses before transformation.
* Never silently modify source data.
* Use typed records between transformation and validation.
* Use `Decimal` for financial prices.
* Keep transformation separate from validation.
* Report invalid data explicitly.
* Preserve raw-file lineage.
* Treat `(symbol, price_date)` as the current validation duplicate key.
* Treat `(source_name, symbol, interval, price_date)` as the staging business key.
* Keep `captured_at` as lineage metadata, not business identity.
* Protect required database fields with `NOT NULL`.
* Use a generated surrogate primary key for technical row identity.
* Use a composite unique constraint for business integrity.
* Use transactions to prevent partial batch loads.
* Do not rely only on Python validation for database integrity.
* Do not rely only on Pandas duplicate removal.
* Keep PostgreSQL data in a persistent named volume.
* Do not delete the database volume unintentionally.
* Do not silently ignore duplicate conflicts before upsert behavior is intentionally designed.

---

# Verified Behavior

## API and Raw Flow

```text
request successful
→ 30 observations returned
→ raw file saved
→ metadata sidecar saved
→ replay matches original
```

## Transformation and Validation

```text
30 normalized records
→ 0 validation issues
```

Fixture:

```text
sanitized raw fixture
→ replay without internet
→ 3 typed records
```

## PostgreSQL Environment

```text
Docker Compose starts PostgreSQL 18
→ persistent volume mounted
→ port 5432 published
→ health check becomes healthy
→ psql connects successfully
→ database name verified
→ user verified
→ Python connects through Psycopg
→ SELECT 1 returns 1
```

## Schema and Table

```text
market_data schema exists
→ daily_prices table exists
→ primary key exists
→ NOT NULL constraints exist
→ business-key unique constraint exists
```

## Initial Load

```text
30 validated MarketPriceRecord objects
→ executemany()
→ one PostgreSQL transaction
→ 30 staging rows
```

## Duplicate and Rollback Test

```text
same business keys loaded again
→ UniqueViolation
→ transaction rolled back
→ row count remained 30
```

## Repeated Pipeline Run

```text
staging table contains rows
→ market_prices_exist() returns True
→ initial load skipped
→ pipeline does not attempt duplicate insert
```

---

# Sprint 9 — Pipeline Run History and State

## Status

```text
Not started
```

## Goal

The pipeline should record every execution and know the latest successfully processed market date for each source, symbol and interval.

## Planned Concepts

```text
pipeline control tables
pipeline run
pipeline state
run ID
watermark
success semantics
failure semantics
started_at and finished_at
operational metadata
state advancement
```

## Planned Operational Tables

### `pipeline_run`

Provisional grain:

```text
one row per pipeline execution
```

Possible fields:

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

Possible statuses:

```text
running
success
failed
partial
```

The final design must be taught before implementation.

### `pipeline_state`

Provisional grain:

```text
one row per data source, symbol and interval
```

Possible fields:

```text
source_name
symbol
interval
last_successful_date
last_successful_run_id
updated_at
```

Purpose:

```text
support future incremental extraction
```

The database should become the main source of pipeline state.

Do not rely only on a local file to track the latest processed date.

## Required Design Questions

Before writing DDL, decide:

```text
What exactly counts as one pipeline run?
When is a run considered successful?
Should validation issues produce failed, partial or successful status?
When may pipeline_state advance?
What should happen when raw storage succeeds but database loading fails?
Should state be tracked per asset and interval?
Which operations must share one database transaction?
```

## Sprint 9 Boundary

Sprint 9 may implement:

```text
pipeline_run table
pipeline_state table
start-run recording
success recording
failure recording
last successful date storage
state update after successful processing
```

Do not implement yet:

```text
incremental API date-range calculation
overlap windows
ON CONFLICT staging upserts
provider correction handling
warehouse dimensions
fact tables
analytical SQL
```

---

# Not Yet Implemented

Do not assume these exist:

* pipeline-run table
* pipeline-state table
* generated run IDs in application flow
* run status updates
* failure recording
* row-count run metrics
* watermarks
* last-successful-date lookup
* incremental API extraction
* overlap-window policy
* staging upserts
* corrected-record updates
* idempotent loading
* warehouse schemas
* warehouse dimensions
* fact tables
* analytical SQL
* PostgreSQL integration tests
* structured logging
* retries
* scheduling
* reports
* portfolio diagrams

---

# Near-Term Sprint Order

```text
Sprint 9
Pipeline Run History and State

Sprint 10
Incremental Extraction

Sprint 11
Upserts, Deduplication and Idempotency

Sprint 12
Warehouse Modeling

Sprint 13
Warehouse Loading

Sprint 14
Analytical SQL
```

Do not skip directly to incremental extraction, upserts or warehouse modeling.

---

# Learning Workflow

For every new concept:

1. Explain what it means.
2. Explain why it exists.
3. Explain where it fits in the architecture.
4. Teach the exact syntax.
5. Show a small unrelated example.
6. Explain important mistakes.
7. Give one focused task.
8. Let the user implement it.
9. Review only important issues.

Default language:

```text
English
```

Code, commands, SQL and identifiers remain in English.

Keep explanations concise but complete.

Move at a good pace.

Do not provide full project files unless explicitly requested.

Do not introduce concepts before their sprint unless needed to explain an architectural boundary.

---

# Next Session Start

Begin:

```text
Sprint 9 — Pipeline Run History and State
```

Current starting point:

```text
Sprints 1–8 are complete.

PostgreSQL 18 runs through Docker Compose.

market_data.daily_prices contains 30 AAPL daily observations.

Database initialization is repeatable.

Batch loading is transactional.

The unique business-key constraint prevents duplicate observations.

Repeated runs currently skip the initial load when staging contains data.
```

First topic:

```text
What a pipeline run represents
→ why operational run history is needed
→ define the grain and lifecycle of pipeline_run
```

Then:

```text
running / success / failed statuses
→ run timestamps and metrics
→ basic pipeline_run DDL
```

After that:

```text
pipeline_state
→ watermarks
→ last successful date per source, symbol and interval
→ safe state advancement
```

Do not begin incremental API extraction until Sprint 9 state semantics are complete.
