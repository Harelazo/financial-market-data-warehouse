PROJECT_STATE.md

Project Name

Financial Market Data Warehouse

Project Purpose

Build a production-style Data Engineering pipeline that retrieves real financial-market data from an external API, preserves original responses, transforms and validates observations, loads data into PostgreSQL, tracks operational execution and progress, and later builds an analytical warehouse.

The project demonstrates:

External API ingestion
→ raw-data preservation
→ replayability
→ typed transformation
→ explicit validation
→ PostgreSQL staging
→ pipeline run history
→ pipeline state tracking
→ watermark-based incremental extraction
→ overlap windows
→ incremental upserts
→ correction handling
→ idempotent execution
→ warehouse modeling
→ analytical SQL
→ automated testing
→ Docker
→ scheduling
→ professional documentation

The project focuses on transferable Data Engineering concepts rather than repeating the previous:

CSV
→ Pandas
→ SQLite
→ reports

Current Status

Completed:

Sprint 1 — Feasibility, API Fundamentals, and Project Definition
Sprint 2 — Repository Setup and Configuration
Sprint 3 — API Client
Sprint 4 — Raw Data Layer
Sprint 5 — Transformation and Normalization
Sprint 6 — Validation
Sprint 7 — PostgreSQL Fundamentals and Docker Database
Sprint 8 — Staging Schema and Initial Load
Sprint 9 — Pipeline Run History and State
Sprint 10 — Incremental Extraction
Sprint 11 — Incremental Upserts and Correction Handling

Next:

Sprint 12 — Warehouse Modeling

Implemented in Sprint 11:

PostgreSQL INSERT ... ON CONFLICT ... DO UPDATE
composite conflict target using the staging business key
EXCLUDED values for provider corrections
idempotent repeated loading
no-op handling for unchanged overlapping rows
inserted-versus-updated counters
rows_updated in pipeline_run
isolated PostgreSQL test database
integration tests for insert, idempotency and correction updates

Not started:

warehouse grain design
fact and dimension tables
surrogate keys
warehouse loading
analytical SQL
multi-asset coordination
full transaction redesign
concurrency improvements

Current High-Level Architecture

Twelve Data API
        ↓
src/api_client.py
        ↓
validated raw dictionary
        ↓
src/raw_storage.py
        ↓
immutable raw JSON + metadata sidecar
        ↓
replayable Python dictionary
        ↓
src/transform.py
        ↓
list[MarketPriceRecord]
        ↓
src/validate.py
        ↓
list[MarketDataValidationIssue]
        ↓
src/database.py
        ↓
PostgreSQL 18 through Docker Compose
        ↓
market_data.daily_prices
    → incremental upsert
    → duplicate prevention
    → correction handling
market_data.pipeline_run
    → extracted / inserted / updated / rejected counters
market_data.pipeline_state
    → confirmed watermark

Incremental extraction and loading control:

market_data.pipeline_state
        ↓
last_successful_date watermark
        ↓
src/incremental.py
        ↓
ExtractionPlan
        ↓
start_date + end_date + overlap window
        ↓
Twelve Data API request
        ↓
validated MarketPriceRecord batch
        ↓
PostgreSQL upsert
        ↓
new rows inserted
corrected rows updated
unchanged rows ignored
        ↓
latest confirmed stored date
        ↓
pipeline_state update

Next architecture phase:

PostgreSQL staging
→ warehouse dimensions and fact table
→ repeatable warehouse loading
→ analytical SQL
→ reports and portfolio outputs

Current Entry Point

Run command:

python -m src.main

Current configured stream:

source_name = twelve_data
symbol = AAPL
interval = 1day

Current historical full-load start date:

2021-01-01

Current overlap window:

3 calendar days

Current Pipeline Flow

Bootstrap Flow

define symbol and interval
→ check PostgreSQL connection
→ initialize schema and required tables

Initialization happens before start_pipeline_run().

This supports execution against a fresh PostgreSQL database where the operational tables may not exist yet.

A bootstrap failure before a run_id exists cannot be recorded in pipeline_run.

Extraction Planning Flow

