DAILY_REPORT.md

Date

2026-08-05

Project

Project 3 — Financial Market Data Warehouse

Completed Today

Completed:

Sprint 10 — Incremental Extraction
Sprint 11 — Incremental Upserts and Correction Handling

Sprint 10 — Incremental Extraction

Incremental Extraction Planning

Implemented a dedicated incremental-extraction planning module:

src/incremental.py

Created:

@dataclass(frozen=True)
class ExtractionPlan

The extraction plan stores:

load_type
start_date
end_date
should_extract

Implemented:

build_extraction_plan()

The function accepts:

last_successful_date
full_load_start_date
end_date
overlap_days

Implemented full-load behavior:

missing pipeline_state
→ no trusted watermark exists
→ load_type = full
→ request from configured historical start date

Implemented incremental-load behavior:

existing pipeline_state
→ use last_successful_date as the watermark
→ load_type = incremental
→ calculate the next API request range

Implemented no-overlap behavior:

overlap_days = 0
→ request starts one day after last_successful_date

Implemented overlap-window behavior:

overlap_days > 0
→ request starts before the watermark
→ recent stored dates are deliberately requested again

Example:

last_successful_date = 2026-08-04
overlap_days = 3

requested start date = 2026-08-01

The overlap window allows the pipeline to retrieve recent dates again so that provider corrections can be detected and loaded safely.

Added validation:

negative overlap_days
→ ValueError

Implemented no-work planning:

next required date > request end date
→ should_extract = False

Created:

tests/test_incremental.py

Tested:

missing state produces a full-load plan
existing state produces an incremental plan
no-overlap starts after the watermark
overlap starts before the watermark
no new date range produces should_extract = False
negative overlap is rejected

All incremental-planning tests passed.

Pipeline-State Integration

Integrated pipeline_state into main.py.

Current planning flow:

initialize PostgreSQL
→ read pipeline_state for source + symbol + interval
→ extract last_successful_date or None
→ build ExtractionPlan
→ start pipeline run using the calculated load_type

The pipeline now uses:

pipeline_state.last_successful_date

as the operational watermark for planning the next API request.

Current configured stream:

source_name = twelve_data
symbol = AAPL
interval = 1day

Current configured full-load start date:

2021-01-01

Current configured overlap:

3 calendar days

API Date-Range Support

Updated:

src/api_client.py

request_time_series() now accepts:

start_date: date
end_date: date

The dates are converted using:

start_date.isoformat()
end_date.isoformat()

and sent to Twelve Data as query parameters:

start_date=YYYY-MM-DD
end_date=YYYY-MM-DD

The API request is now controlled by the calculated ExtractionPlan.

Current extraction flow:

pipeline_state
→ watermark
→ ExtractionPlan
→ start_date and end_date
→ Twelve Data API request

No-Work and No-Data Behavior

Implemented two distinct operational cases.

No Work Required

When:

should_extract = False

the pipeline:

creates pipeline_run
→ does not call the API
→ marks the run successful
→ records zero counters
→ does not advance pipeline_state

Expected counters:

rows_extracted = 0
rows_inserted = 0
rows_updated = 0
rows_rejected = 0

Valid Range but No Provider Data

Twelve Data may return no observations for a valid range because of:

weekends
market holidays
the current trading day not being published yet

Improved HTTP error handling so provider error messages are preserved instead of showing only the HTTP status code.

Created:

class TwelveDataNoDataError(Exception)

The API client now detects the provider message:

No data is available on the specified dates.

and raises:

TwelveDataNoDataError

main.py handles this as a successful zero-row run:

TwelveDataNoDataError
→ mark pipeline_run success
→ counters remain zero
→ do not create raw files
→ do not transform or validate
→ do not advance pipeline_state

Other API and pipeline failures still follow the normal failed-run flow.

Sprint 10 Verified Behavior

Verified no-data incremental run:

ExtractionPlan:
load_type = incremental
start_date = 2026-08-05
end_date = 2026-08-05
should_extract = True

Twelve Data returned:

No data is available on the specified dates.

The pipeline completed without a traceback.

Verified PostgreSQL result:

pipeline_run:
run_id = 11
status = success
run_type = incremental
rows_extracted = 0
rows_inserted = 0
rows_rejected = 0
error_message = NULL

Verified pipeline state remained unchanged:

source_name = twelve_data
symbol = AAPL
interval = 1day
last_successful_date = 2026-08-04
last_successful_run_id = 2

This confirms that a no-data response does not incorrectly advance the watermark.

Verified overlap extraction:

watermark = 2026-08-04
overlap_days = 3
request start date = 2026-08-01
request end date = 2026-08-05

Twelve Data returned:

2 observations

Verified processing flow:

API request succeeded
→ raw response saved
→ raw replay matched original
→ 2 observations transformed
→ 0 validation issues

At that point, the staging load was deliberately skipped by the temporary initial-load guard because daily_prices already contained data. This limitation was removed in Sprint 11.

Sprint 11 — Incremental Upserts and Correction Handling

Upsert Fundamentals Learned

Covered:

