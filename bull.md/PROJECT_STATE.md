
````markdown
# PROJECT_STATE.md

# Project Name

Financial Market Data Warehouse

---

# Project Goal

Build a production-style Data Engineering pipeline that retrieves real financial-market data from Twelve Data, preserves raw API responses, transforms and validates the data, loads it incrementally into PostgreSQL, and creates an analytical warehouse.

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

Next:

```text
Sprint 3 — API Client
```

The project currently has a safe repository and configuration foundation, but no Python API request implementation yet.

---

# Sprint 1 — Feasibility Result

Twelve Data passed the mandatory feasibility gate.

Verified using the real Basic 8 account:

```text
API credits per minute: 8
API credits per day: 800
```

Successful endpoint:

```text
/time_series
```

Successful interval:

```text
1day
```

Verified historical access:

```text
Symbol: AAPL
Requested range: 2021-01-01 to 2026-07-17
Observations returned: 1,389
Oldest observation: 2021-01-04
```

Verified response fields:

```text
datetime
open
high
low
close
volume
```

Verified metadata:

```text
symbol
interval
currency
exchange
exchange_timezone
mic_code
type
```

Verified symbols:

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

Both stocks and ETFs are available.

Observed provider errors:

```text
401
→ missing or invalid API key

429
→ minute credit limit exceeded
```

Decision:

```text
Twelve Data is suitable for the project.
```

---

# Sprint 2 — Repository and Configuration

Project location:

```text
~/Project/Pytrying/financial_market_data_warehouse
```

Current repository foundation:

```text
financial_market_data_warehouse/
├── bull.md/
│   ├── DAILY_REPORT.md
│   ├── PROJECT_STATE.md
│   └── LEARNING_PROFILE.md
│
├── src/
│   ├── __init__.py
│   ├── config.py
│   └── main.py
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── .venv/
```

Do not assume additional modules already exist.

Files should continue to be added only when their responsibility becomes necessary.

---

# Current Architecture

```text
src/main.py
    ↓
src/config.py
    ↓
.env
```

## `src/config.py`

Current responsibility:

* load variables from `.env`
* read `TWELVE_DATA_API_KEY`
* fail immediately when the required variable is missing
* return the API key without printing it

Current function:

```python
get_twelve_data_api_key() -> str
```

Missing configuration raises:

```text
RuntimeError:
Missing required environment variable: TWELVE_DATA_API_KEY
```

## `src/main.py`

Current responsibility:

* act as the application entry point
* validate startup configuration
* print a successful startup message

Run command:

```bash
python -m src.main
```

Current successful output:

```text
Financial Market Data Warehouse started successfully
```

The API key must never be printed or committed.

---

# Environment and Dependencies

Python version:

```text
Python 3.14.6
```

Activate environment:

```bash
source .venv/bin/activate
```

Installed dependency:

```text
python-dotenv
```

Dependencies are recorded in:

```text
requirements.txt
```

---

# Git and Secret Rules

Ignored locally:

```text
.venv/
.env
__pycache__/
*.pyc
.DS_Store
```

Committed configuration template:

```text
.env.example
```

Required current variable:

```env
TWELVE_DATA_API_KEY=your_api_key_here
```

Rules:

* `.env` remains local.
* Real API keys must never enter source code.
* Real API keys must never be pasted into documentation.
* URLs containing secrets must not be logged.
* Large raw market histories should not be committed.

---

# Confirmed Source Contract

A successful Twelve Data response currently looks conceptually like:

```text
response
├── meta
├── values
└── status
```

`meta` is a JSON object describing the asset and request.

`values` is a JSON array containing daily observations.

`status` is:

```text
ok
```

for a successful provider response.

Important source behavior:

* numeric price and volume values currently arrive as strings
* observations arrive newest-first in the responses tested
* only trading days are returned
* the pipeline must not depend blindly on source ordering
* HTTP success and provider-level success must eventually be checked separately

Numeric conversion and date conversion belong to a later transformation sprint.

---

# Initial Asset Scope

Current approved initial assets:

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

This list should eventually be configurable.

Business logic must not be hard-coded specifically for these symbols.

---

# Current Engineering Decisions

* Use Twelve Data as the initial market-data provider.
* Use daily data rather than intraday data.
* Target approximately five years of history.
* Use one controlled request per symbol.
* Respect the 8-credit-per-minute limit.
* Use environment variables for secrets.
* Fail fast when required configuration is missing.
* Keep provider-specific request logic outside `main.py`.
* Do not build the complete folder structure in advance.
* Do not introduce PostgreSQL or Docker before their planned sprints.
* Do not implement retries prematurely.
* Preserve successful raw API responses before transformation in a later sprint.
* Keep API client logic separate from storage, transformation, analytics, and database logic.

---

# Next Sprint

## Sprint 3 — API Client

Planned architecture:

```text
src/main.py
    ↓
src/api_client.py
    ↓
Twelve Data API
```

Learn before implementation:

* the `requests` library
* `requests.get()`
* query parameters using `params`
* request timeout
* HTTP response objects
* HTTP status codes
* `raise_for_status()`
* JSON decoding
* malformed JSON
* HTTP errors versus provider errors
* API client dependency boundaries
* custom exceptions

Implementation target:

Create a reusable Twelve Data client that:

* receives controlled request inputs
* loads the API key through `config.py`
* calls `/time_series`
* uses a timeout
* checks HTTP failure
* decodes JSON
* detects provider-level failure
* returns a validated raw response object

Sprint 3 deliverable:

```text
A Python function returns a validated raw Twelve Data response.
```

---

# Not Yet Implemented

Do not assume these exist:

* `src/api_client.py`
* raw JSON storage
* data transformation
* Pandas DataFrames
* data validation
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

These will be introduced gradually in their planned sprints.

---

# Learning Workflow

For every new concept:

1. Explain what it means.
2. Explain why it exists.
3. Explain where it belongs in the architecture.
4. Teach the exact syntax.
5. Show a small unrelated example.
6. Explain important mistakes.
7. Give one focused project task.
8. Let the user implement it.
9. Review only important issues.

Do not provide the complete API client before the required concepts are taught.

Default language for Project 3 sessions:

```text
Hebrew
```

Code, commands, identifiers, database names, and technical syntax remain in English.

```
```