read pipeline_state for source + symbol + interval
→ receive PipelineState or None
→ extract last_successful_date
→ build ExtractionPlan
→ choose full or incremental path
→ calculate requested start and end dates

Tracked Pipeline Flow

create pipeline_run with status = running
→ receive generated run_id
→ inspect ExtractionPlan

When no date range is required:

should_extract = False
→ do not call API
→ mark pipeline_run success
→ record zero counters
→ do not advance pipeline_state
→ finish

When a request range exists:

should_extract = True
→ request calculated API date range

When the provider returns no observations:

TwelveDataNoDataError
→ mark pipeline_run success
→ record zero counters
→ do not create raw files
→ do not transform or validate
→ do not advance pipeline_state

When observations are available:

request Twelve Data
→ record rows_extracted
→ save immutable raw JSON
→ save metadata sidecar
→ replay raw response
→ transform observations into typed records
→ validate records
→ record rows_rejected
→ fail if validation issues exist
→ load staging data or deliberately skip current temporary load
→ query latest stored price_date
→ save pipeline_state
→ mark pipeline_run success

Failure Flow

critical exception after run creation
→ mark same pipeline_run failed
→ preserve current counters
→ store concise error message
→ do not advance pipeline_state
→ re-raise original exception

Data Source

Provider:

Twelve Data

Endpoint:

/time_series

Current interval:

1day

Verified account limits:

8 API credits per minute
800 API credits per day

Approved initial assets:

AAPL
MSFT
NVDA
AMZN
GOOGL
META
JPM
SPY
QQQ

The pipeline currently processes only:

AAPL

Business logic should not eventually depend on one hard-coded symbol.

Configuration Contract

Twelve Data

Required environment variable:

TWELVE_DATA_API_KEY

Configuration function:

get_twelve_data_api_key() -> str

Behavior:

load local environment
→ read required API key
→ fail clearly when missing
→ never print or commit the secret

PostgreSQL

Required environment variables:

POSTGRES_HOST
POSTGRES_PORT
POSTGRES_DB
POSTGRES_USER
POSTGRES_PASSWORD

Current non-secret values:

POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=financial_market_db
POSTGRES_USER=harry

Settings contract:

@dataclass(frozen=True)
class PostgresSettings:
    host: str
    port: int
    dbname: str
    user: str
    password: str

Configuration function:

get_postgres_settings() -> PostgresSettings

Docker and PostgreSQL

Current Docker service:

service: database
image: postgres:18
container port: 5432
host port: 5432
named volume: postgres_data
health check: pg_isready

Current platform:

Apple Silicon
aarch64

Start PostgreSQL:

docker compose up -d

Open PostgreSQL:

docker compose exec database psql -U harry -d financial_market_db

Important warning:

docker compose down -v

must not be used unless intentionally deleting the local PostgreSQL data volume.

API Client Contract

File:

src/api_client.py

Main function:

request_time_series(
    symbol: str,
    interval: str,
    start_date: date,
    end_date: date,
) -> dict

The API request now receives an explicit calculated date range.

Date parameters are converted with:

start_date.isoformat()
end_date.isoformat()

Resulting format:

YYYY-MM-DD

Current query parameters include:

symbol
interval
start_date
end_date
apikey

Implemented error classes:

TwelveDataAPIError
TwelveDataConnectionError
TwelveDataHTTPError
TwelveDataNoDataError

Connection Failures

Timeout:

requests.exceptions.Timeout
→ TwelveDataConnectionError

Connection failure:

requests.exceptions.ConnectionError
→ TwelveDataConnectionError

HTTP Failures

HTTP error responses are inspected for provider JSON messages.

Instead of only reporting:

Twelve Data returned HTTP 400

the API client preserves the provider’s detailed error message when available.

No-Data Response

Provider message:

No data is available on the specified dates.
Try setting different start/end dates.

is converted into:

TwelveDataNoDataError

This separates:

valid range with no observations

from:

unexpected API or pipeline failure

Raw Data Layer

File:

src/raw_storage.py

Implemented:

save_raw_response()
validate_filename_component()
build_raw_filename()
build_raw_file_path()
store_raw_response()
load_raw_response()
build_raw_metadata()
build_raw_metadata_path()
store_raw_metadata()

