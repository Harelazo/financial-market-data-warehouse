DAILY_REPORT.md

Date

2026-08-07

Project

Project 3 — Financial Market Data Warehouse

Completed Today

Completed:

Sprint 10 — Incremental ExtractionSprint 11 — Incremental Upserts and Correction HandlingSprint 12 — Warehouse Modeling

Sprint 10 — Incremental Extraction

Incremental Extraction Planning

Implemented a dedicated incremental-extraction planning module:

src/incremental.py

Created:

@dataclass(frozen=True)class ExtractionPlan

The extraction plan stores:

load_typestart_dateend_dateshould_extract

Implemented:

build_extraction_plan()

The function accepts:

last_successful_datefull_load_start_dateend_dateoverlap_days

Implemented full-load behavior:

missing pipeline_state→ no trusted watermark exists→ load_type = full→ request from configured historical start date

Implemented incremental-load behavior:

existing pipeline_state→ use last_successful_date as the watermark→ load_type = incremental→ calculate the next API request range

Implemented no-overlap behavior:

overlap_days = 0→ request starts one day after last_successful_date

Implemented overlap-window behavior:

overlap_days > 0→ request starts before the watermark→ recent stored dates are deliberately requested again

Example:

last_successful_date = 2026-08-04overlap_days = 3

requested start date = 2026-08-01

The overlap window allows the pipeline to retrieve recent dates again so that provider corrections can be detected and loaded safely.

Added validation:

negative overlap_days→ ValueError

Implemented no-work planning:

next required date > request end date→ should_extract = False

Created:

tests/test_incremental.py

Tested:

missing state produces a full-load planexisting state produces an incremental planno-overlap starts after the watermarkoverlap starts before the watermarkno new date range produces should_extract = Falsenegative overlap is rejected

All incremental-planning tests passed.

Pipeline-State Integration

Integrated pipeline_state into main.py.

Current planning flow:

initialize PostgreSQL→ read pipeline_state for source + symbol + interval→ extract last_successful_date or None→ build ExtractionPlan→ start pipeline run using the calculated load_type

The pipeline now uses:

pipeline_state.last_successful_date

as the operational watermark for planning the next API request.

Current configured stream:

source_name = twelve_datasymbol = AAPLinterval = 1day

Current configured full-load start date:

2021-01-01

Current configured overlap:

3 calendar days

API Date-Range Support

Updated:

src/api_client.py

request_time_series() now accepts:

start_date: dateend_date: date

The dates are converted using:

start_date.isoformat()end_date.isoformat()

and sent to Twelve Data as query parameters:

start_date=YYYY-MM-DDend_date=YYYY-MM-DD

The API request is now controlled by the calculated ExtractionPlan.

Current extraction flow:

pipeline_state→ watermark→ ExtractionPlan→ start_date and end_date→ Twelve Data API request

No-Work and No-Data Behavior

Implemented two distinct operational cases.

No Work Required

When:

should_extract = False

the pipeline:

creates pipeline_run→ does not call the API→ marks the run successful→ records zero counters→ does not advance pipeline_state

Expected counters:

rows_extracted = 0rows_inserted = 0rows_updated = 0rows_rejected = 0

Valid Range but No Provider Data

Twelve Data may return no observations for a valid range because of:

weekendsmarket holidaysthe current trading day not being published yet

Improved HTTP error handling so provider error messages are preserved instead of showing only the HTTP status code.

Created:

class TwelveDataNoDataError(Exception)

The API client now detects the provider message:

No data is available on the specified dates.

and raises:

TwelveDataNoDataError

main.py handles this as a successful zero-row run:

TwelveDataNoDataError→ mark pipeline_run success→ counters remain zero→ do not create raw files→ do not transform or validate→ do not advance pipeline_state

Other API and pipeline failures still follow the normal failed-run flow.

Sprint 10 Verified Behavior

Verified no-data incremental run:

ExtractionPlan = incrementalstart_date = 2026-08-05end_date = 2026-08-05should_extract = True

Twelve Data returned:

No data is available on the specified dates.

The pipeline completed without a traceback.

Verified PostgreSQL result:

pipeline_run = 11status = successrun_type = incrementalrows_extracted = 0rows_inserted = 0rows_rejected = 0error_message = NULL

Verified pipeline state remained unchanged:

source_name = twelve_datasymbol = AAPLinterval = 1daylast_successful_date = 2026-08-04last_successful_run_id = 2

