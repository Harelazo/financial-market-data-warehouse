PROJECT_STATE.md

Project Name

Financial Market Data Warehouse

Project Purpose

Build a production-style Data Engineering pipeline that retrieves real financial-market data from an external API, preserves original responses, transforms and validates observations, loads data incrementally into PostgreSQL, tracks operational execution and progress, and exposes the data through an analytical warehouse.

The project demonstrates:

External API ingestion→ raw-data preservation→ replayability→ typed transformation→ explicit validation→ PostgreSQL staging→ pipeline run history→ pipeline state tracking→ watermark-based incremental extraction→ overlap windows→ incremental upserts→ correction handling→ idempotent execution→ warehouse modeling→ fact and dimension loading→ PostgreSQL integration testing→ analytical SQL→ automated testing→ Docker→ scheduling→ professional documentation

The project focuses on transferable Data Engineering concepts rather than repeating the previous:

CSV→ Pandas→ SQLite→ reports

Current Status

Completed:

Sprint 1 — Feasibility, API Fundamentals, and Project DefinitionSprint 2 — Repository Setup and ConfigurationSprint 3 — API ClientSprint 4 — Raw Data LayerSprint 5 — Transformation and NormalizationSprint 6 — ValidationSprint 7 — PostgreSQL Fundamentals and Docker DatabaseSprint 8 — Staging Schema and Initial LoadSprint 9 — Pipeline Run History and StateSprint 10 — Incremental ExtractionSprint 11 — Incremental Upserts and Correction HandlingSprint 12 — Warehouse Modeling and Warehouse LoadingSprint 13 — Analytical SQL

Sprint 13 is complete. It was intentionally closed after five meaningful analytical features rather than adding a sixth feature only for volume.

Implemented in Sprint 13:

get_return_since_date(...)→ return between the first trading observation on/after a requested date and the latest trading observation

get_moving_average_info(...)→ latest-price snapshot with MA20 / MA50 / MA100 / MA150 / MA200 and above/below flags

get_daily_price_change(...)→ latest versus previous trading observation using LAG()

get_distance_from_all_time_high(...)→ latest close versus historical closing-price ATH using MAX(...) OVER ()

get_rolling_volatility_info(...)→ latest-date snapshot with current price and 20-return rolling daily volatility→ daily returns are built from LAG(close_price)→ STDDEV_SAMP(...) is calculated over a rolling 20-row window→ volatility_20 is None until 20 non-null daily returns are available

Sprint 13 test coverage includes focused happy-path, insufficient-history, and missing-asset behavior for the new analytical features.

Analytical SQL concepts now practiced:

CTEsMIN / MAX / AVG / COUNTORDER BY / LIMITCASE WHENFILTERNULL handlingROW_NUMBER()LAG()aggregate window functionsSTDDEV_SAMP()window frames with ROWS BETWEEN ... PRECEDING AND CURRENT ROWrolling calculationstrading-row versus calendar-day reasoningquery staging through sequential CTEs

Next planned phase:

Reliability, Retries, and Logging

Roadmap numbering note:The original PROJECT_3_PLAN.md labels Analytical SQL as Sprint 14 and Reliability as Sprint 15. The active project history and DAILY_REPORT use Analytical SQL as Sprint 13. Preserve the active project history; the next substantive phase is Reliability, Retries, and Logging regardless of roadmap-number mismatch.

Not started:

multi-asset coordinationfull transaction redesignconcurrency improvementsautomated schedulingcloud deployment

Current High-Level Architecture

Twelve Data API↓src/api_client.py↓validated raw dictionary↓src/raw_storage.py↓immutable raw JSON + metadata sidecar↓replayable Python dictionary↓src/transform.py↓list[MarketPriceRecord]↓src/validate.py↓list[MarketDataValidationIssue]↓PostgreSQL stagingmarket_data.daily_prices↓incremental upsert↓warehouse dimension loading↓market_data.dim_exchangemarket_data.dim_assetmarket_data.dim_date↓warehouse fact upsert↓market_data.fact_daily_market_price↓pipeline state update↓pipeline run completion

Operational Tables

market_data.daily_prices→ normalized staging data→ incremental upsert→ duplicate prevention→ provider correction handling

market_data.pipeline_run→ one row per pipeline execution→ extracted / inserted / updated / rejected counters→ success / failure history

market_data.pipeline_state→ one row per source + symbol + interval→ confirmed watermark

