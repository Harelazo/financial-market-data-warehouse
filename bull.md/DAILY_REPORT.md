
# DAILY_REPORT.md

## Date

2026-07-23

## Project

Project 3 — Financial Market Data Warehouse

## Completed Today

### Sprint 7 — PostgreSQL Fundamentals and Docker Database

Sprint 7 was completed.

Improved the database health check so it now executes a real SQL query:

```sql
SELECT 1
```

Learned and used:

```text
cursor
execute()
fetchone()
connection context manager
cursor context manager
```

Implemented a repeatable database initialization flow.

Created the PostgreSQL schema:

```text
market_data
```

using:

```sql
CREATE SCHEMA IF NOT EXISTS
```

Verified manually through `psql` that the schema exists.

---

### Sprint 8 — Staging Schema and Initial Load

Sprint 8 was completed.

Created:

```text
market_data.daily_prices
```

The table includes:

```text
generated BIGINT primary key
TEXT source and asset metadata
DATE price date
NUMERIC OHLC prices
BIGINT volume
TIMESTAMPTZ capture time
raw-file lineage
```

Added database-level business uniqueness over:

```text
source_name
symbol
interval
price_date
```

Implemented the schema and table initialization inside one PostgreSQL transaction.

Implemented batch loading with:

```python
cursor.executemany()
```

The loader:

```text
receives validated MarketPriceRecord objects
builds parameter tuples
opens one connection
uses one cursor
inserts the complete batch
commits once
```

Verified the initial load:

```text
30 normalized AAPL records
→ 30 PostgreSQL staging rows
```

Verified PostgreSQL type adaptation by reading a stored row back into Python.

Confirmed mappings include:

```text
DATE        → date
NUMERIC     → Decimal
BIGINT      → int
TIMESTAMPTZ → timezone-aware datetime
```

Deliberately ran the same load again.

PostgreSQL raised:

```text
psycopg.errors.UniqueViolation
```

The table remained at 30 rows, proving:

```text
unique constraint works
transaction rollback works
partial batches are not committed
```

Implemented:

```python
market_prices_exist() -> bool
```

The pipeline now uses an initial-load guard:

```text
empty staging table
→ load historical records

staging table already contains data
→ skip initial load
```

Repeated pipeline runs no longer crash or insert duplicate rows.

## Current Database Flow

```text
validated MarketPriceRecord objects
→ initialize PostgreSQL schema and table
→ check whether staging already contains data
→ batch insert with executemany()
→ market_data.daily_prices
```

## Key Lessons

* A successful connection is weaker than successfully executing and fetching a SQL query.
* Cursors execute SQL and retrieve query results.
* Related DDL operations should share one transaction.
* PostgreSQL schemas organize database objects into namespaces.
* `IF NOT EXISTS` makes initialization safely repeatable.
* A surrogate primary key and a business-key unique constraint serve different purposes.
* `captured_at` is ingestion metadata and should not define market-observation uniqueness.
* Parameterized SQL keeps values separate from SQL structure.
* `executemany()` loads multiple parameter tuples through one cursor.
* One transaction prevents partially committed batches.
* Python duplicate validation and PostgreSQL uniqueness protect different boundaries.
* `SELECT EXISTS` is appropriate when only a yes/no answer is required.
* The current initial-load guard is not yet incremental loading or an upsert.

## Files Updated

```text
src/database.py
src/main.py
```

## Current Verified Behavior

```text
PostgreSQL container healthy
→ SQL health query succeeds
→ market_data schema initialized
→ daily_prices staging table initialized
→ 30 records loaded
→ values read back correctly
→ duplicate batch rejected
→ failed batch rolled back
→ repeated pipeline run skips initial load
```

## Next Session

Begin:

```text
Sprint 9 — Pipeline Run History and State
```

Next topics:

```text
pipeline runs
run IDs
control tables
pipeline status
watermarks
last successful date
state updates
success and failure semantics
```

Do not begin yet:

```text
incremental API extraction
overlap windows
ON CONFLICT upserts
warehouse dimensions
fact tables
analytical SQL
```

Those belong to later sprints.
