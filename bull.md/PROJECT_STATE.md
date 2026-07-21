````markdown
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
→ Incremental Upserts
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
```

Next sprint:

```text
Sprint 7 — PostgreSQL Fundamentals and Docker Database
```

The current working flow is:

```text
Twelve Data API
→ validated raw dict
→ immutable raw JSON
→ metadata sidecar
→ replayable Python dict
→ typed normalized records
→ structured validation issues
```

Current deliverable:

```text
Successful API responses can be preserved, replayed, transformed into typed
market-price records and validated explicitly before database loading.
```

PostgreSQL, staging tables, incremental loading, upserts and warehouse modeling have not started.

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
* `1day` interval works
* historical daily OHLCV data is available
* stocks and ETFs are supported
* selected initial assets are available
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

Current dependencies include:

```text
python-dotenv
requests
```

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
6. checks HTTP status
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

The original Requests HTTP exception is suppressed with:

```python
from None
```

Reason:

```text
The original exception may contain the complete secret-bearing request URL.
```

Current successful response contract:

```python
{
    "meta": {...},
    "values": [...],
    "status": "ok",
}
```

The API client does not transform dates, prices, volume, ordering or individual observations.

---

## Sprint 4 — Raw Data Layer

Created:

```text
src/raw_storage.py
```

Implemented:

```python
save_raw_response(
    data: dict,
    file_path: Path,
) -> Path
```

```python
validate_filename_component(
    value: str,
) -> str
```

```python
build_raw_filename(
    symbol: str,
    interval: str,
    captured_at: datetime,
) -> str
```

```python
build_raw_file_path(
    symbol: str,
    interval: str,
    captured_at: datetime,
) -> Path
```

```python
store_raw_response(
    data: dict,
    symbol: str,
    interval: str,
) -> Path
```

```python
load_raw_response(
    file_path: Path,
) -> dict
```

```python
build_raw_metadata(
    symbol: str,
    interval: str,
    captured_at: datetime,
    raw_file_path: Path,
) -> dict
```

```python
build_raw_metadata_path(
    raw_file_path: Path,
) -> Path
```

```python
store_raw_metadata(
    symbol: str,
    interval: str,
    captured_at: datetime,
    raw_file_path: Path,
) -> Path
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

The same timezone-aware UTC timestamp is reused for:

* directory partitioning
* raw filename
* metadata timestamp
* relationship between raw data and its sidecar

Raw and metadata files use atomic writing:

```text
temporary .tmp file
→ complete JSON serialization
→ replace final path
```

Existing final files are not silently overwritten.

The provider response remains unchanged.

Pipeline metadata is stored separately:

```text
source
endpoint
symbol
interval
captured_at
raw_file_path
```

`load_raw_response()` verifies that the top-level JSON value is a dictionary.

Real raw histories are ignored by Git.

Committed fixture:

```text
tests/fixtures/twelve_data_aapl_daily_sample.json
```

The fixture supports deterministic replay without internet access or API credits.

---

## Sprint 5 — Transformation and Normalization

Created:

```text
src/transform.py
```

Implemented typed normalized record:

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

The transformation output uses typed Python records rather than Pandas DataFrames.

Reason:

* clearer pipeline contract
* explicit field types
* simpler unit testing
* no unnecessary Pandas dependency in core parsing
* suitable input for validation and later PostgreSQL loading

Implemented conversion functions:

```python
parse_price_date(
    value: str,
) -> date
```

```python
parse_price(
    value: str,
) -> Decimal
```

```python
parse_volume(
    value: str,
) -> int
```

```python
parse_captured_at(
    value: str,
) -> datetime
```

Implemented observation transformation:

```python
transform_observation(
    observation: dict,
    source_name: str,
    symbol: str,
    interval: str,
    currency: str,
    exchange: str,
    captured_at: datetime,
    raw_file_path: str,
) -> MarketPriceRecord
```

Implemented full-response transformation:

```python
transform_time_series_response(
    data: dict,
    ingestion_metadata: dict,
) -> list[MarketPriceRecord]
```