Raw storage path:

data/raw/YYYY/MM/DD/

Each successful response creates:

<symbol>_<interval>_<timestamp>.json
<symbol>_<interval>_<timestamp>.metadata.json

Current filename timestamp:

timezone-aware UTC

Atomic write behavior:

create temporary .tmp file
→ complete JSON serialization
→ replace final path

Existing final files are not silently overwritten.

Metadata sidecar fields:

source
endpoint
symbol
interval
captured_at
raw_file_path

Raw storage provides:

auditability
debugging
replayability
reprocessing without another API request
protection against transformation bugs
visibility into provider schema changes

A no-data API response does not create a raw file.

Transformation Contract

File:

src/transform.py

Typed record:

@dataclass
class MarketPriceRecord:
    source_name: str
    symbol: str
    interval: str
    currency: str
    exchange: str
    price_date: date
    open_price: Decimal
    high_price: Decimal
    low_price: Decimal
    close_price: Decimal
    volume: int
    captured_at: datetime
    raw_file_path: str

Implemented:

parse_price_date()
parse_price()
parse_volume()
parse_captured_at()
transform_observation()
transform_time_series_response()

Transformation flow:

provider metadata
+ raw observation
+ ingestion metadata
→ one typed MarketPriceRecord

Conversion contract:

date string        → datetime.date
price strings      → Decimal
volume string      → int
captured_at string → timezone-aware datetime

Every transformed record preserves lineage to its raw source file.

Current limitation:

required provider fields are assumed to exist

Missing keys, malformed dates and malformed numeric values currently raise their original Python exceptions.

Validation Contract

File:

src/validate.py

Validation issue:

@dataclass
class MarketDataValidationIssue:
    symbol: str
    price_date: date
    field_name: str
    issue: str

Implemented:

check_negative_prices()
check_negative_volume()
check_ohlc_relationships()
check_future_date()
check_duplicate_records()
validate_market_price_record()
validate_market_price_records()

Record-level checks:

negative open price
negative high price
negative low price
negative close price
negative volume
high below low
high below open
high below close
low above open
low above close
future price date

Collection-level check:

duplicate symbol + price_date

Current validation duplicate key:

symbol + price_date

Current PostgreSQL business key is stronger:

source_name + symbol + interval + price_date

This difference may be reviewed later.

Current rows_rejected behavior:

counts validation issues
not unique rejected records

One record may produce multiple issues.

PostgreSQL Connection Contract

File:

src/database.py

Implemented:

create_connection() -> psycopg.Connection
check_database_connection() -> bool

Health-check flow:

open connection
→ execute SELECT 1
→ fetch one row
→ verify value equals 1
→ close cursor and connection

The health check proves PostgreSQL can execute and return SQL.

Database Initialization

Function:

initialize_database() -> None

Current initialization order:

CREATE SCHEMA IF NOT EXISTS market_data
→ create_market_prices_table()
→ create_pipeline_run_table()
→ create_pipeline_state_table()

Creation order matters because:

pipeline_state.last_successful_run_id
→ references pipeline_run.run_id

Initialization statements execute inside one PostgreSQL transaction.

Staging Table

Table:

market_data.daily_prices

Table grain:

one market-price observation
per source_name
per symbol
per interval
per price_date

Columns:

price_id      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY
source_name   TEXT NOT NULL
symbol        TEXT NOT NULL
interval      TEXT NOT NULL
currency      TEXT NOT NULL
exchange      TEXT NOT NULL
price_date    DATE NOT NULL
open_price    NUMERIC NOT NULL
high_price    NUMERIC NOT NULL
low_price     NUMERIC NOT NULL
close_price   NUMERIC NOT NULL
volume        BIGINT NOT NULL
captured_at   TIMESTAMPTZ NOT NULL
raw_file_path TEXT NOT NULL

Business key:

source_name
+ symbol
+ interval
+ price_date

Constraint:

CONSTRAINT uq_daily_prices_business_key UNIQUE (
    source_name,
    symbol,
    interval,
    price_date
)

The unique constraint is both:

a database integrity rule
and
the conflict target for incremental upserts

Incremental Upsert Loading