Warehouse Tables

market_data.dim_exchange→ one row per exchange

market_data.dim_asset→ one row per source + symbol + exchange

market_data.dim_date→ one row per calendar date

market_data.fact_daily_market_price→ one row per asset per trading date

Current Entry Point

Run command:

python -m src.main

Current configured stream:

source_name = twelve_datasymbol = AAPLinterval = 1day

Current historical full-load start date:

2021-01-01

Current overlap window:

3 calendar days

Current Pipeline Flow

Bootstrap Flow

define symbol and interval→ check PostgreSQL connection→ initialize schema and all required operational / staging / warehouse tables

Initialization happens before start_pipeline_run().

This supports execution against a fresh PostgreSQL database where required tables may not exist yet.

A bootstrap failure before a run_id exists cannot be recorded in pipeline_run.

Extraction Planning Flow

read pipeline_state for source + symbol + interval→ receive PipelineState or None→ extract last_successful_date→ build ExtractionPlan→ choose full or incremental path→ calculate requested start and end dates

Tracked Pipeline Flow

create pipeline_run with status = running→ receive generated run_id→ inspect ExtractionPlan

No-Work Path

When:

should_extract = False

the pipeline:

does not call the API→ marks pipeline_run success→ records zero counters→ does not advance pipeline_state→ finishes

No-Data Path

When a valid request range exists but Twelve Data has no observations:

TwelveDataNoDataError→ mark pipeline_run success→ counters remain zero→ do not create raw files→ do not transform→ do not validate→ do not load staging→ do not load warehouse→ do not advance pipeline_state

Data-Bearing Path

request Twelve Data→ record rows_extracted→ save immutable raw JSON→ save metadata sidecar→ replay raw response→ transform observations into MarketPriceRecord objects→ validate records→ record rows_rejected→ fail if validation issues exist→ upsert staging daily_prices→ collect rows_inserted and rows_updated→ load warehouse dimensions and facts→ query latest confirmed staging price_date→ save pipeline_state→ mark pipeline_run success

Failure Flow

critical exception after run creation→ mark same pipeline_run failed→ preserve current counters→ store concise error message→ do not advance pipeline_state→ re-raise original exception

Data Source

Provider:

Twelve Data

Endpoint:

/time_series

Current interval:

1day

Verified account limits:

8 API credits per minute800 API credits per day

Approved initial assets:

AAPLMSFTNVDAAMZNGOOGLMETAJPMSPYQQQ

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

load local environment→ read required API key→ fail clearly when missing→ never print or commit the secret

PostgreSQL

Required environment variables:

POSTGRES_HOSTPOSTGRES_PORTPOSTGRES_DBPOSTGRES_USERPOSTGRES_PASSWORD

Current non-secret values:

POSTGRES_HOST=localhostPOSTGRES_PORT=5432POSTGRES_DB=financial_market_dbPOSTGRES_USER=harry

Settings contract:

@dataclass(frozen=True)class PostgresSettings:host: strport: intdbname: struser: strpassword: str

Configuration function:

get_postgres_settings() -> PostgresSettings

Docker and PostgreSQL

Current Docker service:

service: databaseimage: postgres:18container port: 5432host port: 5432named volume: postgres_datahealth check: pg_isready

Current platform:

Apple Siliconaarch64

Start PostgreSQL:

docker compose up -d

Open development PostgreSQL:

docker compose exec database psql -U harry -d financial_market_db

Open test PostgreSQL:

docker compose exec database psql -U harry -d financial_market_test_db

Important warning:

docker compose down -v

must not be used unless intentionally deleting the local PostgreSQL data volume.

API Client Contract

File:

src/api_client.py

Main function:

request_time_series(symbol: str,interval: str,start_date: date,end_date: date,) -> dict

Date parameters are converted with:

start_date.isoformat()end_date.isoformat()

Resulting format:

YYYY-MM-DD

Current query parameters include:

symbolintervalstart_dateend_dateapikey

Implemented error classes:

TwelveDataAPIErrorTwelveDataConnectionErrorTwelveDataHTTPErrorTwelveDataNoDataError

Timeout:

requests.exceptions.Timeout→ TwelveDataConnectionError

Connection failure:

requests.exceptions.ConnectionError→ TwelveDataConnectionError

HTTP error responses preserve provider error details when possible.

A valid request range with no observations is converted into:

TwelveDataNoDataError

Raw Data Layer

File:

