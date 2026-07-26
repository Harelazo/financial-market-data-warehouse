PROJECT_STATE.md

Project Name

Financial Market Data Warehouse

Project Purpose

Build a production-style Data Engineering pipeline that retrieves real financial-market data from an external API, preserves the original responses, transforms and validates them, loads them into PostgreSQL, tracks operational progress, and later builds an analytical warehouse.

The project should demonstrate:

External API ingestion
→ Raw data preservation
→ Replayability
→ Typed transformation
→ Explicit validation
→ PostgreSQL staging
→ Pipeline run history
→ Pipeline state tracking
→ Incremental extraction
→ Upserts and deduplication
→ Idempotent execution
→ Warehouse modeling
→ Analytical SQL
→ Automated testing
→ Docker
→ Scheduling
→ Professional documentation

The project should teach transferable Data Engineering concepts rather than repeat the Project 2 pattern of:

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

Current:

Sprint 10 — Incremental Extraction

Not started:

watermark-based API date planning
incremental request ranges
overlap windows
multi-asset incremental coordination
PostgreSQL ON CONFLICT upserts
correction handling
warehouse modeling
analytical SQL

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
market_data.pipeline_run
market_data.pipeline_state

Future architecture:

PostgreSQL staging
→ incremental upsert logic
→ warehouse dimensions and fact table
→ analytical SQL
→ reports and portfolio outputs

Current Verified Pipeline Flow

Bootstrap flow:

define symbol and interval
→ check PostgreSQL connection
→ initialize schema and required tables

Tracked pipeline flow:

create pipeline_run row with status = running
→ receive generated run_id
→ request market data from Twelve Data
→ record rows_extracted
→ save immutable raw JSON
→ save metadata sidecar
→ replay saved raw response
→ transform observations into typed records
→ validate records
→ record rows_rejected
→ fail if validation issues exist
→ load staging data or deliberately skip initial load
→ query latest stored price_date from PostgreSQL
→ insert or update pipeline_state
→ mark pipeline_run success

Failure flow:

critical exception after run creation
→ mark same pipeline_run failed
→ preserve current counters
→ store concise error message
→ do not advance pipeline_state
→ re-raise original exception

Current Entry Point

Run command:

python -m src.main

Current configured values:

symbol = AAPL
interval = 1day

Current main.py responsibilities:

define request scope
perform database bootstrap
start pipeline run
coordinate API request
coordinate raw storage
coordinate replay
coordinate transformation
coordinate validation
coordinate initial-load logic
coordinate state update
record final run status

Current bootstrap design:

check_database_connection()
→ initialize_database()
→ start_pipeline_run()

This order is intentional.

Reason:

On a fresh PostgreSQL database,
pipeline_run may not exist yet.

Therefore initialization must happen before attempting
to create the first tracked pipeline run.

A bootstrap failure before run_id exists is not recorded in pipeline_run, because no run row was created successfully.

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

The business logic should not eventually depend on a hard-coded single symbol.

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

Important command:

docker compose up -d

Open PostgreSQL:

docker compose exec database psql -U harry -d financial_market_db

Important warning:

docker compose down -v

must not be used unless intentionally deleting the local PostgreSQL data volume.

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

Each successful storage operation creates:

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

Raw storage exists for:

auditability
debugging
replayability
reprocessing without another API request
protection against transformation bugs
visibility into provider schema changes

Committed fixture:

tests/fixtures/twelve_data_aapl_daily_sample.json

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

Verified:

live response → 30 MarketPriceRecord objects
fixture       → 3 MarketPriceRecord objects

Current limitation:

The transformation layer assumes required provider fields exist.

Missing keys, malformed dates, malformed numeric values,
and similar problems currently raise their original Python exceptions.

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

Current PostgreSQL staging uniqueness key is stronger:

source_name + symbol + interval + price_date

This difference may be reviewed later when the validation layer becomes provider- and interval-aware.

Validation behavior:

returns structured issues
does not silently modify records
does not silently remove invalid records
receives current_date explicitly
separates record-level and collection-level checks

Verified:

valid live records       → 0 issues
intentionally broken row → multiple structured issues
intentional duplicate    → duplicate_record

Important limitation:

rows_rejected currently counts validation issues,
not unique rejected records.

One record may create several validation issues.

PostgreSQL Connection Contract