why overlap creates conflicts with existing business keys
insert-only loading versus idempotent loading
operational meaning of an upsert
how PostgreSQL detects a conflict
conflict targets
DO NOTHING versus DO UPDATE
the EXCLUDED row
provider correction handling

The business key of market_data.daily_prices remains:

source_name
+ symbol
+ interval
+ price_date

The existing UNIQUE constraint is now used as the conflict target for incremental loading.

Incremental Upsert Loading

Updated:

src/database.py

Replaced insert-only behavior in:

load_market_price_records()

with PostgreSQL upsert behavior:

INSERT ...
ON CONFLICT (
    source_name,
    symbol,
    interval,
    price_date
)
DO UPDATE

The upsert updates the latest provider values for:

currency
exchange
open_price
high_price
low_price
close_price
volume
captured_at
raw_file_path

The business-key columns are not updated because they define the identity of the observation.

Removed the temporary load guard from the normal pipeline path:

market_prices_exist()

Incremental batches are now sent directly to load_market_price_records() even when the table already contains rows.

Real Correction Detection

Added a target-table alias:

INSERT INTO market_data.daily_prices AS existing

Added a WHERE condition to DO UPDATE using:

IS DISTINCT FROM

The update now runs only when at least one business value changed:

currency
exchange
open_price
high_price
low_price
close_price
volume

The following lineage fields are deliberately not part of the change-detection condition:

captured_at
raw_file_path

They naturally differ on every new extraction. Including them in the condition would incorrectly classify every overlap as a correction.

Current behavior:

new business key
→ INSERT

existing business key with changed business values
→ UPDATE

existing business key with identical business values
→ no database change

When a real correction occurs, captured_at and raw_file_path are updated so the stored row points to the raw response that supplied the latest accepted values.

Inserted and Updated Counters

Changed the return contract of:

load_market_price_records()

from:

None

to:

tuple[int, int]

The returned tuple represents:

(rows_inserted, rows_updated)

Empty input returns:

(0, 0)

Used PostgreSQL 18 RETURNING with old-row visibility:

RETURNING
    old.price_id IS NULL AS was_inserted,
    old.price_id IS NOT NULL AS was_updated;

Used Psycopg batch result handling:

cursor.executemany(
    insert_query,
    values,
    returning=True,
)

and iterated through:

cursor.results()

Result behavior:

INSERT
→ RETURNING row
→ was_inserted = True

real UPDATE
→ RETURNING row
→ was_updated = True

identical conflict skipped by the DO UPDATE WHERE condition
→ no RETURNING row
→ no counter increment

This gives the counters operational meaning:

rows_inserted
→ genuinely new business-key rows

rows_updated
→ existing rows whose business values were genuinely corrected

Pipeline-Run Schema Update

Added a new operational counter to:

market_data.pipeline_run

New column:

rows_updated INTEGER NOT NULL DEFAULT 0
    CHECK (rows_updated >= 0)

Updated create_pipeline_run_table() for fresh databases.

Added an idempotent schema migration for the existing development database:

ALTER TABLE market_data.pipeline_run
ADD COLUMN IF NOT EXISTS rows_updated
    INTEGER NOT NULL DEFAULT 0;

Verified through information_schema.columns that the column:

exists
uses integer
is not nullable
has a default of 0

Pipeline-Run Function Integration

Updated:

mark_pipeline_run_success()
mark_pipeline_run_failed()

Both functions now accept and store:

rows_updated

Updated main.py to initialize:

rows_updated = 0

The pipeline now receives both values directly from the database load:

rows_inserted, rows_updated = load_market_price_records(records)

All run-completion paths now store the new counter:

no-work success
→ rows_updated = 0

no-data success
→ rows_updated = 0

normal success
→ actual rows_updated value

failed run
→ rows_updated accumulated before the failure

Removed the unused market_prices_exist import from main.py after eliminating the temporary guard.

Manual Upsert Verification

Created a temporary manual upsert check and verified:

New Record

first load
→ (1, 0)

Identical Replay

same record loaded again
→ (0, 0)

Provider Correction

same business key
+ changed business values
→ (0, 1)

Verified in PostgreSQL:

only one row remained for the business key
corrected values replaced the previous values
raw_file_path changed to the correction source

Mixed Batch

Verified one batch containing:

one identical existing record
one corrected existing record
one new record

Expected and observed result:

(1, 1)

This confirms that Psycopg result-set iteration counts mixed batch operations correctly.

The temporary manual-check file and test_provider development records were removed after verification.

Isolated PostgreSQL Test Database

Created a dedicated PostgreSQL test database:

financial_market_test_db

The development and testing databases are now separated conceptually:

financial_market_db
→ development data

financial_market_test_db
→ integration-test data

Added:

pytest.ini

with the project root on the Python path so both of the following forms can import src correctly:

pytest
python -m pytest

Verified that tests can temporarily override:

POSTGRES_DB

using pytest monkeypatch, and PostgreSQL itself confirmed:

current_database() = financial_market_test_db

Database Integration Tests

Created:

tests/test_database_upsert.py

Added a pytest fixture that:

sets POSTGRES_DB to financial_market_test_db
→ initializes the schema and tables
→ deletes only source_name = test_provider before each test
→ runs the test
→ deletes only source_name = test_provider after each test