This confirms that a no-data response does not incorrectly advance the watermark.

Verified overlap extraction:

watermark = 2026-08-04overlap_days = 3request start date = 2026-08-01request end date = 2026-08-05

Twelve Data returned:

2 observations

Verified processing flow:

API request succeeded→ raw response saved→ raw replay matched original→ 2 observations transformed→ 0 validation issues

At that point, the staging load was deliberately skipped by the temporary initial-load guard because daily_prices already contained data. This limitation was removed in Sprint 11.

Sprint 11 — Incremental Upserts and Correction Handling

Upsert Fundamentals Learned

Covered:

why overlap creates conflicts with existing business keysinsert-only loading versus idempotent loadingoperational meaning of an upserthow PostgreSQL detects a conflictconflict targetsDO NOTHING versus DO UPDATEthe EXCLUDED rowprovider correction handling

The business key of market_data.daily_prices remains:

source_name

symbol

interval

price_date

The existing UNIQUE constraint is now used as the conflict target for incremental loading.

Incremental Upsert Loading

Updated:

src/database.py

Replaced insert-only behavior in:

load_market_price_records()

with PostgreSQL upsert behavior:

INSERT ...ON CONFLICT (source_name,symbol,interval,price_date)DO UPDATE

The upsert updates the latest provider values for:

currencyexchangeopen_pricehigh_pricelow_priceclose_pricevolumecaptured_atraw_file_path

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

currencyexchangeopen_pricehigh_pricelow_priceclose_pricevolume

The following lineage fields are deliberately not part of the change-detection condition:

captured_atraw_file_path

They naturally differ on every new extraction. Including them in the condition would incorrectly classify every overlap as a correction.

Current behavior:

new business key→ INSERT

existing business key with changed business values→ UPDATE

existing business key with identical business values→ no database change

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

RETURNINGold.price_id IS NULL AS was_inserted,old.price_id IS NOT NULL AS was_updated;

Used Psycopg batch result handling:

cursor.executemany(insert_query,values,returning=True,)

and iterated through:

cursor.results()

Result behavior:

INSERT→ RETURNING row→ was_inserted = True

real UPDATE→ RETURNING row→ was_updated = True

identical conflict skipped by the DO UPDATE WHERE condition→ no RETURNING row→ no counter increment

This gives the counters operational meaning:

rows_inserted→ genuinely new business-key rows

rows_updated→ existing rows whose business values were genuinely corrected

Pipeline-Run Schema Update

Added a new operational counter to:

market_data.pipeline_run

New column:

rows_updated INTEGER NOT NULL DEFAULT 0CHECK (rows_updated >= 0)

Updated create_pipeline_run_table() for fresh databases.

Added an idempotent schema migration for the existing development database:

ALTER TABLE market_data.pipeline_runADD COLUMN IF NOT EXISTS rows_updatedINTEGER NOT NULL DEFAULT 0;

Verified through information_schema.columns that the column:

existsuses integeris not nullablehas a default of 0

Pipeline-Run Function Integration

Updated:

mark_pipeline_run_success()mark_pipeline_run_failed()

Both functions now accept and store:

rows_updated

Updated main.py to initialize:

rows_updated = 0

The pipeline now receives both values directly from the database load:

rows_inserted, rows_updated = load_market_price_records(records)

All run-completion paths now store the new counter:

no-work success→ rows_updated = 0

no-data success→ rows_updated = 0

normal success→ actual rows_updated value

failed run→ rows_updated accumulated before the failure

Removed the unused market_prices_exist import from main.py after eliminating the temporary guard.

Manual Upsert Verification

Created a temporary manual upsert check and verified:

New Record

first load→ (1, 0)

Identical Replay

same record loaded again→ (0, 0)

Provider Correction

same business key

changed business values→ (0, 1)

Verified in PostgreSQL:

only one row remained for the business keycorrected values replaced the previous valuesraw_file_path changed to the correction source

Mixed Batch

Verified one batch containing:

one identical existing recordone corrected existing recordone new record

Expected and observed result:

(1, 1)

This confirms that Psycopg result-set iteration counts mixed batch operations correctly.

The temporary manual-check file and test_provider development records were removed after verification.

Isolated PostgreSQL Test Database

Created a dedicated PostgreSQL test database:

financial_market_test_db

The development and testing databases are now separated conceptually:

financial_market_db→ development data

