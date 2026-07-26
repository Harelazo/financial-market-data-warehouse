
# DAILY_REPORT.md

## Date

2026-07-26

## Project

Project 3 — Financial Market Data Warehouse

## Completed Today

Completed:

```text
Sprint 9 — Pipeline Run History and State
```

Finished the second half of the sprint:

```text
Pipeline State
```

Created:

```text
market_data.pipeline_state
```

The table grain is:

```text
one row per source_name + symbol + interval
```

Implemented:

```python
@dataclass(frozen=True)
class PipelineState

create_pipeline_state_table()
get_pipeline_state()
insert_pipeline_state()
update_pipeline_state()
save_pipeline_state()
get_latest_market_price_date()
```

The state table stores:

```text
source_name
symbol
interval
last_successful_date
last_successful_run_id
updated_at
```

Database constraints:

```text
composite primary key:
source_name + symbol + interval

foreign key:
last_successful_run_id
→ pipeline_run.run_id
```

Implemented state behavior:

```text
missing state
→ insert first checkpoint

existing state
→ update current checkpoint

older proposed checkpoint
→ reject backward movement

failed pipeline run
→ do not advance state
```

Pipeline state now uses:

```sql
MAX(price_date)
```

from `market_data.daily_prices`.

This ensures the checkpoint represents data actually stored in PostgreSQL rather than only data returned by the API.

Integrated state tracking into `main.py`.

Current successful flow:

```text
check PostgreSQL
→ initialize schema and tables
→ create pipeline run
→ request API data
→ preserve raw response
→ transform
→ validate
→ load or deliberately skip staging
→ read latest stored market date
→ save pipeline state
→ mark pipeline run successful
```

Failure flow:

```text
critical failure after run creation
→ mark pipeline run failed
→ do not advance pipeline state
→ re-raise original exception
```

Improved bootstrap behavior:

```text
database health check and table initialization
happen before start_pipeline_run()
```

This allows the pipeline to work on a fresh database where the operational tables do not exist yet.

## Verified Behavior

Verified manually in PostgreSQL:

```text
missing state creates a new row
newer checkpoint updates the existing row
older checkpoint is rejected
repeated initial-load run remains successful
skipped staging load records rows_inserted = 0
state date remains equal to the latest stored database date
last_successful_run_id updates to the latest successful run
failed run does not advance pipeline state
```

Final verified result:

```text
pipeline_run:
run_id = 25
status = success
rows_extracted = 30
rows_inserted = 0
rows_rejected = 0
```

```text
pipeline_state:
source_name = twelve_data
symbol = AAPL
interval = 1day
last_successful_date = 2026-07-22
last_successful_run_id = 25
```

## Key Lessons

* `pipeline_run` stores execution history.
* `pipeline_state` stores the current confirmed processing checkpoint.
* Pipeline-state grain must match the independent processing stream.
* A missing state row means no successful checkpoint exists yet.
* State must never move ahead of successfully stored database data.
* State should not move backwards.
* `MAX(price_date)` returns the latest confirmed stored observation date.
* An aggregate query with no matching rows returns `(None,)`.
* A stale checkpoint is safer than an advanced checkpoint with missing data.
* Foreign keys prove that a referenced run exists, but not that its status is successful.
* Bootstrap work may need to happen before tracked pipeline execution begins.

## Files Updated

```text
src/database.py
src/main.py
```

## Known Limitation

Current state coordination uses separate database connections:

```text
SELECT current state
→ INSERT or UPDATE state
```

The data load, state update and run-success update are also separate PostgreSQL transactions.

This is acceptable for the current stage.

Transaction-boundary improvements and concurrency-safe conflict handling will be addressed later.

## Next Session

Begin:

```text
Sprint 10 — Incremental Extraction
```

Next topics:

```text
full load versus incremental load
watermarks
using pipeline_state as the checkpoint source
inclusive and exclusive date boundaries
calculating the next required date
assets with no existing state
overlap windows
late or corrected provider data
```

Do not begin yet:

```text
PostgreSQL ON CONFLICT upserts
warehouse modeling
analytical SQL
```
