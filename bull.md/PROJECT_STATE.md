````markdown
# PROJECT_STATE.md

# Project Name

Financial Market Data Warehouse

---

# Project Goal

Build a production-style Data Engineering pipeline that:

```text
Twelve Data API
→ Raw JSON Storage
→ Transformation and Validation
→ PostgreSQL Staging
→ Incremental Upserts
→ Analytical Warehouse
→ SQL Analytics
→ Reports and Portfolio Outputs
````

The project should demonstrate:

* external API ingestion
* secrets management
* raw data preservation
* replayability
* incremental loading
* upserts and deduplication
* idempotent pipeline execution
* PostgreSQL
* data warehouse modeling
* pipeline run and state tracking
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
```

Current sprint:

```text
Sprint 4 — Raw Data Layer
```

Sprint 4 is in progress.

The core raw-storage flow is working:

```text
Twelve Data API
→ validated raw dict
→ local JSON file
→ loaded raw dict for replay
```

A real response was saved, loaded again and successfully matched the original data.

Verified:

```text
Replay matches original: True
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
* `1day` interval works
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

Current configuration behavior:

* loads `.env`
* reads `TWELVE_DATA_API_KEY`
* fails clearly when the value is missing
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

# Sprint 4 — Raw Data Layer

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

## Current Storage Flow

```text
validated raw dict
→ build safe filename
→ build date-partitioned path
→ create directories
→ serialize JSON
→ save immutable raw file
```

Raw files are stored under:

```text
data/raw/YYYY/MM/DD/
```

Example:

```text
data/raw/2026/07/20/
└── AAPL_1day_20260720T141530123456Z.json
```

The filename contains:

```text
symbol
interval
UTC timestamp
microseconds
Z suffix
```

## Current Raw Storage Decisions

* Use `pathlib.Path`.
* Store raw responses before transformation.
* Use one captured timestamp for one storage operation.
* Use timezone-aware UTC.
* Include microseconds to reduce filename collisions.
* Use `mode="x"` to prevent silent overwriting.
* Create missing directories with `parents=True`.
* Use UTF-8 explicitly.
* Save human-readable JSON with `indent=2`.
* Keep API communication separate from storage.
* Validate external values before using them in filenames.
* Do not silently sanitize filename values.

Allowed filename-component characters:

```text
letters
numbers
_
-
.
```

Unsafe separators and path traversal values are rejected with `ValueError`.

## Replayability

Implemented:

```text
raw JSON file
→ json.load()
→ Python dict
```

Verified end-to-end:

```text
API request
→ validated raw dict
→ raw JSON file
→ load from disk
→ compare with original
```

Result:

```text
Replay matches original: True
```

This allows later transformation and validation to run without consuming another API request.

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
    ├── filename validation
    ├── UTC timestamped naming
    ├── date-partitioned paths
    ├── immutable JSON writing
    └── raw replay loading
    ↓
data/raw/YYYY/MM/DD/*.json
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
│       └── YYYY/
│           └── MM/
│               └── DD/
│                   └── *.json
│
├── src/
│   ├── __init__.py
│   ├── api_client.py
│   ├── config.py
│   ├── main.py
│   └── raw_storage.py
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
* basic response-contract validation

Must not:

* save raw files
* create DataFrames
* transform observations
* connect to PostgreSQL
* contain warehouse logic

## `raw_storage.py`

Owns:

* safe raw filenames
* raw directory paths
* directory creation
* JSON serialization
* immutable raw-file writing
* raw-response loading for replay

Must not:

* call Twelve Data
* load secrets
* convert numeric values
* convert dates
* validate financial observations
* create DataFrames
* connect to PostgreSQL
* calculate analytics

## `main.py`

Currently coordinates:

```text
request
→ save
→ replay verification
```

It should not own raw path or JSON-writing details.

---

# Security Rules

* Never expose or log the API key.
* Never preserve secret-bearing request URLs in tracebacks.
* Keep `.env` ignored by Git.
* Do not place secrets inside raw files.
* Validate external values before using them in filesystem paths.
* Do not silently overwrite existing raw source files.

---

# Not Yet Implemented

Do not assume these exist:

* complete raw metadata contract
* atomic file writing
* sanitized raw fixture
* transformation
* Pandas DataFrames
* numeric conversion
* date conversion
* financial-domain validation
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

# Next Steps

Continue and finish Sprint 4 — Raw Data Layer.

Remaining decisions and work:

* define the raw-storage contract
* decide what audit metadata belongs with a raw response
* decide whether metadata should be embedded or separate
* validate loaded raw JSON structure deliberately
* learn safe or atomic file writing
* decide whether real raw files remain ignored by Git
* create a small sanitized replay fixture
* perform final Sprint 4 review

Sprint 4 deliverable:

```text
Successful API responses can be preserved, identified and replayed safely
without another Twelve Data request.
```

Do not begin transformation, Pandas, PostgreSQL or incremental loading until Sprint 4 is complete.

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

```
```