File:

src/database.py

Implemented:

create_connection() -> psycopg.Connection
check_database_connection() -> bool

Health-check flow:

open connection
→ create cursor
→ execute SELECT 1
→ fetch one row
→ verify value equals 1
→ close cursor and connection

The health check proves that PostgreSQL can execute and return SQL, not only that a network socket opened.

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
references
pipeline_run.run_id

All initialization statements execute inside one PostgreSQL transaction.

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

Batch load function:

load_market_price_records(
    records: list[MarketPriceRecord],
) -> None

Behavior:

empty records
→ return without opening connection

non-empty records
→ create parameter tuples
→ open one connection
→ cursor.executemany()
→ commit once

Verified initial load:

30 validated AAPL records
→ 30 rows in market_data.daily_prices

Verified duplicate protection:

same historical batch loaded again
→ psycopg.errors.UniqueViolation
→ complete transaction rolled back
→ row count remained unchanged

Initial-Load Guard

Function:

market_prices_exist() -> bool

Current behavior:

daily_prices empty
→ perform initial batch insert

daily_prices contains any row
→ skip initial load

Important limitation:

This is only a temporary initial-load guard.

It is not:

incremental extraction
per-asset state checking
date-range comparison
upsert logic
correction handling
multi-asset loading

This guard will be replaced by proper per-asset incremental logic in later sprints.

Pipeline Run History

Table:

market_data.pipeline_run

Grain:

one row per invocation of the top-level pipeline

One execution of:

python -m src.main

creates one run row.

The row does not represent:

one market-price observation
one pipeline stage
one asset-level event

Columns:

run_id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY
started_at        TIMESTAMPTZ NOT NULL
finished_at       TIMESTAMPTZ
status            TEXT NOT NULL
run_type          TEXT NOT NULL
requested_assets  TEXT[] NOT NULL
rows_extracted    INTEGER NOT NULL DEFAULT 0
rows_inserted     INTEGER NOT NULL DEFAULT 0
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
→ insert row with status = running
→ PostgreSQL generates run_id
→ return run_id to Python
→ execute pipeline
→ update same row to success or failed

The same row is updated throughout the execution.

A separate row is not created for:

start
success
failure

Starting a run:

start_pipeline_run(
    run_type: str,
    requested_assets: tuple[str, ...],
    started_at: datetime,
) -> int

Uses:

INSERT ... RETURNING run_id

Successful completion:

mark_pipeline_run_success(
    run_id: int,
    finished_at: datetime,
    rows_extracted: int,
    rows_inserted: int,
    rows_rejected: int,
) -> None

Failed completion:

mark_pipeline_run_failed(
    run_id: int,
    finished_at: datetime,
    error_message: str,
    rows_extracted: int,
    rows_inserted: int,
    rows_rejected: int,
) -> None

Both completion functions verify:

cursor.rowcount == 1

A missing run ID raises RuntimeError.

Current counter semantics:

rows_extracted
→ observations received from Twelve Data

rows_inserted
→ records actually inserted into daily_prices

rows_rejected
→ validation issues found

Repeated initial-load success example:

status = success
rows_extracted = 30
rows_inserted = 0
rows_rejected = 0

This means:

the API and processing succeeded
but loading was deliberately skipped
because staging already contained data

It does not mean the run failed.

Known limitation:

If the Python process terminates after creating the run
but before success or failure is recorded,
a stale row may remain:

status = running
finished_at = NULL

No heartbeat or stale-run recovery exists yet.

Pipeline State

Table:

market_data.pipeline_state

Purpose:

store the current confirmed processing checkpoint
for each independent data stream

Grain:

one row per source_name + symbol + interval

Examples of separate state streams:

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

The foreign key proves:

the referenced run exists

It does not by itself prove:

the referenced run has status = success

That success rule is enforced by pipeline flow and must later be covered by tests.

Typed state snapshot:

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

no successful processing checkpoint exists yet
for that source + symbol + interval

It is not an error.

Save behavior:

state missing
→ insert first checkpoint

state exists
→ update existing checkpoint

Backward protection:

existing checkpoint <= proposed checkpoint
→ update allowed

existing checkpoint > proposed checkpoint
→ update rejected

The current SQL protects against moving the checkpoint backwards.

Pipeline state uses the latest date actually stored in PostgreSQL:

SELECT MAX(price_date)
FROM market_data.daily_prices
WHERE source_name = %s
  AND symbol = %s
  AND interval = %s;

Function:

get_latest_market_price_date(
    source_name: str,
    symbol: str,
    interval: str,
) -> date | None

This is intentional.

The pipeline does not use:

latest date returned by API

as the state checkpoint.

It uses:

latest matching date confirmed in PostgreSQL

This prevents a skipped or failed load from advancing state beyond stored data.

Core invariant:

pipeline_state must never claim progress
that PostgreSQL has not successfully stored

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

A successful repeated run may:

keep the same last_successful_date
update last_successful_run_id
update updated_at

Sprint 9 Final Verification

Verified successful repeated initial-load run:

run_id = 25
status = success
rows_extracted = 30
rows_inserted = 0
rows_rejected = 0
error_message = NULL

Verified state after run 25:

source_name = twelve_data
symbol = AAPL
interval = 1day
last_successful_date = 2026-07-22
last_successful_run_id = 25

Verified state creation:

missing pipeline_state row
→ save_pipeline_state()
→ inserted first checkpoint

Verified state update:

existing state
+ same or newer checkpoint
→ same row updated

Verified backward protection:

existing newer checkpoint
+ proposed older checkpoint
→ RuntimeError
→ state unchanged

Verified failed-run behavior using a temporary forced failure:

run_id = 18
status = failed
error_message = Temporary pipeline-state failure test

After the failed run:

pipeline_state remained linked to the previous successful run
last_successful_date did not advance

Verified database bootstrap behavior:

check database
→ initialize tables
→ start tracked run

This supports execution against a fresh database.

Current Transaction Model

Each database function currently owns its own connection and transaction.

Current sequence may use separate transactions for:

staging load
state read
state insert or update
run success update
run failure update

This creates an important known limitation:

the full successful pipeline database work
is not one atomic PostgreSQL transaction

Example possible inconsistency:

data load commits
→ state update fails

Result:

data may be ahead of state

This is inconvenient but safer than:

state ahead of data

A stale checkpoint may cause reprocessing.

An advanced checkpoint with missing data may cause silent skipping.

Current architecture intentionally prefers:

state never ahead of confirmed stored data

Future transaction design should likely group:

staging upsert
→ warehouse updates
→ pipeline_state update

inside one logical transaction per asset or batch.

Raw-file writing remains outside PostgreSQL and requires separate failure reasoning.

Current Concurrency Limitation

Current state coordinator:

save_pipeline_state()

performs:

SELECT current state
→ INSERT or UPDATE

The operations use separate database calls.

This is acceptable for the current single-process development stage.

It is not fully safe for concurrent pipeline processes because another process could modify the state between the read and write.

Concurrency-safe conflict handling belongs to later PostgreSQL work.

Do not introduce ON CONFLICT during Sprint 10 unless the sprint plan is intentionally changed.

Current Success Semantics

A tracked pipeline run is successful when:

API request succeeds
raw response is saved
metadata sidecar is saved
raw replay succeeds
transformation succeeds
validation returns no issues
staging load succeeds or is deliberately skipped
latest stored database date is found
pipeline state is saved successfully
pipeline run is marked success

A deliberate staging skip can still be successful.

A missing inserted-row count does not automatically mean failure.

Current Failure Semantics

Critical failures include:

API request exception
raw-storage failure
raw-replay failure
transformation failure
validation issues
staging load failure
latest stored date missing
pipeline-state save failure
pipeline-run completion update failure

After run_id exists:

critical failure
→ mark run failed
→ save current counters
→ save concise error message
→ re-raise original exception

Before run_id exists:

database bootstrap failure
or start_pipeline_run() failure
→ no run row exists to update
→ original exception is re-raised

Current Known Limitations

1. Single Asset

The pipeline currently processes only:

AAPL

Multi-asset request and failure policy are not implemented.

2. Initial-Load Guard Is Global

market_prices_exist()

checks whether the staging table contains any rows.

It does not check state per asset.

3. No Incremental API Request Planning

The API request does not yet use:

start_date
end_date
last_successful_date
overlap window

4. No Upsert

The staging load currently uses normal INSERT.

Duplicate business keys raise UniqueViolation.

5. No Correction Handling

If the provider corrects an existing price date, the current load cannot update that row.

