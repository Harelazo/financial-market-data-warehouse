````markdown
# DAILY_REPORT.md

## Date

2026-07-21

## Project

Project 3 — Financial Market Data Warehouse

## Completed Today

### Sprint 5 — Transformation and Normalization

Sprint 5 was completed.

Implemented:

```text
raw Twelve Data response
→ replayed Python dict
→ normalized typed market-price records
```

Created:

```text
src/transform.py
```

Added the typed record:

```python
MarketPriceRecord
```

Each normalized record now contains:

```text
source_name
symbol
interval
currency
exchange
price_date
open_price
high_price
low_price
close_price
volume
captured_at
raw_file_path
```

Conversions implemented:

```text
date string      → datetime.date
price strings    → Decimal
volume string    → int
captured_at      → timezone-aware datetime
```

The transformation combines:

```text
provider metadata
+ individual observations
+ pipeline ingestion metadata
```

The raw-file path and capture timestamp are preserved on every record for lineage and replay auditing.

The transformation was verified with:

```text
live API response: 30 records
sanitized fixture: 3 records
```

The fixture transformation works without internet access or API credits.

### Sprint 6 — Validation

Sprint 6 was completed.

Created:

```text
src/validate.py
```

Added the validation issue contract:

```python
MarketDataValidationIssue
```

Implemented record-level checks:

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

Implemented collection-level validation:

```text
duplicate symbol + price_date
```

Added validation coordinators for:

```text
one MarketPriceRecord
list[MarketPriceRecord]
```

Validation returns explicit structured issues rather than silently deleting or correcting invalid data.

Manual verification confirmed:

```text
valid live API records → 0 issues
intentionally broken record → 6 issues
intentional duplicate → duplicate_record issue
```

## Current Pipeline

```text
Twelve Data API
→ validated raw dict
→ immutable raw JSON
→ metadata sidecar
→ replay loading
→ typed transformation
→ market-data validation
```

## Key Lessons

* Transformation changes structure and data types.
* Validation decides whether transformed data is acceptable.
* Typed records provide a clear contract between pipeline stages.
* Financial prices should use `Decimal` rather than `float`.
* Shared ingestion metadata should be parsed once and reused.
* Data lineage links every normalized record back to its raw source file.
* Record-level rules and collection-level rules require separate validation functions.
* `extend()` combines issue lists without creating nested lists.
* A `set` supports efficient duplicate detection.
* Time-dependent validation is easier to test when the current date is passed explicitly.
* Validation should report source problems rather than silently modifying them.

## Files Added

```text
src/transform.py
src/validate.py
```

## Files Updated

```text
src/main.py
```

## Next Session

Before beginning the next sprint:

```text
update PROJECT_STATE.md
commit and push Sprints 5–6
```

Then begin:

```text
Sprint 7 — PostgreSQL Fundamentals and Docker Database
```

First topics:

```text
PostgreSQL versus SQLite
database server versus embedded database
client connections
Docker images and containers
ports and volumes
Docker Compose
PostgreSQL data types
```

Do not begin staging tables, initial loading, upserts, incremental extraction or warehouse modeling before the PostgreSQL and Docker fundamentals are taught.
````
