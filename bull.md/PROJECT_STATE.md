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
```

Next sprint:

```text
Sprint 5 — Transformation and Normalization
```

The current working flow is:

```text
Twelve Data API
→ validated raw dict
→ immutable raw JSON
→ metadata sidecar
→ replayable Python dict
```

Sprint 4 deliverable was achieved:

```text
Successful API responses can be preserved, identified and replayed safely
without another Twelve Data request.
```

This matches the original project plan for the Raw Data Layer. :contentReference[oaicite:0]{index=0}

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

---

# Raw Storage Contract

A successful API response is preserved before any transformation:

```text
validated raw dict
→ safe filename
→ date-partitioned path
→ immutable raw JSON
→ metadata sidecar
```

Raw files are stored under:

```text
data/raw/YYYY/MM/DD/
```

Example:

```text
data/raw/2026/07/20/
├── AAPL_1day_20260720T155923241381Z.json
└── AAPL_1day_20260720T155923241381Z.metadata.json
```

The raw filename contains:

```text
symbol
interval
UTC timestamp
microseconds
Z suffix
```

---

# One Storage Event, One Timestamp

`store_raw_response()` captures one timezone-aware UTC timestamp:

```python
captured_at = datetime.now(timezone.utc)
```

The same timestamp is reused for:

* year, month and day partitioning
* raw filename
* metadata timestamp
* relationship between the raw file and its sidecar

No second timestamp is generated during the same storage event.

---

# Filename Safety

External values are validated before being used in filenames.

Allowed characters:

```text
letters
numbers
_
-
.
```

Invalid values raise:

```python
ValueError
```

Unsafe examples include:

```text
../
/
AAPL/backup
```

Values are validated deliberately and are not silently sanitized.

---

# Raw Metadata Sidecar

The provider response remains unchanged.

Pipeline audit metadata is stored in a separate sidecar file:

```text
<raw filename>.json
<raw filename>.metadata.json
```

Metadata fields:

```text
source
endpoint
symbol
interval
captured_at
raw_file_path
```

Example:

```json
{
  "source": "twelve_data",
  "endpoint": "time_series",
  "symbol": "AAPL",
  "interval": "1day",
  "captured_at": "2026-07-20T15:59:23.241381+00:00",
  "raw_file_path": "data/raw/2026/07/20/AAPL_1day_20260720T155923241381Z.json"
}
```

Metadata does not contain:

```text
API key
secret-bearing request URL
headers
account information
```

---

# Atomic File Writing

Raw and metadata files are not written directly to their final path.

Current flow:

```text
build temporary .tmp path
→ serialize complete JSON
→ replace final path
```

If serialization or writing fails:

```text
temporary file is deleted
original exception is raised again
```

Existing final files are not silently overwritten.

The current implementation protects against incomplete final files during normal single-process execution.

Parallel-write race conditions are not handled yet and are outside the current scope.

---

# Loading and Replay Contract

Implemented:

```text
raw JSON file
→ json.load()
→ Python dict
```

`load_raw_response()` verifies that the top-level JSON value is a dictionary.

If the file contains valid JSON but not a JSON object:

```python
ValueError(
    "raw response file must contain a JSON object"
)
```

It does not yet validate:

```text
meta
values
status
individual market observations
OHLC relationships
numeric values
dates
```

Those responsibilities belong to later transformation and validation stages.

---

# Replay Verification

Verified end-to-end:

```text
API request
→ validated raw dict
→ raw JSON file
→ load from disk
→ compare with original dict
```

Result:

```text
Replay matches original: True
```

This allows future processing without consuming another API request.

---

# Sanitized Replay Fixture

Created:

```text
tests/fixtures/twelve_data_aapl_daily_sample.json
```

The fixture includes:

* realistic Twelve Data metadata
* `status: ok`
* three daily observations
* original string-based numeric values
* no secrets
* no request URL
* no account information

Verified fixture replay:

```text
AAPL
ok
3
```

Purpose:

```text
development
future transformation tests
future validation tests
replay without internet
replay without API credits
deterministic examples
```

---

# Git Data Policy

Real generated raw data is local and ignored by Git.

Current `.gitignore` behavior includes:

```gitignore
data/raw/*
!data/raw/.gitkeep
*.tmp
```

Added:

```text
data/raw/.gitkeep
```

`.gitkeep` is an empty conventional placeholder that allows Git to preserve the directory structure even though Git does not track empty directories.

Previously tracked raw files were removed from the Git index without deleting the local copies.

Committed data should include:

```text
source code
documentation
small sanitized fixtures
configuration examples
```

Do not commit:

```text
real growing raw histories
API keys
.env
temporary files
database volumes
secret-bearing URLs
```

---

# Current Architecture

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
    ├── filename-component validation
    ├── one UTC capture timestamp
    ├── timestamped raw filename
    ├── date-partitioned path
    ├── atomic JSON writing
    ├── immutable source preservation
    ├── metadata sidecar
    └── replay loading contract
    ↓
data/raw/YYYY/MM/DD/*.json
```

A small replay fixture is stored separately:

```text
tests/fixtures/twelve_data_aapl_daily_sample.json
```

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
│   └── raw_storage.py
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
* create DataFrames
* convert numeric values
* transform observations
* connect to PostgreSQL
* contain warehouse logic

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
* loading raw responses for replay
* basic top-level JSON-object validation

Must not:

* call Twelve Data
* load secrets
* convert numeric values
* convert dates
* validate OHLC relationships
* create DataFrames
* connect to PostgreSQL
* calculate analytics

## `main.py`

Currently coordinates:

```text
request
→ save raw response and metadata
→ load raw response
→ replay verification
```

It should not own:

* filename construction
* JSON writing
* metadata structure
* transformation logic
* database logic

---

# Security Rules

* Never expose or log the API key.
* Never preserve secret-bearing request URLs in tracebacks.
* Keep `.env` ignored by Git.
* Do not place secrets inside raw or metadata files.
* Validate external values before using them in filesystem paths.
* Do not silently overwrite existing raw source files.
* Do not commit growing real raw datasets.

---

# Next Sprint

## Sprint 5 — Transformation and Normalization

Goal:

```text
raw Twelve Data response
→ clean normalized market-data representation
```

Topics to learn:

* nested JSON
* source metadata versus observations
* normalization
* transformation contracts
* typed records versus DataFrames
* numeric-string conversion
* date conversion
* preserving source context
* separation between transformation and validation

Planned implementation areas:

```text
parse provider metadata
extract values observations
convert numeric strings
convert date strings
attach symbol and source context
produce a clear normalized result
```

The exact transformation output contract must be taught and decided before implementation.

Do not automatically choose Pandas before comparing it with typed Python records.

---

# Not Yet Implemented

Do not assume these exist:

* `transform.py`
* normalized price records
* DataFrames
* numeric conversion
* date conversion
* financial-domain validation
* rejection structures
* PostgreSQL
* staging tables
* incremental extraction
* upserts
* deduplication
* warehouse tables
* pipeline run tracking
* pipeline state
* logging
* retries
* automated tests
* Docker
* scheduling
* reports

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

Do not provide complete project files unless explicitly requested.

Prioritize learning, architecture and engineering reasoning over quickly producing many functions.
````