6. Separate Database Transactions

Data, state, and run completion do not yet commit atomically.

7. State Read-Then-Write Race

save_pipeline_state() is not concurrency-safe.

8. Stale Running Runs

Unexpected process termination can leave a run in running.

9. Validation Issue Count

rows_rejected counts issues, not unique records.

10. No Automated Sprint 9 Tests Yet

The run-history and state behavior were verified manually in PostgreSQL.

Automated database and coordinator tests remain for later testing work.

Current Files and Responsibilities

src/main.py
→ top-level pipeline coordination

src/config.py
→ API and PostgreSQL configuration

src/api_client.py
→ Twelve Data request and provider-level error handling

src/raw_storage.py
→ immutable raw JSON and metadata storage

src/transform.py
→ typed normalization

src/validate.py
→ structured market-data validation

src/database.py
→ PostgreSQL connections, initialization, staging, run history, state

No general SQL execution abstraction exists.

No incremental extraction module exists yet.

No upsert module exists yet.

No warehouse module exists yet.

Current Important Functions

Configuration

get_twelve_data_api_key() -> str
get_postgres_settings() -> PostgresSettings

API

request_time_series(
    symbol: str,
    interval: str,
) -> dict

Raw Storage

store_raw_response()
load_raw_response()
build_raw_metadata_path()

Transformation

transform_time_series_response(
    data: dict,
    ingestion_metadata: dict,
) -> list[MarketPriceRecord]

Validation

validate_market_price_records(
    records: list[MarketPriceRecord],
    current_date: date,
) -> list[MarketDataValidationIssue]

Database Bootstrap and Staging

create_connection()
check_database_connection()
initialize_database()
create_market_prices_table()
load_market_price_records()
market_prices_exist()
get_latest_market_price_date()

Run History

create_pipeline_run_table()
start_pipeline_run()
mark_pipeline_run_success()
mark_pipeline_run_failed()

State

create_pipeline_state_table()
get_pipeline_state()
insert_pipeline_state()
update_pipeline_state()
save_pipeline_state()

Next Sprint

Sprint 10 — Incremental Extraction

Goal:

use pipeline_state to decide what date range should be requested
instead of always performing the same initial historical request

Learning topics:

full load versus incremental load
watermarks
control tables as operational memory
inclusive and exclusive date boundaries
next required date
assets with no state
assets with existing state
assets with different checkpoint dates
overlap windows
late-arriving data
corrected provider observations
safe request planning

Expected architecture direction:

read pipeline_state
→ choose full-load or incremental path
→ calculate requested date range
→ call API with that range
→ preserve raw response
→ transform and validate

Do not begin yet:

ON CONFLICT upserts
staging correction updates
warehouse modeling
analytical SQL

These belong to later sprints.

Sprint 10 Starting Questions

The next session should begin by teaching:

What is a watermark operationally?
Why is pipeline_state the source of the watermark?
What does no state row mean?
Should the next request begin on the stored date or the following date?
What is an inclusive boundary?
What is an exclusive boundary?
Why might an overlap window be useful?
What can go wrong if the provider corrects older data?

Do not begin implementation before these rules are understood.

Learning Workflow

For each new concept:

Explain what it means.

Explain why it exists.

Show where it fits in the architecture.

Teach the exact Python or SQL syntax.

Show a small unrelated example.

Explain common mistakes.

Give one focused project task.

Let the user implement it.

Review only important issues.

Continue at a good pace.

The user should write the implementation.

Do not provide complete project functions before teaching the concept.

Run Commands

Activate environment:

source .venv/bin/activate

Start PostgreSQL:

docker compose up -d

Check Docker:

docker compose ps

Run pipeline:

python -m src.main

Open PostgreSQL:

docker compose exec database psql -U harry -d financial_market_db

Run tests:

python -m pytest

Useful PostgreSQL Queries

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

Staging row count:

SELECT COUNT(*)
FROM market_data.daily_prices;

Files Most Recently Updated

src/database.py
src/main.py
DAILY_REPORT.md
PROJECT_STATE.md

Next Session Starting Point

Start with:

Sprint 10 — Incremental Extraction

First topic:

pipeline_state as a watermark source

Then teach:

full-load decision
incremental-load decision
date-boundary semantics

Do not start with upserts, warehouse tables, or analytical SQL.