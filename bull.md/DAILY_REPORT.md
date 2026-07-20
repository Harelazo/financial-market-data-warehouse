````markdown
# DAILY_REPORT.md

## Date

2026-07-20

## Project

Project 3 — Financial Market Data Warehouse

## Completed Today

### Sprint 4 — Raw Data Layer

Sprint 4 was completed.

Implemented and verified the complete raw-storage flow:

```text
Twelve Data API
→ validated raw dict
→ immutable raw JSON
→ metadata sidecar JSON
→ replay loading
```

## Raw Storage

Raw responses are stored under:

```text
data/raw/YYYY/MM/DD/
```

Example:

```text
AAPL_1day_20260720T155923241381Z.json
```

The filename includes:

* symbol
* interval
* UTC timestamp
* microseconds
* `Z` suffix

One `captured_at` timestamp is created per storage event and reused for:

* directory partitioning
* raw filename
* metadata

## Raw Metadata

Each raw response now receives a sidecar file:

```text
AAPL_1day_<timestamp>.json
AAPL_1day_<timestamp>.metadata.json
```

Metadata includes:

```text
source
endpoint
symbol
interval
captured_at
raw_file_path
```

The provider response remains unchanged.

Pipeline metadata is stored separately rather than being inserted into the raw response.

## Safe File Writing

Raw and metadata files are written atomically:

```text
write temporary .tmp file
→ complete JSON serialization
→ replace final path
```

If writing fails:

```text
temporary file is removed
original exception is re-raised
```

Existing final files are not silently overwritten.

## Loading Contract

`load_raw_response()` now verifies that the top-level JSON value is a dictionary.

Valid JSON with an invalid top-level type raises:

```python
ValueError(
    "raw response file must contain a JSON object"
)
```

Provider-field and financial-data validation remain outside `raw_storage.py`.

## Replay Fixture

Created:

```text
tests/fixtures/twelve_data_aapl_daily_sample.json
```

The fixture:

* contains a sanitized Twelve Data response
* includes metadata and three observations
* contains no API key or secret-bearing URL
* can be committed to Git
* can be replayed without API credits or internet access

Fixture replay was verified:

```text
Symbol: AAPL
Status: ok
Observations: 3
```

## Git Data Policy

Real generated raw files are no longer stored in Git.

Updated `.gitignore` so that:

```text
data/raw/*
```

is ignored.

Added:

```text
data/raw/.gitkeep
```

This preserves the empty raw-directory structure in Git while keeping real raw data local.

Previously tracked raw files were removed from the Git index without deleting the local copies.

Temporary files are also ignored:

```text
*.tmp
```

## Key Lessons

* Audit metadata describes the ingestion event, not the provider payload.
* A sidecar file preserves both source fidelity and operational context.
* One logical storage event should use one timestamp.
* `datetime.isoformat()` produces a JSON-safe audit timestamp.
* `Path.as_posix()` produces a portable path string.
* `Path.stem` and `Path.with_name()` help derive related file paths.
* A type hint does not validate data at runtime.
* Atomic writing reduces the risk of incomplete final files.
* Cleanup with `except Exception` and `raise` preserves the original error.
* Git should contain code, documentation and small deterministic fixtures—not growing raw datasets.
* `.gitkeep` is a conventional placeholder because Git does not track empty directories.

## Current Architecture

```text
src/main.py
    ↓
src/api_client.py
    ↓
validated raw dict
    ↓
src/raw_storage.py
    ├── safe filename validation
    ├── one UTC capture timestamp
    ├── date-partitioned raw path
    ├── atomic JSON writing
    ├── immutable raw response
    ├── metadata sidecar
    └── replay loading contract
    ↓
data/raw/YYYY/MM/DD/
```

## Next Session

Begin:

```text
Sprint 5 — Transformation and Normalization
```

First topics:

* nested API JSON
* source metadata versus observations
* normalization
* transformation contracts
* choosing typed records versus DataFrames
* numeric-string conversion
* date conversion

Do not begin PostgreSQL, incremental loading or warehouse modeling yet.

Before starting Sprint 5:

```text
update PROJECT_STATE.md
commit and push Sprint 4
```
````
