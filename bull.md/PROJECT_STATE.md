````markdown
# PROJECT_STATE.md

# Project Name

Financial Market Data Warehouse

---

# Project Goal

Build a production-style Data Engineering pipeline that retrieves real financial-market data from Twelve Data, preserves raw API responses, transforms and validates the data, loads it incrementally into PostgreSQL, and builds an analytical warehouse.

Target flow:

```text
Twelve Data API
→ API Client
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
* secrets and configuration management
* raw data preservation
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

**Sprint 1 completed.**
**Sprint 2 completed.**
**Sprint 3 completed.**

Next:

```text
Sprint 4 — Raw Data Layer
```

The project currently has:

* safe configuration loading
* a reusable Twelve Data API client
* network, HTTP, JSON, provider, and response-structure validation
* a working end-to-end smoke test

Raw responses are not yet saved to disk.

---

# Completed Sprints

## Sprint 1 — Feasibility, API Fundamentals, and Project Definition

Twelve Data passed the feasibility gate.

Verified using the real Basic 8 account:

```text
API credits per minute: 8
API credits per day: 800
```

Verified:

* `/time_series` is available
* `1day` interval works
* approximately five years of daily history are available
* required OHLCV fields are present
* stocks and ETFs are supported
* all approved initial symbols are available
* real `401` and `429` provider behavior was observed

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

Decision:

```text
Twelve Data is suitable for the project.
```

---

## Sprint 2 — Repository Setup and Configuration

Project location:

```text
~/Project/Pytrying/financial_market_data_warehouse
```

Created:

```text
financial_market_data_warehouse/
├── bull.md/
│   ├── DAILY_REPORT.md
│   ├── PROJECT_STATE.md
│   └── LEARNING_PROFILE.md
├── src/
│   ├── __init__.py
│   ├── config.py
│   └── main.py
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── .venv/
```

Implemented:

```python
get_twelve_data_api_key() -> str
```

Current configuration behavior:

* loads values from `.env`
* reads `TWELVE_DATA_API_KEY`
* fails fast when the variable is missing
* never prints the API key

Missing configuration raises:

```text
RuntimeError:
Missing required environment variable: TWELVE_DATA_API_KEY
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

The function currently:

1. validates `symbol`
2. validates `interval`
3. loads the API key through `config.py`
4. builds controlled query parameters
5. sends a `GET` request to `/time_series`
6. uses a request timeout
7. handles network failures
8. checks HTTP status
9. decodes JSON
10. detects provider-level errors
11. validates the outer successful-response structure
12. returns the validated raw provider dictionary

Current endpoint:

```text
https://api.twelvedata.com/time_series
```

Current timeout:

```text
10 seconds
```

Current controlled parameters:

```text
symbol
interval
apikey
```

---

# Current API Client Exceptions

## `TwelveDataConnectionError`

Represents failure to communicate with Twelve Data.

Currently used for:

```text
requests.exceptions.Timeout
requests.exceptions.ConnectionError
```

Example messages:

```text
Twelve Data request timed out
Could not connect to Twelve Data
```

## `TwelveDataHTTPError`

Represents HTTP `4xx` or `5xx` responses.

It stores:

```python
status_code: int
```

and a human-readable message.

Example:

```text
Twelve Data returned HTTP 404
```

The original Requests `HTTPError` is suppressed with:

```python
from None
```

Reason:

Requests may include the complete URL in the traceback, and the query string contains the API key.

## `TwelveDataAPIError`

Represents provider or response-contract failures.

Currently used for:

* malformed JSON
* provider payload with `status="error"`
* non-dictionary JSON
* missing or unexpected status
* invalid `meta`
* invalid `values`

---

# Current Response Validation

A returned object must currently satisfy:

```text
top-level object is a dict
status == "ok"
meta is a dict
values is a list
```

A provider error payload is checked before the general successful-status validation so its original message can be preserved.

Conceptual success contract:

```python
{
    "meta": {...},
    "values": [...],
    "status": "ok",
}
```

The API client does not yet validate:

* whether `values` is empty
* individual observation fields
* symbol agreement
* interval agreement
* numeric values
* dates
* OHLC relationships
* duplicate dates
* source ordering

Those responsibilities belong to later transformation and validation sprints.

---

# Verified End-to-End Flow

Current architecture:

```text
src/main.py
    ↓
src/api_client.py
    ├── src/config.py
    └── Twelve Data API
```

Successful smoke test:

```text
Symbol: AAPL
Status: ok
Observations: 30
```

The returned value is a validated raw Python dictionary.