financial_market_test_db→ integration-test data

Added:

pytest.ini

with the project root on the Python path so both of the following forms can import src correctly:

pytestpython -m pytest

Verified that tests can temporarily override:

POSTGRES_DB

using pytest monkeypatch, and PostgreSQL itself confirmed:

current_database() = financial_market_test_db

Database Integration Tests

Created:

tests/test_database_upsert.py

Added a pytest fixture that:

sets POSTGRES_DB to financial_market_test_db→ initializes the schema and tables→ deletes only source_name = test_provider before each test→ runs the test→ deletes only source_name = test_provider after each test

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

rows_inserted = 1rows_updated = 0one row exists in PostgreSQLstored business key is correctstored close price is correctstored volume is correctstored raw_file_path is correct

Idempotent Replay Test

test_load_market_price_records_is_idempotent

Verifies:

first load = (1, 0)identical second load = (0, 0)exactly one row remains for the business keystored values remain unchanged

Provider-Correction Test

test_load_market_price_records_updates_corrected_record

Verifies:

original load = (1, 0)corrected load = (0, 1)exactly one row remains for the business keycorrected close price is storedcorrected volume is storedupdated raw_file_path is stored

The correction test remains intentionally focused rather than checking every database column.

All current tests in:

tests/test_database_upsert.py

passed.

Current Successful Pipeline Flow

check PostgreSQL→ initialize schema, tables and small compatible schema migrations→ read pipeline_state→ build full or incremental ExtractionPlan→ create pipeline_run→ skip successfully when no request is requiredor→ request the calculated API date range→ handle valid no-data response successfullyor→ preserve raw response→ replay raw response→ transform→ validate→ upsert records into daily_prices→ insert genuinely new rows→ update genuine provider corrections→ ignore identical overlapping rows→ count inserted and updated rows separately→ read latest confirmed stored market date→ save pipeline_state→ mark pipeline_run successful with all counters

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

src/incremental.pytests/test_incremental.pysrc/api_client.pysrc/main.pysrc/database.pytests/test_database_upsert.pypytest.iniDAILY_REPORT.md

Database Changes

market_data.pipeline_run.rows_updated

was added as:

INTEGER NOT NULL DEFAULT 0CHECK (rows_updated >= 0)

A separate test database was created:

financial_market_test_dbSprint 12 — Warehouse Modeling

Warehouse Model Implemented

Implemented a star-style analytical warehouse in PostgreSQL with:

market_data.dim_exchangemarket_data.dim_assetmarket_data.dim_datemarket_data.fact_daily_market_price

Warehouse grain:

dim_exchange→ one row per exchange

dim_asset→ one row per source + symbol + exchange

dim_date→ one row per calendar date

fact_daily_market_price→ one row per asset per trading date

Surrogate Keys and Dimension Loading

Implemented:

get_or_create_exchange_key()

Behavior:

new exchange→ insert exchange→ return generated exchange_key

existing exchange→ return existing exchange_key

Repeated calls with the same exchange are idempotent and return the same surrogate key.

Implemented:

get_or_create_asset_key()

Business key:

source_name

symbol

exchange_key

Behavior:

new asset→ insert asset→ return generated asset_key

existing asset→ update currency from the incoming value→ return the existing asset_key

Implemented input validation for text values and exchange_key.

Implemented:

get_or_create_date_key()

date_key format:

YYYYMMDD

Example:

2026-08-07→ 20260807

The date dimension stores:

full_dateyearquartermonthday_of_monthday_of_weekday_nameis_weekend

Repeated calls for the same date do not create duplicate date rows.

Fact Loading

Implemented:

load_daily_market_price_fact()

Primary key:

asset_key

date_key

The fact loader stores:

open_pricehigh_pricelow_priceclose_pricevolumecaptured_at

It uses PostgreSQL:

INSERT ...ON CONFLICT (asset_key, date_key)DO UPDATE

The update occurs only when market values genuinely change.

Business values used for change detection:

open_pricehigh_pricelow_priceclose_pricevolume

captured_at is deliberately excluded from the change-detection condition.

This prevents a new extraction timestamp by itself from being treated as a market-data correction.

Warehouse Orchestration

Implemented:

load_market_price_dimensions()

Flow:

record.exchange→ get_or_create_exchange_key()

record source + symbol + currency + exchange_key→ get_or_create_asset_key()

record.price_date→ get_or_create_date_key()