Transformation behavior:

```text
provider metadata
+ raw observation
+ pipeline ingestion metadata
→ one typed normalized market-price record
```

Provider metadata supplies:

```text
symbol
interval
currency
exchange
```

Observation fields supply:

```text
datetime
open
high
low
close
volume
```

Pipeline metadata supplies:

```text
source
captured_at
raw_file_path
```

Conversion contract:

```text
date string       → datetime.date
price strings     → Decimal
volume string     → int
captured_at string → timezone-aware datetime
```

`captured_at` is parsed once per response and reused for every record.

Every normalized record preserves lineage to its source raw file.

Verified:

```text
live API response → 30 MarketPriceRecord objects
sanitized fixture → 3 MarketPriceRecord objects
```

Fixture transformation works without internet access or API credits.

---

## Sprint 6 — Validation

Created:

```text
src/validate.py
```

Implemented validation issue contract:

```python
@dataclass
class MarketDataValidationIssue:
    symbol: str
    price_date: date
    field_name: str
    issue: str
```

Validation reports structured issues.

It does not:

* silently delete invalid records
* silently replace invalid values
* automatically correct provider data
* return only a generic boolean

Implemented record-level checks:

```python
check_negative_prices(
    record: MarketPriceRecord,
) -> list[MarketDataValidationIssue]
```

Checks:

```text
open_price >= 0
high_price >= 0
low_price >= 0
close_price >= 0
```

Implemented:

```python
check_negative_volume(
    record: MarketPriceRecord,
) -> list[MarketDataValidationIssue]
```

Checks:

```text
volume >= 0
```

Implemented:

```python
check_ohlc_relationships(
    record: MarketPriceRecord,
) -> list[MarketDataValidationIssue]
```

Checks:

```text
high_price >= low_price
high_price >= open_price
high_price >= close_price
low_price <= open_price
low_price <= close_price
```

Possible issue codes:

```text
high_below_low
high_below_open
high_below_close
low_above_open
low_above_close
```

Implemented deterministic future-date validation:

```python
check_future_date(
    record: MarketPriceRecord,
    current_date: date,
) -> list[MarketDataValidationIssue]
```

The current date is passed explicitly rather than read inside the validation function.

This keeps the function deterministic and easier to test.

Implemented record coordinator:

```python
validate_market_price_record(
    record: MarketPriceRecord,
    current_date: date,
) -> list[MarketDataValidationIssue]
```

It combines:

```text
negative price issues
negative volume issues
OHLC relationship issues
future-date issues
```

Implemented collection-level duplicate detection:

```python
check_duplicate_records(
    records: list[MarketPriceRecord],
) -> list[MarketDataValidationIssue]
```

Temporary business key:

```python
(symbol, price_date)
```

Duplicate detection uses:

```python
set[tuple[str, date]]
```

The first occurrence is accepted.

Every later occurrence creates:

```text
issue="duplicate_record"
field_name="symbol,price_date"
```

Implemented collection coordinator:

```python
validate_market_price_records(
    records: list[MarketPriceRecord],
    current_date: date,
) -> list[MarketDataValidationIssue]
```

It:

1. validates every record individually
2. checks the full collection for duplicate keys
3. returns one combined issue list

Manual verification:

```text
valid live records → 0 validation issues
```

An intentionally broken record produced six explicit issues, including:

```text
negative_price
negative_volume
high_below_low
high_below_close
low_above_open
future_date
```

An intentional duplicate produced:

```text
duplicate_record
```

Validation is connected to `main.py`.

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

Expected input structure:

```python
{
    "meta": {
        "symbol": str,
        "interval": str,
        "currency": str,
        "exchange": str,
        ...
    },
    "values": [
        {
            "datetime": str,
            "open": str,
            "high": str,
            "low": str,
            "close": str,
            "volume": str,
        },
        ...
    ],
    "status": "ok",
}
```

Expected ingestion metadata:

```python
{
    "source": str,
    "captured_at": str,
    "raw_file_path": str,
    ...
}
```