The fixture deliberately avoids deleting the entire table.

Implemented and passed:

Test Database Isolation

test_database_connection_uses_test_database

Proves that integration tests connect to:

financial_market_test_db

and not the development database.

New-Record Insert Test

test_load_market_price_records_inserts_new_record

Verifies:

rows_inserted = 1
rows_updated = 0
one row exists in PostgreSQL
stored business key is correct
stored close price is correct
stored volume is correct
stored raw_file_path is correct

Idempotent Replay Test

test_load_market_price_records_is_idempotent

Verifies:

first load = (1, 0)
identical second load = (0, 0)
exactly one row remains for the business key
stored values remain unchanged

Provider-Correction Test

test_load_market_price_records_updates_corrected_record

Verifies:

original load = (1, 0)
corrected load = (0, 1)
exactly one row remains for the business key
corrected close price is stored
corrected volume is stored
updated raw_file_path is stored

The correction test remains intentionally focused rather than checking every database column.

All current tests in:

tests/test_database_upsert.py

passed.

Current Successful Pipeline Flow

check PostgreSQL
→ initialize schema, tables and small compatible schema migrations
→ read pipeline_state
→ build full or incremental ExtractionPlan
→ create pipeline_run
→ skip successfully when no request is required
or
→ request the calculated API date range
→ handle valid no-data response successfully
or
→ preserve raw response
→ replay raw response
→ transform
→ validate
→ upsert records into daily_prices
→ insert genuinely new rows
→ update genuine provider corrections
→ ignore identical overlapping rows
→ count inserted and updated rows separately
→ read latest confirmed stored market date
→ save pipeline_state
→ mark pipeline_run successful with all counters

Verified Upsert Invariants

same business key can exist only once

running the same input repeatedly does not create duplicates

identical overlap does not count as an update

provider correction replaces the existing row

correction updates lineage to the latest accepted raw response

rows_inserted and rows_updated describe actual database changes

integration tests do not intentionally modify the development database

Key Lessons

A watermark controls what range should be requested; an upsert controls how returned records are safely stored.

Overlap intentionally requests business keys that may already exist.

A database conflict is detected through a primary-key or unique constraint, not by comparing all row values.

The conflict target must match the observation business key.

Insert-only loading is not sufficient for overlapping incremental pipelines.

Idempotent loading allows the same input to be processed repeatedly without changing the final database state incorrectly.

DO NOTHING prevents duplicate errors but cannot apply provider corrections.

DO UPDATE can update the existing row using values from EXCLUDED.

EXCLUDED represents the incoming row that could not be inserted normally because of a conflict.

IS DISTINCT FROM is appropriate for explicit change detection and has safe NULL semantics.

Lineage timestamps and file paths must not decide whether a business correction occurred, because they change on every extraction.

PostgreSQL RETURNING can classify inserted and updated operations.

executemany(..., returning=True) produces multiple result sets that must be iterated deliberately.

A conflict skipped by the DO UPDATE WHERE condition does not return a row.

cursor.rowcount alone cannot separate inserts from updates.

CREATE TABLE IF NOT EXISTS does not modify the structure of an already existing table.

Small schema changes require an ALTER TABLE path for existing databases.

Integration tests should use a separate database and narrowly scoped cleanup.

A pytest fixture can provide repeatable setup and cleanup around each database test.

Automated tests should verify both returned counters and the resulting PostgreSQL state.

Files Updated

src/incremental.py
tests/test_incremental.py
src/api_client.py
src/main.py
src/database.py
tests/test_database_upsert.py
pytest.ini
DAILY_REPORT.md

Database Changes

market_data.pipeline_run.rows_updated

was added as:

INTEGER NOT NULL DEFAULT 0
CHECK (rows_updated >= 0)

A separate test database was created:

financial_market_test_db

Known Limitations

Data loading, pipeline-state updates and pipeline-run completion still use separate PostgreSQL connections and transactions.

Therefore, the following are not yet atomic as one operation:

daily_prices upsert
pipeline_state update
pipeline_run completion

A process failure between these stages may leave operational history and stored data temporarily inconsistent.

The pipeline currently processes only:

AAPL

The loading flow has not yet been coordinated across multiple assets.

The current correction strategy stores only the latest accepted version in daily_prices.

It does not yet preserve a database-level history of every corrected version. Historical raw JSON files remain the audit source.

The integration tests depend on a locally available PostgreSQL test database and are not yet automatically provisioned in a disposable container.

The rows_updated schema migration is currently embedded in initialization rather than managed through a dedicated migration framework.

Warehouse modeling and analytical SQL have not started.

Next Session

Complete the Sprint 11 review and transition to the next planned phase only after updating PROJECT_STATE.md.

Recommended next topics:

review the final database upsert contract
review integration-test coverage
consider a focused mixed-batch automated integration test
decide whether Sprint 11 is fully complete
update PROJECT_STATE.md
select the next sprint from the project plan

Do not begin yet without an explicit transition:

full transaction redesign
multi-asset coordination
warehouse modeling
analytical SQL