Function:

load_market_price_records(
    records: list[MarketPriceRecord],
) -> tuple[int, int]

Return contract:

(rows_inserted, rows_updated)

Empty input:

[]
→ (0, 0)
→ no database connection is opened

Current SQL strategy:

INSERT INTO market_data.daily_prices AS existing (...)
VALUES (...)
ON CONFLICT (
    source_name,
    symbol,
    interval,
    price_date
)
DO UPDATE
SET
    currency = EXCLUDED.currency,
    exchange = EXCLUDED.exchange,
    open_price = EXCLUDED.open_price,
    high_price = EXCLUDED.high_price,
    low_price = EXCLUDED.low_price,
    close_price = EXCLUDED.close_price,
    volume = EXCLUDED.volume,
    captured_at = EXCLUDED.captured_at,
    raw_file_path = EXCLUDED.raw_file_path
WHERE
    existing.currency IS DISTINCT FROM EXCLUDED.currency
    OR existing.exchange IS DISTINCT FROM EXCLUDED.exchange
    OR existing.open_price IS DISTINCT FROM EXCLUDED.open_price
    OR existing.high_price IS DISTINCT FROM EXCLUDED.high_price
    OR existing.low_price IS DISTINCT FROM EXCLUDED.low_price
    OR existing.close_price IS DISTINCT FROM EXCLUDED.close_price
    OR existing.volume IS DISTINCT FROM EXCLUDED.volume
RETURNING
    old.price_id IS NULL AS was_inserted,
    old.price_id IS NOT NULL AS was_updated;

Operational behavior:

new business key
→ INSERT
→ rows_inserted += 1

existing business key with changed business values
→ UPDATE
→ rows_updated += 1
→ captured_at and raw_file_path move to the correcting raw source

existing business key with identical business values
→ no INSERT
→ no UPDATE
→ no RETURNING row
→ counters remain unchanged

The WHERE ... IS DISTINCT FROM condition prevents every overlap conflict from being counted as a provider correction.

Lineage fields do not determine whether a correction occurred:

captured_at
raw_file_path

They naturally change on every extraction, so including them in the difference condition would turn every repeated overlap row into an update.

Loading uses:

cursor.executemany(
    insert_query,
    values,
    returning=True,
)

The function iterates through:

cursor.results()

because each executemany() execution has its own result set.

The previous global guard:

market_prices_exist()

is no longer used by main.py to skip loading. Incremental batches are now always passed to the idempotent upsert loader after successful validation.

Pipeline Run History

Table:

market_data.pipeline_run

Grain:

one row per top-level pipeline invocation

One execution of:

python -m src.main

creates one run row.

Columns:

run_id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY
started_at        TIMESTAMPTZ NOT NULL
finished_at       TIMESTAMPTZ
status            TEXT NOT NULL
run_type          TEXT NOT NULL
requested_assets  TEXT[] NOT NULL
rows_extracted    INTEGER NOT NULL DEFAULT 0
rows_inserted     INTEGER NOT NULL DEFAULT 0
rows_updated      INTEGER NOT NULL DEFAULT 0
rows_rejected     INTEGER NOT NULL DEFAULT 0
error_message     TEXT

Allowed statuses:

running
success
failed

Implemented:

create_pipeline_run_table()
start_pipeline_run()
mark_pipeline_run_success()
mark_pipeline_run_failed()

Lifecycle:

pipeline starts
→ insert status = running
→ PostgreSQL generates run_id
→ return run_id
→ execute pipeline
→ update same row to success or failed

Schema Evolution for rows_updated

Fresh databases create pipeline_run with rows_updated directly.

Existing databases are upgraded during initialization using:

ALTER TABLE market_data.pipeline_run
ADD COLUMN IF NOT EXISTS rows_updated
    INTEGER NOT NULL DEFAULT 0;

This keeps initialization repeatable for both new and existing local databases.

Counter Semantics

rows_extracted
→ observations received from Twelve Data

rows_inserted
→ new business keys inserted into daily_prices

rows_updated
→ existing business keys whose business values actually changed

rows_rejected
→ validation issues found

Unchanged overlapping records are intentionally counted as neither inserted nor updated.