The transformation layer assumes required fields exist.

Missing fields, malformed numeric strings and invalid date strings currently raise their original Python exceptions.

Detailed structural rejection strategy has not been implemented yet.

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
no implemented validation rule was violated
```

It does not prove that every possible financial-data rule has been checked.

Current implemented rules:

```text
non-negative OHLC prices
non-negative volume
valid OHLC range relationships
no future price dates
no duplicate symbol + price_date rows
```

---

# Current Pipeline

```text
src/main.py
    ↓
src/api_client.py
    ├── src/config.py
    └── Twelve Data API
    ↓
validated raw dict
    ↓
src/raw_storage.py
    ├── safe filenames
    ├── one UTC capture timestamp
    ├── date-partitioned paths
    ├── atomic raw writing
    ├── immutable source preservation
    ├── metadata sidecar
    └── replay loading
    ↓
raw response dict + ingestion metadata dict
    ↓
src/transform.py
    ├── provider metadata extraction
    ├── observation normalization
    ├── date conversion
    ├── Decimal price conversion
    ├── integer volume conversion
    ├── ingestion timestamp conversion
    └── lineage preservation
    ↓
list[MarketPriceRecord]
    ↓
src/validate.py
    ├── negative-price checks
    ├── negative-volume check
    ├── OHLC relationship checks
    ├── future-date check
    ├── duplicate business-key check
    └── structured validation report
```

---

# Current `main.py` Responsibilities

`main.py` currently coordinates:

```text
request market data
→ print basic response summary
→ save raw response and metadata
→ replay raw response
→ load metadata sidecar
→ transform raw data
→ validate normalized records
→ print transformation and validation summaries
```

It should not own:

* API request implementation
* secret loading
* filename construction
* JSON writing
* metadata structure
* field conversion rules
* validation business rules
* database logic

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
├── requirements.txt
└── .venv/
```

Do not assume additional modules exist.

Files should be created only when their responsibility becomes necessary.

---

# Responsibility Boundaries

## `config.py`

Owns:

* environment loading
* required API-key validation

Must not:

* perform requests
* save files
* transform data
* validate market records
* connect to PostgreSQL

---

## `api_client.py`

Owns:

* provider endpoint
* query parameters
* network requests
* timeout
* HTTP handling
* JSON decoding
* provider error detection
* basic outer response validation

Must not:

* save raw files
* create normalized records
* convert numeric values
* validate OHLC relationships
* connect to PostgreSQL
* contain warehouse logic

---

## `raw_storage.py`

Owns:

* safe raw filenames
* raw directory paths
* timestamped storage events
* directory creation
* JSON serialization
* atomic file writing
* immutable raw preservation
* audit metadata sidecars
* loading JSON objects for replay
* basic top-level dictionary validation

Must not:

* call Twelve Data
* load secrets
* convert numeric values
* convert dates
* validate OHLC relationships
* create normalized records
* connect to PostgreSQL
* calculate analytics

---

## `transform.py`

Owns:

* transformation output contract
* provider metadata extraction
* observation extraction
* numeric-string conversion
* date conversion
* ingestion timestamp conversion
* creation of typed normalized records
* preservation of provider and pipeline context
* preservation of raw-file lineage

Must not:

* call Twelve Data
* read environment variables
* write raw files
* decide whether financial values are valid
* silently repair source data
* connect to PostgreSQL
* calculate warehouse analytics

---

## `validate.py`

Owns:

* validation issue contract
* record-level financial-data checks
* collection-level duplicate detection
* structured issue aggregation
* deterministic validation behavior

Must not:

* transform strings into typed values
* modify normalized records
* silently delete invalid records
* call the API
* read or write raw files
* connect to PostgreSQL
* decide database transaction behavior

---

## `main.py`

Owns orchestration only.

Current flow:

```text
request
→ raw preservation
→ replay
→ transformation
→ validation
```

Must not own stage-specific implementation details.

---

# Security Rules