→ return asset_key and date_key

Implemented:

load_market_price_warehouse_record()

Flow:

load dimensions→ receive asset_key and date_key→ load fact row

Implemented:

load_market_price_warehouse_records()

The function processes a list of MarketPriceRecord objects and loads each record into the warehouse.

Main Pipeline Integration

Integrated warehouse loading into:

src/main.py

Current successful data-loading flow:

transform observations→ validate records→ upsert staging daily_prices→ load warehouse dimensions and facts→ read latest confirmed stored market date→ update pipeline_state→ mark pipeline_run successful

Current relevant main.py flow:

rows_inserted, rows_updated = load_market_price_records(records)

load_market_price_warehouse_records(records)

The existing rows_inserted and rows_updated counters continue to describe the staging daily_prices upsert.

No separate warehouse counters were added during Sprint 12.

End-to-End Verification

Executed the complete pipeline successfully with warehouse loading enabled.

Verified repeated execution.

Observed warehouse counts remained stable across an identical repeated load:

market_data.dim_exchange→ 1 row

market_data.dim_asset→ 1 row

market_data.dim_date→ 4 rows

market_data.fact_daily_market_price→ 4 rows

This verified:

no duplicate exchange rowsno duplicate asset rowsno duplicate date rowsno duplicate fact rows

Verified Warehouse Join

Successfully joined:

fact_daily_market_price→ dim_asset→ dim_exchange→ dim_date

and recovered the expected AAPL market observations with:

symbolexchangefull_dateclose_pricevolume

Warehouse Integration Tests

Created:

tests/test_warehouse.py

Added a PostgreSQL test fixture that:

sets POSTGRES_DB to financial_market_test_db→ initializes the database schema and tables→ runs warehouse integration tests against the isolated test database

Implemented and passed the following focused warehouse tests.

Exchange Dimension Idempotency

test_get_or_create_exchange_key_is_idempotent

Verifies:

two calls for the same exchange return the same exchange_keyexactly one dim_exchange row exists

Asset Dimension Idempotency

test_get_or_create_asset_key_is_idempotent

Verifies:

two calls for the same business key return the same asset_keyexactly one dim_asset row exists

Asset Currency Update

test_get_or_create_asset_key_updates_currency

Verifies:

the asset business key remains unchangedthe same asset_key is reusedcurrency is updated when a new value arrives

Date Dimension Idempotency

test_get_or_create_date_key_is_idempotent

Verifies:

2026-08-07 maps to date_key 20260807repeated calls return the same date_keyonly one date row existsyear, month and day_of_month are stored correctly

Fact Insert Test

test_load_daily_market_price_fact_inserts_record

Verifies:

one fact row is inserted for asset_key + date_keyopen, high, low, close and volume are stored correctly

Fact Idempotency Test

test_load_daily_market_price_fact_is_idempotent

Verifies:

loading the identical fact twice→ creates no duplicate row

exactly one fact row remains for the asset/date grain

Fact Correction Test

test_load_daily_market_price_fact_updates_corrected_record

Verifies:

same asset_key + date_key

changed close_price and volume→ updates the existing fact row

The corrected values are stored and exactly one fact row remains.

Warehouse Orchestration Test

test_load_market_price_warehouse_record_loads_complete_warehouse_record

Verifies that one call to:

load_market_price_warehouse_record(record)

successfully coordinates:

dim_exchangedim_assetdim_datefact_daily_market_price

A complete warehouse JOIN returns the expected:

symbolexchangefull_dateclose_pricevolume

All tests in:

tests/test_warehouse.py

passed.

Sprint 12 Verified Invariants

one exchange is represented once in dim_exchange

one asset business key is represented once in dim_asset

one calendar date is represented once in dim_date

one fact exists per asset per trading date

replaying identical warehouse data does not create duplicates

provider corrections update the existing fact row

dimension surrogate keys remain stable across repeated loading

the warehouse can be queried through its dimension/fact relationships

warehouse orchestration works through the production loading functions

integration tests run against the isolated PostgreSQL test database

Key Lessons

A warehouse fact table must have an explicit grain before implementation.

Dimensions describe business entities and reusable analytical context.

Fact tables store measurements at a defined grain.

Surrogate keys decouple warehouse relationships from source-system identifiers.

A natural or business key is still required to decide whether a dimension member already exists.

A deterministic YYYYMMDD integer is convenient as a date-dimension key.