Successful No-Work Run

status = success
run_type = incremental
rows_extracted = 0
rows_inserted = 0
rows_updated = 0
rows_rejected = 0

Successful No-Data Run

request range exists
→ provider returns no observations
→ status = success
→ all counters remain 0

Successful Data-Bearing Run

Example mixed batch:

one new observation
one corrected observation
one unchanged overlap observation

Expected counters:

rows_extracted = 3
rows_inserted = 1
rows_updated = 1
rows_rejected = 0

Known limitation:

unexpected process termination after run creation
may leave status = running and finished_at = NULL

No heartbeat or stale-run recovery exists yet.

Pipeline State

Table:

market_data.pipeline_state

Purpose:

store the current confirmed processing checkpoint
for each independent data stream

Grain:

one row per source_name + symbol + interval

Examples:

twelve_data + AAPL + 1day
twelve_data + AAPL + 1h
twelve_data + MSFT + 1day
another_provider + AAPL + 1day

Columns:

source_name
symbol
interval
last_successful_date
last_successful_run_id
updated_at

Primary key:

source_name
+ symbol
+ interval

Foreign key:

last_successful_run_id
→ market_data.pipeline_run(run_id)

Typed snapshot:

@dataclass(frozen=True)
class PipelineState:
    last_successful_date: date
    last_successful_run_id: int
    updated_at: datetime

Implemented:

create_pipeline_state_table()
get_pipeline_state()
insert_pipeline_state()
update_pipeline_state()
save_pipeline_state()
get_latest_market_price_date()

Read behavior:

matching state exists
→ return PipelineState

matching state missing
→ return None

A missing state row means:

no successful checkpoint currently exists
for that source + symbol + interval

It is not automatically an error.

Save behavior:

state missing
→ insert first checkpoint

state exists
→ update current checkpoint

Backward protection:

existing checkpoint <= proposed checkpoint
→ update allowed

existing checkpoint > proposed checkpoint
→ update rejected

Pipeline state uses:

SELECT MAX(price_date)
FROM market_data.daily_prices
WHERE source_name = %s
  AND symbol = %s
  AND interval = %s;

The checkpoint is not based only on the newest date returned by the API.

It is based on the latest matching date confirmed in PostgreSQL.

Core invariant:

pipeline_state must never claim progress
that PostgreSQL has not successfully stored

A no-work or no-data run does not advance pipeline state.

Pipeline Run vs Pipeline State

pipeline_run
→ execution history

pipeline_state
→ current confirmed progress

pipeline_run grain:

one row per top-level execution

pipeline_state grain:

one row per source + symbol + interval

pipeline_run is historical and append-oriented.

pipeline_state is current and update-oriented.

A failed run:

is recorded in pipeline_run
does not advance pipeline_state

A successful no-data run:

is recorded in pipeline_run
does not advance pipeline_state

Incremental Extraction Module

File:

src/incremental.py

Implemented typed plan:

@dataclass(frozen=True)
class ExtractionPlan:
    load_type: str
    start_date: date
    end_date: date
    should_extract: bool

Implemented:

build_extraction_plan(
    last_successful_date: date | None,
    full_load_start_date: date,
    end_date: date,
    overlap_days: int,
) -> ExtractionPlan

Full-Load Path

last_successful_date is None
→ load_type = full
→ start_date = full_load_start_date

Missing state means no trusted watermark exists.

Incremental Path Without Overlap

state exists
overlap_days = 0
→ start_date = last_successful_date + 1 day

This requests only dates after the confirmed watermark.

Incremental Path With Overlap

state exists
overlap_days > 0
→ start_date = last_successful_date - overlap_days

This deliberately re-requests recent stored dates.

Example:

last_successful_date = 2026-08-04
overlap_days = 3
→ start_date = 2026-08-01

No-Work Planning

When:

next required date > end_date

the plan returns:

should_extract = False

This means there is no valid new date range to request.

Input Validation

overlap_days < 0
→ ValueError

Incremental Extraction Tests

File:

tests/test_incremental.py

Tested scenarios:

missing state creates full-load plan
existing state creates incremental plan
no-overlap starts after watermark
overlap starts before watermark
no new dates creates should_extract = False
negative overlap raises ValueError

