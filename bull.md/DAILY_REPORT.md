````markdown
# DAILY_REPORT.md

## Date

2026-07-19

## Project

Project 3 — Financial Market Data Warehouse

## Completed Today

### Sprint 3 — API Client

Created:

```text
src/api_client.py
````

Implemented:

* `request_time_series(symbol, interval)`
* API key loading through `src/config.py`
* Twelve Data `/time_series` request
* query parameters with `params`
* request timeout
* HTTP status validation with `raise_for_status()`
* JSON decoding
* provider-level error detection
* basic successful-response structure validation
* input validation for `symbol` and `interval`

Created custom exceptions:

```text
TwelveDataAPIError
TwelveDataConnectionError
TwelveDataHTTPError
```

Handled:

* request timeout
* connection failure
* HTTP errors
* invalid JSON
* provider error payloads
* unexpected JSON structure
* missing or invalid `meta` and `values`
* unexpected provider status

`TwelveDataHTTPError` preserves the HTTP status code as structured data:

```python
error.status_code
```

HTTP exception chaining is suppressed with `from None` because Requests may include the full request URL, including the API key, in the original traceback.

A real invalid-symbol request confirmed:

```text
HTTP 404
→ TwelveDataHTTPError
```

The exposed API key was revoked and replaced.

## Verified End-to-End

Current flow:

```text
src/main.py
    ↓
src/api_client.py
    ↓
Twelve Data API
    ↓
validated raw Python dict
```

Successful smoke test:

```text
Symbol: AAPL
Status: ok
Observations: 30
```

The API client now returns the original successful provider data without transforming prices, dates, ordering, or observations.

## Key Lessons

* `requests.get()` returns a `Response`, not decoded data.
* `params` safely constructs query parameters.
* `timeout` prevents indefinite waiting.
* HTTP success and provider success are separate checks.
* Valid JSON does not guarantee the expected response structure.
* Specific exceptions should be caught before broader ones.
* Custom exceptions hide library-specific details from the rest of the project.
* Exceptions can store structured information in addition to a readable message.
* `raise ... from error` preserves the original cause.
* `raise ... from None` is appropriate when the original exception may expose secrets.
* Validation order matters because `raise` stops execution immediately.
* Local input should be validated before configuration loading or network work.

## Current Architecture

```text
src/main.py
    ↓
src/api_client.py
    ├── src/config.py
    └── Twelve Data API
```

`api_client.py` currently owns:

* provider URL
* API parameters
* API-key retrieval
* timeout
* network error translation
* HTTP error translation
* JSON decoding
* provider error detection
* basic response-level validation

It does not yet own:

* raw file storage
* transformation
* numeric conversion
* date conversion
* Pandas
* database loading
* retries
* logging
* automated tests

## Next Session

Start Sprint 4 — Raw Data Layer.

Learn before implementation:

* why raw source responses are preserved
* immutable raw data
* JSON serialization
* `json.dump()` and `json.load()`
* `pathlib.Path`
* directory creation
* file naming and run metadata
* replayability
* secret-safe raw storage

First target:

Create one focused function in:

```text
src/raw_storage.py
```

that saves one successful raw Twelve Data response as a JSON file.

Do not implement transformation, PostgreSQL, incremental loading, or the complete raw-storage architecture yet.

```
```