src/raw_storage.py

Implemented:

save_raw_response()validate_filename_component()build_raw_filename()build_raw_file_path()store_raw_response()load_raw_response()build_raw_metadata()build_raw_metadata_path()store_raw_metadata()

Raw storage path:

data/raw/YYYY/MM/DD/

Each successful response creates:

<symbol><interval><timestamp>.json<symbol><interval><timestamp>.metadata.json

Current filename timestamp:

timezone-aware UTC

Atomic write behavior:

create temporary .tmp file→ complete JSON serialization→ replace final path

Existing final files are not silently overwritten.

Metadata sidecar fields:

sourceendpointsymbolintervalcaptured_atraw_file_path

Raw storage provides:

auditabilitydebuggingreplayabilityreprocessing without another API requestprotection against transformation bugsvisibility into provider schema changes

A no-data API response does not create a raw file.

Transformation Contract

File:

src/transform.py

Typed record:

@dataclassclass MarketPriceRecord:source_name: strsymbol: strinterval: strcurrency: strexchange: strprice_date: dateopen_price: Decimalhigh_price: Decimallow_price: Decimalclose_price: Decimalvolume: intcaptured_at: datetimeraw_file_path: str

Implemented:

parse_price_date()parse_price()parse_volume()parse_captured_at()transform_observation()transform_time_series_response()

Transformation flow:

provider metadata

raw observation

ingestion metadata→ one typed MarketPriceRecord

Conversion contract:

date string        → datetime.dateprice strings      → Decimalvolume string      → intcaptured_at string → timezone-aware datetime

Every transformed record preserves lineage to its raw source file.

Current limitation:

required provider fields are assumed to exist

Missing keys, malformed dates and malformed numeric values currently raise their original Python exceptions.

Validation Contract

File:

src/validate.py

Validation issue:

@dataclassclass MarketDataValidationIssue:symbol: strprice_date: datefield_name: strissue: str

Implemented:

check_negative_prices()check_negative_volume()check_ohlc_relationships()check_future_date()check_duplicate_records()validate_market_price_record()validate_market_price_records()

Record-level checks:

negative open pricenegative high pricenegative low pricenegative close pricenegative volumehigh below lowhigh below openhigh below closelow above openlow above closefuture price date

Collection-level check:

duplicate symbol + price_date

Current validation duplicate key:

symbol + price_date

Current PostgreSQL staging business key is stronger:

source_name + symbol + interval + price_date

This difference may be reviewed later.

Current rows_rejected behavior:

counts validation issuesnot unique rejected records

One record may produce multiple issues.

PostgreSQL Connection Contract

File:

src/database.py

Implemented:

create_connection() -> psycopg.Connectioncheck_database_connection() -> bool

Health-check flow:

open connection→ execute SELECT 1→ fetch one row→ verify value equals 1→ close cursor and connection

Database Initialization

Function:

initialize_database() -> None

Current initialization order:

CREATE SCHEMA IF NOT EXISTS market_data→ create_market_prices_table()→ create_pipeline_run_table()→ create_pipeline_state_table()→ create_exchange_dimension_table()→ create_date_dimension_table()→ create_asset_dimension_table()→ create_daily_market_price_fact_table()

Foreign-key order matters.

pipeline_state references pipeline_run.

dim_asset references dim_exchange.

fact_daily_market_price references dim_asset and dim_date.

Initialization statements inside initialize_database() run through one connection.

Staging Table

Table:

market_data.daily_prices

Grain:

one market-price observationper source_nameper symbolper intervalper price_date

Columns:

price_id      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEYsource_name   TEXT NOT NULLsymbol        TEXT NOT NULLinterval      TEXT NOT NULLcurrency      TEXT NOT NULLexchange      TEXT NOT NULLprice_date    DATE NOT NULLopen_price    NUMERIC NOT NULLhigh_price    NUMERIC NOT NULLlow_price     NUMERIC NOT NULLclose_price   NUMERIC NOT NULLvolume        BIGINT NOT NULLcaptured_at   TIMESTAMPTZ NOT NULLraw_file_path TEXT NOT NULL

Business key:

source_name

symbol

interval

price_date

Constraint:

CONSTRAINT uq_daily_prices_business_key UNIQUE (source_name,symbol,interval,price_date)

The unique constraint is both:

a database integrity rule

and

the conflict target for incremental upserts.

Incremental Upsert Loading

Function:

load_market_price_records(records: list[MarketPriceRecord],) -> tuple[int, int]

Return contract:

(rows_inserted, rows_updated)

Empty input:

[]→ (0, 0)→ no database connection is opened

Operational behavior:

new business key→ INSERT→ rows_inserted += 1

existing business key with changed business values→ UPDATE→ rows_updated += 1→ captured_at and raw_file_path move to the correcting raw source

existing business key with identical business values→ no INSERT→ no UPDATE→ no counter increment

Business-value change detection uses:

currencyexchangeopen_pricehigh_pricelow_priceclose_pricevolume

Lineage fields deliberately excluded from change detection:

captured_atraw_file_path

The loader uses PostgreSQL:

INSERT ... ON CONFLICT ... DO UPDATE

with:

IS DISTINCT FROM

and PostgreSQL 18 RETURNING old-row visibility.

Batch execution uses:

cursor.executemany(..., returning=True)

and iterates over:

cursor.results()

Pipeline Run History

Table:

market_data.pipeline_run

Grain:

one row per top-level pipeline invocation

One execution of:

python -m src.main

creates one run row.

Columns:

run_id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEYstarted_at        TIMESTAMPTZ NOT NULLfinished_at       TIMESTAMPTZstatus            TEXT NOT NULLrun_type          TEXT NOT NULLrequested_assets  TEXT[] NOT NULLrows_extracted    INTEGER NOT NULL DEFAULT 0rows_inserted     INTEGER NOT NULL DEFAULT 0rows_updated      INTEGER NOT NULL DEFAULT 0rows_rejected     INTEGER NOT NULL DEFAULT 0error_message     TEXT

Allowed statuses:

runningsuccessfailed

Implemented:

create_pipeline_run_table()start_pipeline_run()mark_pipeline_run_success()mark_pipeline_run_failed()

Counter semantics:

rows_extracted→ observations received from Twelve Data

rows_inserted→ new business keys inserted into daily_prices

rows_updated→ existing staging business keys whose business values actually changed

rows_rejected→ validation issues found

Important:

rows_inserted and rows_updated currently describe staging daily_prices only.

Warehouse-specific counters were deliberately not added in Sprint 12.

Pipeline State

Table:

market_data.pipeline_state

Purpose:

store the current confirmed processing checkpointfor each independent data stream

Grain:

one row per source_name + symbol + interval

Columns:

source_namesymbolintervallast_successful_datelast_successful_run_idupdated_at

Primary key:

source_name

symbol

interval

Foreign key:

last_successful_run_id→ market_data.pipeline_run(run_id)

Typed snapshot:

@dataclass(frozen=True)class PipelineState:last_successful_date: datelast_successful_run_id: intupdated_at: datetime

Implemented:

create_pipeline_state_table()get_pipeline_state()insert_pipeline_state()update_pipeline_state()save_pipeline_state()get_latest_market_price_date()

Core invariant:

pipeline_state must never claim progressthat PostgreSQL has not successfully stored

The checkpoint currently comes from:

SELECT MAX(price_date)FROM market_data.daily_pricesWHERE source_name = %sAND symbol = %sAND interval = %s;

A no-work or no-data run does not advance pipeline state.

Incremental Extraction Module

File:

src/incremental.py

Typed plan:

@dataclass(frozen=True)class ExtractionPlan:load_type: strstart_date: dateend_date: dateshould_extract: bool

Implemented:

build_extraction_plan(last_successful_date: date | None,full_load_start_date: date,end_date: date,overlap_days: int,) -> ExtractionPlan

Full-load path:

last_successful_date is None→ load_type = full→ start_date = full_load_start_date

Incremental path without overlap:

state existsoverlap_days = 0→ start_date = last_successful_date + 1 day

Incremental path with overlap:

state existsoverlap_days > 0→ start_date = last_successful_date - overlap_days

Example:

last_successful_date = 2026-08-04overlap_days = 3→ start_date = 2026-08-01

No-work planning:

next required date > end_date→ should_extract = False

Input validation:

overlap_days < 0→ ValueError

Sprint 10 — Incremental Extraction

Completed and verified:

watermark-based full/incremental planningdate-range API requestsoverlap windowsno-work behaviorno-data behaviorpipeline_state integration

Automated tests:

tests/test_incremental.py

Tested scenarios:

missing state creates full-load planexisting state creates incremental planno-overlap starts after watermarkoverlap starts before watermarkno new dates creates should_extract = Falsenegative overlap raises ValueError