All tests passed.

Sprint 10 Verification

Watermark Planning

Verified state:

last_successful_date = 2026-08-04

With:

overlap_days = 3

the generated plan was:

load_type = incremental
start_date = 2026-08-01
end_date = 2026-08-05
should_extract = True

Incremental API Request

Twelve Data returned:

2 observations

Verified:

API request succeeded
raw response saved
raw replay matched original
2 records transformed
0 validation issues

No-Data Run

Verified plan:

load_type = incremental
start_date = 2026-08-05
end_date = 2026-08-05
should_extract = True

Provider response:

No data is available on the specified dates.

Verified run:

run_id = 11
status = success
run_type = incremental
rows_extracted = 0
rows_inserted = 0
rows_rejected = 0
error_message = NULL

Verified state remained:

source_name = twelve_data
symbol = AAPL
interval = 1day
last_successful_date = 2026-08-04
last_successful_run_id = 2

This proves that no-data runs do not incorrectly advance the watermark.

Sprint 11 — Incremental Upserts and Correction Handling

Concepts Learned

why overlap creates conflicts with existing business keys
insert-only loading versus idempotent loading
operational meaning of an upsert
PostgreSQL conflict detection
composite conflict targets
DO NOTHING versus DO UPDATE
EXCLUDED as the attempted incoming row
provider correction handling
no-op conflicts for unchanged data
inserted-versus-updated counters

Upsert Invariants

same business key + same business values
→ final database state is unchanged

same business key + corrected business values
→ existing row is replaced with the corrected values

new business key
→ new row is inserted

repeated loading
→ no duplicate business rows

Verified Manual Scenarios

new record
→ (1, 0)

same record loaded again
→ (0, 0)

corrected record with same business key
→ (0, 1)

mixed batch: unchanged + corrected + new
→ (1, 1)

The mixed-batch verification confirmed that executemany(..., returning=True) and cursor.results() aggregate operation counters correctly across several records.

PostgreSQL Integration Test Environment

Dedicated test database:

financial_market_test_db

Development database remains:

financial_market_db

pytest uses monkeypatch.setenv() to temporarily set:

POSTGRES_DB=financial_market_test_db

A safety test asks PostgreSQL directly:

SELECT current_database();

and verifies that integration tests are not connected to the development database.

Test fixture behavior:

select test database
→ initialize schema and tables
→ delete only source_name = test_provider
→ run test
→ delete only source_name = test_provider again

Cleanup is deliberately scoped and does not truncate the whole table.

Pytest import configuration:

pytest.ini
→ pythonpath = .

This allows both:

pytest
python -m pytest

to import the src package from the repository root.

Incremental Upsert Integration Tests

File:

tests/test_database_upsert.py

Implemented and verified:

test database connection uses financial_market_test_db
new MarketPriceRecord is inserted and stored correctly
same record loaded twice is idempotent
corrected record updates the existing business row

The tests verify both:

returned operation counters
and
actual PostgreSQL table state

Insert test:

new record
→ rows_inserted = 1
→ rows_updated = 0
→ one matching database row

Idempotency test:

first load
→ (1, 0)

second identical load
→ (0, 0)

final database state
→ exactly one matching row

Correction test:

original record
→ inserted

corrected record with same business key
→ updated

final database state
→ one row
→ corrected close_price and volume
→ corrected raw_file_path

These are PostgreSQL integration tests rather than mocked unit tests because the behavior depends on real database features:

UNIQUE constraint
ON CONFLICT
EXCLUDED
IS DISTINCT FROM
RETURNING old/new
executemany result sets

Current Success Semantics

A normal data-bearing run is successful when:

API request succeeds
raw response is saved
metadata sidecar is saved
raw replay succeeds
transformation succeeds
validation returns no issues
incremental upsert succeeds
inserted and updated counters are collected
latest stored database date is found
pipeline state is saved
pipeline run is marked success

Upsert success may contain any valid combination:

new rows inserted
corrected rows updated
unchanged overlapping rows ignored

A data-bearing run can legitimately complete with:

rows_extracted > 0
rows_inserted = 0
rows_updated = 0

when every returned overlap row is already stored with identical business values.

A no-work run is successful when:

ExtractionPlan.should_extract = False
→ no API call is made
→ pipeline_run is marked success with zero counters

A no-data run is successful when:

request range is valid
→ provider has no observations
→ TwelveDataNoDataError is handled
→ pipeline_run is marked success with zero counters

Pipeline state advances only from the latest date confirmed in PostgreSQL after successful database processing.

Current Failure Semantics

Critical failures include:

API connection failure
unexpected HTTP failure
provider error other than no-data
raw-storage failure
raw-replay failure
transformation failure
validation issues
staging load failure
latest stored date missing
pipeline-state save failure
run completion failure

Critical failure behavior:

mark current pipeline_run failed
→ preserve counters
→ store error message
→ do not advance pipeline_state
→ re-raise exception

Current Transaction Model

Each database function currently owns its own connection and transaction.

Separate transactions may be used for:

staging load
state read
state insert or update
run success update
run failure update

Possible inconsistency:

data load commits
→ state update fails

Result:

data may be ahead of state

This is inconvenient but safer than:

state ahead of data

A stale checkpoint may cause reprocessing.

An advanced checkpoint with missing data may cause silent skipping.

The architecture intentionally prefers:

state never ahead of confirmed stored data

Future transaction design should likely group:

staging upsert
→ warehouse updates
→ pipeline_state update

inside one logical transaction per asset or batch.

Raw-file writing remains outside PostgreSQL.

Current Concurrency Limitation

Current state coordinator:

save_pipeline_state()

performs:

SELECT current state
→ INSERT or UPDATE

These operations are not fully concurrency-safe.

Another process could modify state between the read and write.

This remains acceptable for the current single-process development stage.

Concurrency-safe conflict handling belongs to later PostgreSQL work.

Current Known Limitations

1. Single Asset

The pipeline currently processes only:

AAPL

Multi-asset coordination and partial-failure policy are not implemented.

2. Separate Transactions

Data upsert, state updates and run completion do not commit atomically.

A successful data commit followed by a state-update failure may leave data ahead of the watermark and cause safe reprocessing later.

3. State Read-Then-Write Race

save_pipeline_state() is not concurrency-safe.

It currently performs:

SELECT current state
→ INSERT or UPDATE

without protecting the full read-modify-write sequence from another concurrent process.

4. Stale Running Runs

Unexpected process termination can leave:

status = running
finished_at = NULL

5. Validation Issue Count

rows_rejected counts validation issues, not unique rejected records.

One invalid observation may produce several issues.

6. Limited Coordinator Coverage

Incremental planning and staging upserts now have automated tests.

The full main.py coordinator paths are still verified mainly through manual pipeline runs.

7. Test Database Is Manually Provisioned

The PostgreSQL integration tests require the dedicated database:

financial_market_test_db

to exist before tests run.

Automated container provisioning for isolated tests has not been implemented.

8. No Warehouse Model Yet

No analytical star schema, dimensions, fact table or warehouse loader exists yet.

9. No Multi-Row Same-Key Batch Policy

The validation layer checks duplicate observations inside one transformed batch, reducing the chance that one upsert call contains the same business key more than once.

There is no separate loading-layer policy for multiple conflicting versions of the same business key inside one batch.

Current Files and Responsibilities

src/main.py
→ top-level pipeline coordination
→ incremental plan execution
→ upsert counter integration

src/config.py
→ API and PostgreSQL configuration

src/api_client.py
→ Twelve Data request, date-range parameters and provider errors

src/raw_storage.py
→ immutable raw JSON and metadata storage

src/transform.py
→ typed normalization

src/validate.py
→ structured market-data validation
→ duplicate detection within one transformed batch

src/database.py
→ PostgreSQL connections and initialization
→ idempotent daily-price upserts
→ provider correction updates
→ inserted / updated operation counters
→ pipeline run history and state

src/incremental.py
→ full/incremental request planning and overlap-window logic

tests/test_incremental.py
→ incremental extraction planning unit tests

tests/test_database_upsert.py
→ isolated PostgreSQL integration tests
→ insert behavior
→ repeated-run idempotency
→ correction handling