Prices, volume, dates, and observation order remain unchanged from the provider response.

---

# Security Incident and Decision

During a deliberate invalid-symbol test, Requests included the full request URL in the original HTTP traceback.

Because the API key is passed as a query parameter, it appeared in that URL.

Actions completed:

* the exposed API key was revoked
* a new API key was created
* `.env` was updated locally
* the new key was not committed or shared
* HTTP exception chaining was changed to `from None`

Current security rule:

```text
Never expose, print, log, or preserve an exception chain that contains a secret-bearing request URL.
```

`.env` must remain ignored by Git.

---

# Current Repository Structure

```text
financial_market_data_warehouse/
├── bull.md/
│   ├── DAILY_REPORT.md
│   ├── PROJECT_STATE.md
│   └── LEARNING_PROFILE.md
│
├── src/
│   ├── __init__.py
│   ├── api_client.py
│   ├── config.py
│   └── main.py
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── .venv/
```

Do not assume additional modules exist.

Files should continue to be created only when their responsibility becomes necessary.

---

# Current Environment and Commands

Python version:

```text
Python 3.14.6
```

Activate environment:

```bash
source .venv/bin/activate
```

Run project:

```bash
python -m src.main
```

Current dependencies include:

```text
python-dotenv
requests
```

Dependencies are recorded in:

```text
requirements.txt
```

---

# Current Engineering Decisions

* Use Twelve Data as the initial provider.
* Use daily market data.
* Keep provider-specific logic inside `api_client.py`.
* Load secrets only through `config.py`.
* Validate local inputs before configuration or network work.
* Always use a request timeout.
* Separate network, HTTP, provider, JSON, and structure failures.
* Translate Requests exceptions into project-specific exceptions.
* Preserve HTTP status codes as structured exception data.
* Do not expose secret-bearing URLs through tracebacks.
* Return raw provider data without transformation.
* Do not mix API communication with storage.
* Do not introduce retries yet.
* Do not introduce logging yet.
* Do not add PostgreSQL or Docker before their planned sprints.
* Add files only when their responsibility becomes necessary.

---

# API Client Responsibility Boundary

`src/api_client.py` currently owns:

* Twelve Data endpoint
* API-key retrieval
* query parameters
* request timeout
* network communication
* HTTP status handling
* JSON decoding
* provider error detection
* basic response-level validation
* provider-specific exceptions

It must not:

* save JSON files
* create DataFrames
* convert numbers or dates
* validate financial observations
* connect to PostgreSQL
* calculate financial metrics
* create reports
* contain warehouse logic

---

# Not Yet Implemented

Do not assume these exist:

* `src/raw_storage.py`
* raw JSON files
* raw data path strategy
* JSON serialization
* raw replay
* transformation
* Pandas DataFrames
* numeric conversion
* date conversion
* domain validation
* PostgreSQL
* staging tables
* incremental loading
* upserts
* warehouse tables
* analytics
* retries
* logging
* automated tests
* Docker
* scheduling

---

# Next Sprint

## Sprint 4 — Raw Data Layer

Planned architecture:

```text
src/main.py
    ↓
src/api_client.py
    ↓
validated raw dict
    ↓
src/raw_storage.py
    ↓
local raw JSON file
```

Learn before implementation:

* why raw source responses are preserved
* raw zone versus transformed data
* immutability
* auditability
* replayability
* JSON serialization
* `json.dump()`
* `json.load()`
* `pathlib.Path`
* directory creation
* encoding
* file naming
* timestamps and run metadata
* atomic or safe file-writing considerations
* secret-safe storage

First implementation target:

Create:

```text
src/raw_storage.py
```

and one focused function that saves one successful raw Twelve Data response as a JSON file.

The first raw-storage function should:

* receive an already validated raw dictionary
* create its required directory
* serialize the dictionary as JSON
* use a controlled path
* return the saved file path

Do not yet implement:

* transformation
* PostgreSQL
* multi-symbol orchestration
* incremental loading
* retries
* complete raw-storage architecture

Sprint 4 deliverable:

```text
A successful API response can be preserved and replayed without another API request.
```

---

# Learning Workflow

For every new concept:

1. Explain what it means.
2. Explain why it exists.
3. Explain where it belongs in the architecture.
4. Teach the exact syntax.
5. Show a small unrelated example.
6. Explain common mistakes.
7. Give one focused task.
8. Let the user implement it.
9. Review only important issues.

Default language for Project 3 sessions:

```text
Hebrew
```

Code, identifiers, commands, database names, and technical syntax remain in English.

```
```