All tests passed.

Sprint 11 — Incremental Upserts and Correction Handling

Concepts learned:

why overlap creates conflicts with existing business keysinsert-only loading versus idempotent loadingPostgreSQL conflict detectioncomposite conflict targetsDO NOTHING versus DO UPDATEEXCLUDEDprovider correction handlingIS DISTINCT FROMno-op conflictsinserted-versus-updated counters

Upsert invariants:

same business key + same business values→ final database state is unchanged

same business key + corrected business values→ existing row is updated

new business key→ new row is inserted

repeated loading→ no duplicate business rows

Dedicated test database:

financial_market_test_db

Automated PostgreSQL integration tests:

tests/test_database_upsert.py

Verified:

test database isolationnew record insertidempotent replayprovider correction update

Tests verify both function return values and actual PostgreSQL state.

Sprint 12 — Warehouse Modeling

Warehouse Model

Implemented:

market_data.dim_exchangemarket_data.dim_assetmarket_data.dim_datemarket_data.fact_daily_market_price

dim_exchange

Columns:

exchange_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEYexchange_name TEXT UNIQUE NOT NULL

Grain:

one row per exchange

Function:

get_or_create_exchange_key(exchange_name: str,) -> int

Behavior:

new exchange→ insert→ return new surrogate key

existing exchange→ return existing surrogate key

Repeated calls return the same exchange_key and do not create duplicates.

dim_asset

Columns:

asset_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEYsource_name TEXT NOT NULLsymbol TEXT NOT NULLcurrency TEXT NOT NULLexchange_key BIGINT NOT NULL

Business key:

source_name

symbol

exchange_key

Foreign key:

exchange_key→ market_data.dim_exchange(exchange_key)

Function:

get_or_create_asset_key(source_name: str,symbol: str,currency: str,exchange_key: int,) -> int

Behavior:

new business key→ insert asset→ return new asset_key

existing business key→ update currency from EXCLUDED.currency→ return existing asset_key

The function validates and strips text inputs.

exchange_key must be a positive integer and not a boolean.

dim_date

Columns:

date_key INTEGER PRIMARY KEYfull_date DATE UNIQUE NOT NULLyear INTEGERquarter INTEGERmonth INTEGERday_of_month INTEGERday_of_week INTEGERday_name TEXTis_weekend BOOLEAN

Grain:

one row per calendar date

date_key format:

YYYYMMDD

Example:

2026-08-07→ 20260807

Function:

get_or_create_date_key(full_date: date,) -> int

Calculated fields:

date_keyyearquartermonthday_of_monthday_of_week using isoweekday()day_nameis_weekend

Loading uses:

ON CONFLICT (date_key)DO NOTHING

The calculated date_key is always returned.

Repeated calls do not create duplicate dates.

fact_daily_market_price

Columns:

asset_key BIGINT NOT NULLdate_key INTEGER NOT NULLopen_price NUMERIC NOT NULLhigh_price NUMERIC NOT NULLlow_price NUMERIC NOT NULLclose_price NUMERIC NOT NULLvolume BIGINT NOT NULLcaptured_at TIMESTAMPTZ NOT NULL

Primary key:

asset_key

date_key

Grain:

one row per asset per trading date

Foreign keys:

asset_key→ market_data.dim_asset(asset_key)

date_key→ market_data.dim_date(date_key)

Function:

load_daily_market_price_fact(record: MarketPriceRecord,asset_key: int,date_key: int,) -> None

asset_key and date_key must be positive integers and not booleans.

The fact loader performs:

INSERT ...ON CONFLICT (asset_key, date_key)DO UPDATE

Updated columns:

open_pricehigh_pricelow_priceclose_pricevolumecaptured_at

Change detection uses business measures:

open_pricehigh_pricelow_priceclose_pricevolume

captured_at is deliberately excluded from the change-detection condition.

Therefore:

identical repeated fact→ no database update

same asset + date with corrected market values→ update existing fact row

Warehouse Orchestration Functions

Function:

load_market_price_dimensions(record: MarketPriceRecord,) -> tuple[int, int]

Flow:

record.exchange→ get_or_create_exchange_key()

record.source_name

record.symbol

record.currency

exchange_key→ get_or_create_asset_key()

record.price_date→ get_or_create_date_key()

return:

asset_key, date_key

Function:

load_market_price_warehouse_record(record: MarketPriceRecord,) -> None