pytest.ini
→ repository-root import path for pytest

No warehouse module exists yet.

Key Lessons So Far

Raw source responses should be preserved before transformation.

Transformation should produce explicit typed records.

Validation should report structured issues rather than silently modify data.

Database business keys must represent the true observation grain.

A UNIQUE constraint protects integrity and provides an upsert conflict target.

pipeline_run stores execution history.

pipeline_state stores current confirmed progress.

A watermark is the latest trusted processing checkpoint.

The database should be the main source of operational state.

Missing state selects the full-load path.

Existing state selects the incremental-load path.

Request planning should be separate from API and database access.

Inclusive and overlapping ranges can intentionally repeat existing dates.

Starting strictly after the watermark avoids conflicts but may miss corrections.

An overlap window makes recent provider corrections visible.

Incremental extraction and incremental loading are separate concerns.

Insert-only loading is not suitable for repeated overlapping batches.

Idempotency means repeated identical input leaves the same correct final state.

ON CONFLICT uses a real unique rule; it does not infer business similarity.

EXCLUDED represents the incoming row that could not be inserted normally.

DO NOTHING prevents duplicate errors but cannot apply provider corrections.

DO UPDATE can replace an existing observation with corrected source values.

IS DISTINCT FROM safely expresses whether stored and incoming values differ.

Lineage timestamps and file paths must not determine whether a business correction occurred.

An unchanged conflict can legitimately produce no RETURNING row.

cursor.rowcount cannot distinguish inserts from updates in an upsert batch.

executemany(..., returning=True) requires iteration over cursor.results().

Operation counters should report actual inserts and actual business-value updates.

Integration tests are necessary when correctness depends on PostgreSQL semantics.

Test cleanup should be narrowly scoped and must not endanger development data.

No-data and no-work runs should not advance the watermark.

State must never move ahead of successfully stored database data.

Daily market data is based on trading days, not all calendar days.

Next Sprint

Begin:

Sprint 12 — Warehouse Modeling

Learning topics:

OLTP versus OLAP
staging versus warehouse responsibilities
fact tables
dimension tables
grain
natural keys
surrogate keys
star schema
date dimension

Planned implementation direction:

review the analytical requirements
→ define the grain of each warehouse table
→ finalize dimension boundaries
→ define surrogate and natural keys
→ design the daily market-price fact table
→ document relationships
→ create the warehouse schema and tables only after the model is understood

Planned provisional model:

dim_asset
dim_exchange
dim_date
fact_daily_market_price

Do not begin yet:

warehouse loading logic
analytical SQL
multi-asset coordination
concurrency improvements
full transaction redesign

The next session should begin with explanations and small unrelated modeling examples before project implementation.

Useful Run Commands

Activate environment:

source .venv/bin/activate

Start PostgreSQL:

docker compose up -d

Check Docker:

docker compose ps

Run pipeline:

python -m src.main

Run all tests:

pytest

Alternative test command:

python -m pytest

Run upsert integration tests only:

pytest tests/test_database_upsert.py -v

Open development PostgreSQL:

docker compose exec database psql -U harry -d financial_market_db

Open test PostgreSQL:

docker compose exec database psql -U harry -d financial_market_test_db

Latest runs:

SELECT
    run_id,
    started_at,
    finished_at,
    status,
    run_type,
    requested_assets,
    rows_extracted,
    rows_inserted,
    rows_updated,
    rows_rejected,
    error_message
FROM market_data.pipeline_run
ORDER BY run_id DESC;

Current state:

SELECT
    source_name,
    symbol,
    interval,
    last_successful_date,
    last_successful_run_id,
    updated_at
FROM market_data.pipeline_state;

Latest stored market date:

SELECT MAX(price_date)
FROM market_data.daily_prices
WHERE source_name = 'twelve_data'
  AND symbol = 'AAPL'
  AND interval = '1day';

Verify one business key has one row:

SELECT COUNT(*)
FROM market_data.daily_prices
WHERE source_name = 'twelve_data'
  AND symbol = 'AAPL'
  AND interval = '1day'
  AND price_date = DATE '2026-08-04';