Foreign-key creation order matters when initializing related warehouse tables.

Idempotency is required in both staging and warehouse layers.

ON CONFLICT can protect the fact-table grain while still allowing provider corrections.

Change detection should be based on business measures, not extraction metadata.

A focused integration test should verify both function behavior and the resulting PostgreSQL state.

An orchestration test is valuable because individually correct functions can still be connected incorrectly.

Files Updated in Sprint 12

src/database.pysrc/main.pytests/test_warehouse.pyDAILY_REPORT.md

Database Objects Added

market_data.dim_exchangemarket_data.dim_assetmarket_data.dim_datemarket_data.fact_daily_market_price

Current Project Status

Completed:

Sprint 1 — Feasibility, API Fundamentals, and Project DefinitionSprint 2 — Repository Setup and ConfigurationSprint 3 — API ClientSprint 4 — Raw Data LayerSprint 5 — Transformation and NormalizationSprint 6 — ValidationSprint 7 — PostgreSQL Fundamentals and Docker DatabaseSprint 8 — Staging Schema and Initial LoadSprint 9 — Pipeline Run History and StateSprint 10 — Incremental ExtractionSprint 11 — Incremental Upserts and Correction HandlingSprint 12 — Warehouse Modeling

Next:

Sprint 13 — Analytical SQL

Known Limitations After Sprint 12

Data loading, pipeline-state updates and pipeline-run completion still use separate PostgreSQL connections and transactions.

The pipeline currently processes only AAPL.

Multi-asset coordination has not yet been implemented.

The current correction strategy stores only the latest accepted database version; immutable raw JSON remains the detailed audit source.

Integration tests depend on the locally available financial_market_test_db PostgreSQL database rather than a disposable automatically provisioned test container.

The current schema evolution is handled directly in initialization code rather than through a dedicated migration framework.

Warehouse loading currently opens multiple database connections while processing dimensions and facts; transaction and performance redesign is intentionally deferred.

Next Session

Begin Sprint 13 — Analytical SQL.

Start by defining useful analytical questions against the completed warehouse before writing SQL.

Use the warehouse grain and relationships intentionally rather than querying staging by default.

Do not begin yet:

multi-asset coordinationfull transaction redesignconcurrency improvementsschedulingcloud deployment

unless Sprint 13 exposes a correctness requirement that makes one of them necessary.

Date

2026-08-09

Project

Project 3 — Financial Market Data Warehouse

Completed Today

Sprint 13 — Analytical SQL — COMPLETED

Sprint 13 Scope Decision

Closed Sprint 13 after five meaningful analytical features.

A sixth feature was intentionally not added because the sprint goal was to learn a focused set of meaningful analytical SQL concepts rather than create unnecessary helper functions or repetitive analytics.

Analytical Features Completed

get_return_since_date(...)

Business purpose:

calculate return from a requested historical date to the latest available trading observation.

Key behavior:

uses full asset identity: source_name + symbol + exchangevalidates requested start_date against the asset's available historyif start_date is not a trading day, uses the first trading observation on or after itreturns start date, start price, end date, end price and percentage returnrounds return percentage to two decimal placesmissing asset or invalid date range raises ValueError

get_moving_average_info(...)

Business purpose:

provide a latest-market snapshot showing current price relative to important historical moving averages.

Implemented moving averages:

MA20MA50MA100MA150MA200

Key SQL / behavior:

ROW_NUMBER() OVER (...)AVG(...) FILTER (...)COUNT(*)CASE WHENlatest trading observation is included in each moving averagemoving averages with insufficient history return Noneabove_ma_N is True only when current_price > ma_N

get_daily_price_change(...)

Business purpose:

compare the latest trading observation with the immediately preceding trading observation.

Learned and implemented:

LAG()window ORDER BYtrading observations versus calendar days

Returns:

latest_datelatest_priceprevious_dateprevious_closedaily_changedaily_change_pct

Key rule:

LAG operates over trading rows, so gaps in calendar dates do not break previous-observation logic.

A single observation is insufficient history and raises ValueError.

get_distance_from_all_time_high(...)

Business purpose:

show how far the latest close is from the asset's historical all-time-high close.

Learned and implemented:

MAX(close_price) OVER ()aggregate function as a window functionpreserving rows while attaching an aggregate result to each row

Returns:

latest_priceall_time_highdistance_from_athdistance_from_ath_pct

Business convention:

distance is signed0 means the latest price equals the ATHnegative means the latest price is below the ATH

get_rolling_volatility_info(...)

Business purpose:

measure the recent short-term volatility of an asset using the standard deviation of the latest daily returns.

Current return contract:

latest_datecurrent_pricevolatility_20

Implemented analytical flow:

base_data→ previous_price_data→ returns_data→ volatility_data→ latest row

base_data:

loads full_date and close_price for the selected asset.

previous_price_data:

uses LAG(close_price) OVER (ORDER BY full_date ASC) to attach previous_close.

returns_data:

calculates daily percentage return from close_price and previous_close.

volatility_data:

uses a rolling 20-row window:

ROWS BETWEEN 19 PRECEDING AND CURRENT ROW

calculates:

COUNT(daily_return) OVER (...)STDDEV_SAMP(daily_return) OVER (...)

Business rule:

20 daily returns require at least 21 price observations.

If the latest window contains fewer than 20 valid daily returns:

volatility_20 = None

Otherwise volatility_20 is rounded to two decimal places.

The metric remains daily volatility; annualized volatility was intentionally not added in this sprint.

Rolling Volatility Tests Added

Happy path:

21 price observationsclose prices 1 through 21produces exactly 20 daily returnslatest_date = 2025-01-22current_price = 21expected volatility_20 = 22.35

Insufficient-history path:

20 price observationsproduces only 19 daily returnslatest_date = 2025-01-21current_price = 20volatility_20 = None

Missing-asset path:

uses a non-existent exchange as part of the full asset identityexpects ValueError

Sprint 13 SQL Concepts Learned / Practiced

CTEsMINMAXAVGCOUNTORDER BYLIMITCASE WHENFILTERNULL to Python NoneBoolean comparisons in SQLROW_NUMBER()OVER()LAG()LAG offset/default conceptaggregate functions as window functionsMAX(...) OVER ()STDDEV_SAMP()window framesROWS BETWEEN ... PRECEDING AND CURRENT ROWrolling calculationsregular aggregate versus window aggregateORDER BY inside a window versus final query ORDER BYtrading rows versus calendar daysalias scopeGROUP BY row-reduction behaviorbuilding analytical SQL in stages with CTEsenrich rows first, select/filter the latest row afterwards

Sprint 13 Architecture / Business Decisions

All analytics use the complete asset identity:

source_name + symbol + exchange

Input normalization remains:

source_name.strip()symbol.strip().upper()exchange.strip().upper()

No refactor was performed on already completed analytical functions.

Repeated asset lookup logic was intentionally left as-is rather than introducing a premature abstraction.

Sprint 13 was deliberately stopped after five analytical features because the fifth feature introduced genuinely new SQL concepts and no sixth feature was required to satisfy the learning objective.

Current Project Status

Completed:

Sprint 1 — Feasibility, API Fundamentals, and Project DefinitionSprint 2 — Repository Setup and ConfigurationSprint 3 — API ClientSprint 4 — Raw Data LayerSprint 5 — Transformation and NormalizationSprint 6 — ValidationSprint 7 — PostgreSQL Fundamentals and Docker DatabaseSprint 8 — Staging Schema and Initial LoadSprint 9 — Pipeline Run History and StateSprint 10 — Incremental ExtractionSprint 11 — Incremental Upserts and Correction HandlingSprint 12 — Warehouse ModelingSprint 13 — Analytical SQL

Current pipeline / warehouse capability:

Twelve Data API→ raw JSON + metadata→ replay→ transformation to MarketPriceRecord→ validation→ PostgreSQL staging upsert→ warehouse dimensions→ warehouse fact upsert→ pipeline_state→ pipeline_run completion→ reusable analytical SQL over the warehouse

Next Session

Begin the reliability phase of the project:

Reliability, Retries, and Logging.

Primary learning / implementation topics:

transient versus permanent errorssafe retry policyexponential backoffrate-limit handlingstructured operational loggingfailure status recordingtransaction boundariesrun summariessecret-safe logs

The goal of the next phase is to move from:

"the pipeline works"

to:

"the pipeline fails visibly and handles expected operational failures deliberately."

Do not begin yet unless required by correctness:

multi-asset orchestrationconcurrencycloud deploymentlarge refactors of completed analytics

Documentation Note

PROJECT_STATE.md was intentionally not updated in this session. It should be synchronized separately after confirming the desired project-state summary.