Flow:

load dimensions→ receive asset_key and date_key→ load one fact row

Function:

load_market_price_warehouse_records(records: list[MarketPriceRecord],) -> None

Flow:

iterate through MarketPriceRecord batch→ call load_market_price_warehouse_record() for each record

Main Pipeline Warehouse Integration

Current relevant flow:

rows_inserted, rows_updated = load_market_price_records(records)

load_market_price_warehouse_records(records)

Warehouse loading occurs after successful staging upsert and before the pipeline watermark is advanced.

The existing rows_inserted and rows_updated counters still describe only the staging daily_prices upsert.

Warehouse End-to-End Verification

The pipeline was executed successfully with warehouse loading enabled.

Verified repeated execution.

Observed stable counts across an identical repeat:

market_data.dim_exchange→ 1 row

market_data.dim_asset→ 1 row

market_data.dim_date→ 4 rows

market_data.fact_daily_market_price→ 4 rows

This verifies:

no duplicate exchangeno duplicate assetno duplicate datesno duplicate facts

Warehouse JOIN Verification

Verified analytical relationship:

fact_daily_market_priceJOIN dim_assetJOIN dim_exchangeJOIN dim_date

Observed AAPL rows were returned with the expected:

symbolexchange_namefull_dateclose_pricevolume

This proves the warehouse relationships are usable for analytical SQL.

Warehouse Integration Tests

File:

tests/test_warehouse.py

The tests use:

POSTGRES_DB=financial_market_test_db

and initialize the required PostgreSQL schema and tables.

Implemented and passed:

test_get_or_create_exchange_key_is_idempotent

Verifies:

two calls for TEST_EXCHANGE return the same exchange_keyexactly one dim_exchange row exists

test_get_or_create_asset_key_is_idempotent

Verifies:

two calls for the same asset business key return the same asset_keyexactly one dim_asset row exists

test_get_or_create_asset_key_updates_currency

Verifies:

same asset business key→ same asset_key→ currency can be updated

test_get_or_create_date_key_is_idempotent

Verifies:

date(2026, 8, 7)→ date_key 20260807

Repeated calls return the same date_key.

Exactly one date row exists.

Verified stored:

year = 2026month = 8day_of_month = 7

test_load_daily_market_price_fact_inserts_record

Verifies:

one fact row is stored for asset_key + date_key

Stored values include:

open_pricehigh_pricelow_priceclose_pricevolume

test_load_daily_market_price_fact_is_idempotent

Verifies:

loading the same fact twice→ exactly one fact row remains

test_load_daily_market_price_fact_updates_corrected_record

Verifies:

same asset_key + date_key

corrected close_price and volume→ existing fact is updated→ no duplicate fact is created

test_load_market_price_warehouse_record_loads_complete_warehouse_record

Verifies one call to:

load_market_price_warehouse_record(record)

coordinates the full warehouse load.

The test queries:

fact_daily_market_price→ dim_asset→ dim_exchange→ dim_date

and verifies:

symbolexchange_namefull_dateclose_pricevolume

All tests in:

tests/test_warehouse.py

passed.

Sprint 12 Verified Invariants

one exchange is stored once

one asset business key is stored once

one calendar date is stored once

one fact exists per asset per trading date

surrogate keys remain stable across repeated loads

identical fact replay is idempotent

corrected market values update the existing fact

dimension relationships are protected by foreign keys

warehouse orchestration loads dimensions before the fact

the warehouse can be reconstructed through SQL JOINs

warehouse integration tests run against the isolated test database

Current Success Semantics

A normal data-bearing run is successful when:

API request succeedsraw response is savedmetadata sidecar is savedraw replay succeedstransformation succeedsvalidation returns no issuesstaging upsert succeedswarehouse loading succeedslatest stored staging date is foundpipeline state is savedpipeline run is marked success

A data-bearing run may legitimately complete with:

rows_extracted > 0rows_inserted = 0rows_updated = 0

when every overlap record already exists with identical business values.

A no-work run is successful with zero counters.

A no-data run is successful with zero counters and does not advance state.

Current Failure Semantics

Critical failures include:

API connection failureunexpected HTTP failureprovider error other than no-dataraw-storage failureraw-replay failuretransformation failurevalidation issuesstaging load failurewarehouse dimension failurewarehouse fact failurelatest stored date missingpipeline-state save failurerun completion failure

Critical failure behavior:

mark current pipeline_run failed→ preserve current counters→ store error message→ do not advance pipeline_state→ re-raise exception

Current Transaction Model

Each database function currently owns its own connection and transaction.

Separate transactions may be used for:

staging loaddimension get-or-create operationsfact loadstate readstate insert or updaterun success updaterun failure update

Possible inconsistency:

staging / warehouse data commits→ later state update fails

Result:

data may be ahead of state

This is inconvenient but safer than:

state ahead of data

A stale checkpoint may cause safe reprocessing.

An advanced checkpoint with missing data could cause silent skipping.

Future transaction design should likely group:

staging upsert→ warehouse updates→ pipeline_state update

inside one logical transaction per asset or batch.

Raw-file writing remains outside PostgreSQL.

Current Concurrency Limitation

save_pipeline_state()

currently performs:

SELECT current state→ INSERT or UPDATE

These operations are not fully concurrency-safe.

Another process could modify state between the read and write.

This remains acceptable for the current single-process development stage.

Current Known Limitations

Single Asset

The pipeline currently processes only:

AAPL

Multi-asset coordination and partial-failure policy are not implemented.

Separate Transactions

Staging loading, warehouse loading, state updates and run completion do not commit atomically.

A successful database commit followed by a later failure can leave stored data ahead of the watermark and cause safe reprocessing.

Warehouse Connection Granularity

Warehouse dimension and fact helper functions currently open their own database connections.

This is correct for the current learning stage but is not optimized for batch transaction efficiency.

State Read-Then-Write Race

save_pipeline_state() is not concurrency-safe.

It currently performs:

SELECT current state→ INSERT or UPDATE

without protecting the full read-modify-write sequence from another concurrent process.

Stale Running Runs

Unexpected process termination can leave:

status = runningfinished_at = NULL

Validation Issue Count

rows_rejected counts validation issues, not unique rejected records.

One invalid observation may produce several issues.

Test Database Is Manually Provisioned

PostgreSQL integration tests require:

financial_market_test_db

to exist before tests run.

Automated disposable-container provisioning is not implemented.

Full main.py Coordinator Coverage

Incremental, staging and warehouse components have automated tests.

The complete top-level main.py success / no-work / no-data / failure paths are still verified mainly through component tests and manual pipeline runs.

Single Latest Database Version

The staging and warehouse tables keep the latest accepted market values for a business key.

They do not preserve a database-level version history of every correction.

Immutable raw JSON files remain the audit source.

Schema Migration Strategy

Small schema evolution is currently handled directly in initialization code.

A dedicated migration framework has not been introduced.

Validation Key Difference

Batch duplicate validation currently checks:

symbol + price_date

while staging identity is:

source_name + symbol + interval + price_date

This may be aligned later if broader source / interval support requires it.

Current Files and Responsibilities

src/main.py→ top-level pipeline coordination→ incremental plan execution→ staging upsert→ warehouse load integration→ pipeline state and run completion coordination

src/config.py→ API and PostgreSQL configuration

src/api_client.py→ Twelve Data requests→ explicit date ranges→ provider and connection errors

src/raw_storage.py→ immutable raw JSON→ metadata sidecar→ replay support

src/transform.py→ typed normalization into MarketPriceRecord

src/validate.py→ structured market-data validation→ duplicate detection inside transformed batches

src/database.py→ PostgreSQL connections→ schema initialization→ staging upsert→ provider correction handling→ pipeline run history→ pipeline state→ warehouse DDL→ dimension get-or-create functions→ fact loading→ warehouse orchestration

src/incremental.py→ full / incremental planning→ watermark logic→ overlap-window logic

tests/test_incremental.py→ incremental extraction-planning unit tests

tests/test_database_upsert.py→ isolated PostgreSQL staging integration tests→ insert behavior→ idempotency→ provider correction handling

tests/test_warehouse.py→ isolated PostgreSQL warehouse integration tests→ dimension idempotency→ asset attribute update→ date-key generation→ fact insert→ fact idempotency→ fact correction→ warehouse orchestration

pytest.ini→ repository-root Python import path for pytest

DAILY_REPORT.md→ detailed development-session history

PROJECT_STATE.md→ current durable project architecture and status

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

An overlap window makes recent provider corrections visible.

Incremental extraction and incremental loading are separate concerns.

Insert-only loading is not suitable for repeated overlapping batches.

Idempotency means repeated identical input leaves the same correct final state.