* Never expose or log the API key.
* Never preserve secret-bearing request URLs in tracebacks.
* Keep `.env` ignored by Git.
* Do not place secrets inside raw or metadata files.
* Validate external values before using them in filesystem paths.
* Do not silently overwrite existing raw source files.
* Do not commit growing real raw datasets.
* Keep sanitized fixtures free of secrets and account information.

---

# Data Integrity Principles

* Preserve raw provider responses before transformation.
* Never silently modify raw source data.
* Use typed normalized records between transformation and validation.
* Use `Decimal` for prices rather than `float`.
* Keep transformation separate from validation.
* Report invalid data explicitly.
* Preserve lineage back to the raw source file.
* Treat `(symbol, price_date)` as the current provisional daily-price business key.
* Database constraints will later provide additional integrity protection.
* Pandas duplicate removal will not be the main deduplication strategy.

---

# Verified Behavior

Live API flow:

```text
request successful
→ 30 observations returned
→ raw file saved
→ metadata sidecar saved
→ replay matches original
→ 30 normalized records created
→ 0 validation issues
```

Fixture flow:

```text
sanitized raw fixture
→ replay without internet
→ 3 normalized typed records
```

Broken-record verification:

```text
invalid values
→ multiple structured validation issues
```

Duplicate verification:

```text
same symbol and date repeated
→ duplicate_record issue
```

---

# Next Sprint

## Sprint 7 — PostgreSQL Fundamentals and Docker Database

Goal:

```text
Run a local PostgreSQL database reproducibly and connect to it safely.
```

Topics to learn:

* PostgreSQL versus SQLite
* embedded database versus database server
* database client and server
* connection parameters
* host
* port
* database name
* username and password
* PostgreSQL data types
* Docker image
* Docker container
* port mapping
* persistent volume
* Docker Compose
* database health checks

Planned implementation areas:

```text
Docker Compose PostgreSQL service
database environment configuration
PostgreSQL client dependency
connection module
connection health check
basic schema initialization
```

The exact database configuration and connection contract must be taught before implementation.

Do not begin staging-table design until PostgreSQL fundamentals and the local database environment work correctly.

---

# Not Yet Implemented

Do not assume these exist:

* PostgreSQL
* PostgreSQL client dependency
* Dockerfile
* `docker-compose.yml`
* database connection module
* database schemas
* staging tables
* initial database loading
* database constraints
* database transactions
* incremental extraction
* pipeline state
* run-history tables
* watermarks
* upserts
* database-level deduplication
* idempotent loading
* warehouse dimensions
* warehouse fact tables
* analytical SQL
* logging
* retries
* automated tests
* scheduling
* reports
* portfolio diagrams

---

# Near-Term Sprint Order

```text
Sprint 7
PostgreSQL Fundamentals and Docker Database

Sprint 8
Staging Schema and Initial Load

Sprint 9
Pipeline Run History and State

Sprint 10
Incremental Extraction

Sprint 11
Upserts, Deduplication and Idempotency

Sprint 12
Warehouse Modeling
```

Do not skip directly to incremental loading or warehouse modeling.

---

# Learning Workflow

For every new concept:

1. Explain what it means.
2. Explain why it exists.
3. Explain where it fits in the architecture.
4. Teach the exact syntax.
5. Show a small unrelated example.
6. Explain common mistakes.
7. Give one focused task.
8. Let the user implement it.
9. Review only important issues.

Default language:

```text
Hebrew
```

Code, identifiers, commands and technical syntax remain in English.

Keep explanations complete but move at a good pace.

Do not split every trivial line into a separate task when several closely related concepts can be taught together.

Do not provide complete project files unless explicitly requested.

Prioritize learning, architecture and engineering reasoning over quickly adding tools.

---

# Next Session Start

Before beginning Sprint 7:

```text
commit and push Sprints 5–6
```

Then start with:

```text
PostgreSQL versus SQLite
database server versus embedded database
Docker image versus container
port mapping and persistent volumes
```

Do not create staging tables, incremental logic or warehouse models during the initial PostgreSQL setup.
````