ON CONFLICT uses a real unique rule; it does not infer business similarity.

EXCLUDED represents the incoming row involved in a conflict.

DO NOTHING prevents duplicate errors but cannot apply provider corrections.

DO UPDATE can replace an existing observation with corrected source values.

IS DISTINCT FROM safely expresses whether stored and incoming values differ.

Lineage metadata should not decide whether a business correction occurred.

Integration tests are necessary when correctness depends on PostgreSQL semantics.

State must never move ahead of successfully stored database data.

A warehouse table must have an explicit grain before implementation.

Dimensions provide reusable descriptive context.

Facts store measurable events at a defined grain.

Surrogate keys separate warehouse relationships from unstable or composite source identifiers.

Business keys are still required to identify whether a dimension member already exists.

A date dimension can use a deterministic YYYYMMDD integer key.

Foreign-key table creation order matters.

Idempotency must be preserved in both staging and warehouse layers.

Fact upserts can apply corrections without changing fact-table grain.

Warehouse orchestration tests verify that individually correct components are connected correctly.

A star schema makes analytical relationships explicit and prepares the project for reusable SQL analysis.

Additional Key Lessons from Sprint 13

Analytical queries should respect the warehouse grain and full asset identity.

Window functions can enrich rows without collapsing them.

The ORDER BY inside OVER(...) defines analytical row order and is distinct from the final query ordering.

LAG() operates on previous observations in the ordered row set, not necessarily the previous calendar day.

Aggregate window functions such as MAX(...) OVER () preserve rows while attaching historical context.

Rolling calculations use an explicit window frame such as ROWS BETWEEN 19 PRECEDING AND CURRENT ROW.

Twenty daily returns require twenty-one price observations.

STDDEV_SAMP() provides a useful daily-volatility measure over recent returns.

Sequential CTEs are useful when one analytical value depends on another, for example close prices → previous close → daily returns → rolling volatility.

Next Sprint

Begin:

Reliability, Retries, and Logging

Goal:

make the existing pipeline more operationally robust without redesigning the entire architecture.

Primary learning topics:

transient versus permanent failuresretry policyexponential backoffrate-limit handlingstructured operational loggingsecret-safe loggingfailure classificationtransaction boundariesrun summaries

Initial direction:

identify which current API / pipeline failures are retryable→ define a small retry policy→ add bounded retries and backoff where appropriate→ improve operational logging and failure visibility→ verify pipeline_run success / failure recording remains correct→ test the reliability behavior before moving to broader automated testing

Do not begin yet:

multi-asset coordinationlarge refactorsconcurrency improvementsschedulingcloud deployment

unless reliability work exposes a correctness requirement that makes one of them necessary.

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

Alternative:

python -m pytest

Run staging upsert integration tests:

pytest tests/test_database_upsert.py -v

Run warehouse integration tests:

pytest tests/test_warehouse.py -v

Open development PostgreSQL:

docker compose exec database psql -U harry -d financial_market_db

Open test PostgreSQL:

docker compose exec database psql -U harry -d financial_market_test_db

Useful Database Queries

Latest pipeline runs:

SELECTrun_id,started_at,finished_at,status,run_type,requested_assets,rows_extracted,rows_inserted,rows_updated,rows_rejected,error_messageFROM market_data.pipeline_runORDER BY run_id DESC;

Current pipeline state:

SELECTsource_name,symbol,interval,last_successful_date,last_successful_run_id,updated_atFROM market_data.pipeline_state;

Latest stored staging market date:

SELECT MAX(price_date)FROM market_data.daily_pricesWHERE source_name = 'twelve_data'AND symbol = 'AAPL'AND interval = '1day';

Warehouse row counts:

SELECT COUNT() FROM market_data.dim_exchange;SELECT COUNT() FROM market_data.dim_asset;SELECT COUNT() FROM market_data.dim_date;SELECT COUNT() FROM market_data.fact_daily_market_price;

Warehouse verification JOIN:

SELECTasset.symbol,exchange.exchange_name,calendar.full_date,fact.close_price,fact.volumeFROM market_data.fact_daily_market_price AS factJOIN market_data.dim_asset AS assetON fact.asset_key = asset.asset_keyJOIN market_data.dim_exchange AS exchangeON asset.exchange_key = exchange.exchange_keyJOIN market_data.dim_date AS calendarON fact.date_key = calendar.date_keyORDER BY calendar.full_date;