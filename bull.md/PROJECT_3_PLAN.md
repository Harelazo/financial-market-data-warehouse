PROJECT_3_PLAN.md
Project Name

Financial Market Data Warehouse

Possible repository name:

financial-market-data-warehouse
Project Status
PLANNED — NOT STARTED

Project 2 is complete.

Project 3 should introduce new Data Engineering concepts rather than repeat the previous CSV → Pandas → SQLite reporting architecture.

Project Purpose

Build a production-style Data Engineering pipeline that retrieves real financial-market data from an external API, preserves the raw responses, transforms and validates the data, loads it incrementally into PostgreSQL, and builds an analytical warehouse for historical market analysis.

The project should demonstrate:

External API ingestion
→ Raw data preservation
→ Data normalization
→ PostgreSQL
→ Incremental loading
→ Upserts
→ Deduplication
→ Pipeline state tracking
→ Data warehouse modeling
→ Analytical SQL
→ Automated testing
→ Docker
→ Scheduled execution
→ Professional documentation

The main goal is both:

learn transferable Data Engineering concepts
and
build a strong portfolio project for technical recruiters
Business Problem

Financial data providers continuously publish new market observations.

A useful data platform must answer:

How do we load several years of historical data initially?
How do we retrieve only new observations on later runs?
How do we prevent duplicate price rows?
How do we update an existing observation when the provider corrects it?
How do we preserve the original API response for auditing and reprocessing?
How do we model the data for efficient analytics?
How do we recover safely from network or database failures?
How do we make repeated pipeline execution idempotent?
How do we track successful and failed pipeline runs?
Planned Data Source

Primary source:

Twelve Data API

Primary endpoint:

/time_series

Initial interval:

1day

Expected observation fields:

datetime
open
high
low
close
volume

Expected metadata:

symbol
exchange
currency
exchange timezone
instrument type
MIC code, when available

The API key must never be written directly into source code or committed to Git.

It will be loaded from an environment variable.

Mandatory Feasibility Gate

Before building the full project, perform a small real-world API verification.

The project proceeds with Twelve Data only if the free account successfully provides:

daily historical OHLCV data
for the selected US stocks or ETFs
for a useful historical period
without requiring payment

Sprint 1 must verify:

The API key works.
/time_series is available on the free account.
Selected symbols are available.
Historical daily data is available.
The returned fields match our planned model.
The real account credit limits are visible and sufficient.
The provider’s usage terms permit this personal portfolio use.
Repeated development requests can remain safely inside the free allowance.

Do not rely only on remembered or previously quoted limits.

Record the actual limits shown in the user’s account at project start.

If Twelve Data does not pass this gate, stop before designing provider-specific code and compare alternative sources.

Initial Asset Scope

Start with a small but meaningful configurable set.

Proposed initial assets:

AAPL
MSFT
NVDA
AMZN
GOOGL
META
JPM
SPY
QQQ

This list is provisional.

The final list will be chosen after verifying symbol access and free-plan capacity.

The application must not hard-code business logic for these exact symbols.

Symbols should eventually be configurable through:

configuration file
or
environment variable
Historical Scope

Initial target:

approximately five years of daily observations

This should provide roughly:

1,200–1,300 trading observations per asset

The exact start date will be selected after the feasibility test.

The project will use daily data rather than minute-level data because daily data is:

large enough for meaningful engineering work
easier to obtain within free limits
suitable for incremental daily loading
easier to analyze and test
less likely to turn the project into a market-streaming system
Out of Scope

The first completed version will not attempt to provide:

live trading
investment recommendations
automated buying or selling
high-frequency data
real-time WebSocket streaming
machine-learning price prediction
financial-advice features
Spark
Kafka
Kubernetes
paid cloud infrastructure

These exclusions keep the project focused on Data Engineering.

High-Level Architecture
Twelve Data API
        ↓
API Client
        ↓
Raw JSON Storage
        ↓
Parsing and Normalization
        ↓
Data Validation
        ↓
PostgreSQL Staging Layer
        ↓
Incremental Upsert Logic
        ↓
Analytical Warehouse
        ↓
SQL Analytics
        ↓
Reports / Charts / Portfolio Outputs

Supporting concerns:

Configuration
Logging
Retries
Pipeline state
Run history
Automated tests
Docker
Scheduling
Proposed Repository Structure

The exact structure may change after the first architecture review.

financial_market_data_warehouse/
├── config/
│   └── assets.example.yaml
│
├── data/
│   └── raw/
│       └── .gitkeep
│
├── sql/
│   ├── schema/
│   ├── staging/
│   ├── warehouse/
│   └── analytics/
│
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── api_client.py
│   ├── raw_storage.py
│   ├── transform.py
│   ├── validate.py
│   ├── database.py
│   ├── staging.py
│   ├── incremental.py
│   ├── warehouse.py
│   ├── analytics.py
│   ├── reports.py
│   └── logging_config.py
│
├── tests/
│   ├── conftest.py
│   ├── fixtures/
│   ├── test_api_client.py
│   ├── test_transform.py
│   ├── test_validate.py
│   ├── test_incremental.py
│   ├── test_database.py
│   └── test_pipeline.py
│
├── reports/
│
├── .env.example
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── README.md
└── pyproject.toml

Do not create all modules automatically at the beginning.

Files should be added only when their responsibility becomes necessary.

Data Layers
1. Source Layer

External data returned by Twelve Data.

The pipeline does not control its schema, availability, ordering, or data types.

2. Raw Layer

Store the original successful API response before transformation.

Possible path structure:

data/raw/
└── twelve_data/
    └── time_series/
        └── YYYY/
            └── MM/
                └── DD/
                    └── AAPL_<run_id>.json

Raw storage provides:

reproducibility
debugging
auditability
replay without another API call
protection against transformation bugs
visibility into source-schema changes

Raw files containing real market observations may remain local by default.

A small sanitized sample response may be committed under test fixtures.

3. Staging Layer

Staging tables represent normalized source data close to its original meaning.

Provisional staging tables:

stg_assets
stg_daily_prices

Possible stg_daily_prices fields:

symbol
price_date
open_price
high_price
low_price
close_price
volume
currency
exchange
source_name
source_loaded_at
raw_file_path

The staging layer should make source data queryable without yet imposing the final warehouse model.

4. Warehouse Layer

Provisional star schema:

dim_asset
dim_exchange
dim_date
fact_daily_market_price

Supporting operational tables:

pipeline_run
pipeline_state

The exact schema will be finalized only after learning:

grain
natural keys
surrogate keys
dimensions
facts
historical attributes
idempotency requirements
Preliminary Table Design
dim_asset

Provisional grain:

one row per tracked financial instrument

Possible columns:

asset_key
symbol
asset_name
asset_type
currency
exchange_key
source_name
is_active
created_at
updated_at

asset_key will likely be a warehouse surrogate key.

symbol is a source/business key and may not always be globally unique without exchange context.

dim_exchange

Provisional grain:

one row per exchange

Possible columns:

exchange_key
exchange_name
mic_code
timezone
country
created_at
updated_at
dim_date

Provisional grain:

one row per calendar date

Possible columns:

date_key
full_date
year
quarter
month
month_name
week_of_year
day_of_month
day_of_week
day_name
is_weekend

Whether market-specific trading-day fields belong here will be decided during modeling.

fact_daily_market_price

Required grain:

one row per asset per trading date

Possible columns:

asset_key
date_key
open_price
high_price
low_price
close_price
volume
daily_return
price_range
source_loaded_at

Candidate uniqueness rule:

UNIQUE(asset_key, date_key)

Derived measures such as daily_return may be:

stored during transformation
calculated in SQL views
calculated only in analytical queries

This decision must be taught and reviewed before implementation.

pipeline_run

Provisional grain:

one row per pipeline execution

Possible columns:

run_id
started_at
finished_at
status
run_type
requested_assets
rows_extracted
rows_inserted
rows_updated
rows_rejected
error_message

Possible statuses:

running
success
failed
partial
pipeline_state

Provisional grain:

one row per data source and asset

Possible columns:

source_name
symbol
interval
last_successful_date
last_successful_run_id
updated_at

Its purpose is to support incremental extraction.

Do not rely only on a local file to track the latest processed date.

The database should be the main state source.

Full Load Behavior

The first successful run should:

read configured assets
→ request historical daily data
→ preserve raw responses
→ validate source structure
→ normalize values
→ load staging data
→ populate dimensions
→ populate fact data
→ record pipeline run
→ update pipeline state

The initial load should be repeatable without creating duplicates.

Incremental Load Behavior

Later runs should:

read the last successfully processed date per asset
→ calculate the next required date
→ request only the missing date range
→ preserve the raw response
→ normalize and validate new observations
→ upsert staging rows
→ upsert warehouse rows
→ update state only after successful processing

Important behavior:

running the same extraction twice
→ no duplicate fact rows

The load must be idempotent.

Upsert Strategy

PostgreSQL will likely use:

INSERT ... ON CONFLICT ... DO UPDATE

The natural conflict key will likely be:

symbol + price_date

in staging, and:

asset_key + date_key

in the warehouse fact table.

The exact SQL must not be written until the user has learned:

unique constraints
conflict targets
excluded rows
insert versus update behavior
idempotency
transaction boundaries
Deduplication Strategy

Duplicates may occur because of:

repeated API responses
overlapping requested date ranges
retries
replaying raw files
corrected provider records
implementation mistakes

Deduplication should not rely only on Pandas drop_duplicates().

Protection should exist at multiple levels:

source-range planning
+ transformation validation
+ database unique constraints
+ PostgreSQL upsert
+ automated tests
Transaction Strategy

A successful run should avoid leaving inconsistent partial state.

Potential transaction boundary:

staging upsert
→ dimension upsert
→ fact upsert
→ pipeline-state update

These operations should ideally commit together for one asset or one logical batch.

Raw-file writing occurs outside PostgreSQL and therefore requires separate failure reasoning.

Transaction design will be taught before implementation.

Data Validation

Planned validation categories:

Response-level validation
HTTP request succeeded
response is valid JSON
API status is successful
metadata exists
values collection exists
requested symbol matches returned symbol
expected interval is returned
Schema validation
required keys exist
unexpected structural changes are detected
dates can be parsed
numeric values can be converted
empty responses are handled deliberately
Market-data validation
high_price >= low_price
prices are non-negative
volume is non-negative when present
date is not duplicated for the same asset
date is not unexpectedly in the future
required OHLC values are present
open, high, low, and close are internally plausible

Do not silently delete invalid records.

Rejected data should be visible through logs, reports, or a rejection structure.

API Client Responsibilities

api_client.py should eventually handle:

base URL
API key
query parameters
request timeout
HTTP status handling
provider-level error responses
rate-limit responses
retries for temporary failures
response parsing
provider-specific exceptions

It should not:

write directly to PostgreSQL
create analytical reports
calculate financial metrics
contain warehouse logic
Configuration

Secrets:

TWELVE_DATA_API_KEY
POSTGRES_USER
POSTGRES_PASSWORD
POSTGRES_DB
POSTGRES_HOST
POSTGRES_PORT

Non-secret settings may include:

asset symbols
historical start date
interval
raw-data folder
request timeout
retry count
logging level

Required files:

.env
→ local only, never committed

.env.example
→ committed with placeholder values

The project must fail with a clear message when required configuration is missing.

PostgreSQL

Project 3 should use PostgreSQL rather than SQLite.

Main learning goals:

PostgreSQL connection management
SQL data types
schemas
constraints
transactions
indexes
ON CONFLICT
analytical SQL
database lifecycle through Docker Compose

Possible database schemas:

staging
warehouse
analytics
operations

Do not introduce separate schemas until their value and syntax have been taught.

Docker

Docker should be introduced after the non-containerized pipeline logic is understood.

Planned services:

pipeline application
PostgreSQL database

Possible later addition:

scheduler or orchestration service

Docker goals:

reproducible environment
consistent PostgreSQL setup
simpler onboarding
isolated services
portfolio-quality execution

Docker should not become the focus before the pipeline works locally.

Scheduling

Initial scheduling options, in preferred order:

A simple scheduled command or lightweight scheduler.
GitHub Actions only if secrets and database availability make sense.
Airflow only if the core project is complete and there is enough learning value.

Airflow is optional, not a mandatory requirement for the first completed version.

A working, tested incremental pipeline is more important than adding an orchestration tool superficially.

Analytical Requirements

The warehouse should support meaningful SQL analysis.

Planned analytics:

Price performance
daily return
monthly return
cumulative return
best and worst trading days
highest and lowest closing price
Trend analytics
7-day moving average
30-day moving average
price compared with moving average
rolling volume average
Risk and volatility
daily price range
rolling volatility
largest single-day moves
drawdown from historical peak
Asset comparison
return by asset
volatility by asset
trading volume by asset
monthly performance ranking
correlation, only if appropriate and taught carefully

Prefer computing analytics through SQL and SQL views when that supports the warehouse-learning goal.

Pandas should not automatically be used for every calculation.

Portfolio Outputs

The final repository should make the project understandable without requiring a recruiter to run it.

Planned visible outputs:

architecture diagram
database schema diagram
sample raw response
example staging data
example warehouse query results
selected charts
incremental-run summary
test-suite summary
Docker run instructions
README with engineering decisions
limitations and future improvements

A small sample dataset or generated report may be committed.

Secrets, large raw histories, database volumes, and .env files must not be committed.

Testing Strategy

The project should combine:

unit tests
small integration tests
database integration tests
pipeline coordinator tests
API tests
mock HTTP calls
successful response
timeout
rate-limit response
malformed JSON
provider error payload
empty values list
unexpected response structure

Tests must not consume real API credits by default.

A separate manually triggered smoke test may call the real API.

Transformation tests
strings convert to numeric types
dates parse correctly
invalid values are detected
metadata maps correctly
rows preserve the correct symbol
source order does not affect results
Validation tests
invalid OHLC relationship is flagged
negative prices are rejected
negative volume is rejected
duplicate asset-date observations are detected
missing required fields are detected
Database tests
required tables and constraints exist
dimensions load correctly
facts reference valid dimensions
unique constraints prevent duplicates
upserts insert new rows
upserts update corrected rows
transactions roll back when required

Use an isolated PostgreSQL test database or test container when the architecture reaches that stage.

Tests must never modify the development database unintentionally.

Incremental-load tests

Critical scenarios:

empty database
→ historical full load
database already contains older dates
→ only newer dates requested
overlapping API response
→ no duplicate rows
same run executed twice
→ final database remains unchanged
provider corrects an existing date
→ existing row updated
load fails before completion
→ pipeline state not advanced incorrectly
Coordinator tests

Verify:

stages run in correct order
later stages stop after critical failure
successful runs update pipeline history
failed runs record failure
state advances only on success
one asset’s failure follows the chosen partial-failure policy

The partial-failure policy must be intentionally designed.

Logging and Observability

Logs should include:

run ID
asset symbol
pipeline stage
requested date range
rows received
rows accepted
rows inserted
rows updated
rows rejected
retry attempts
completion status

Use structured, parameterized logging.

Do not log:

API keys
database passwords
full secret-bearing URLs

Possible final run summary:

Run ID: ...
Assets requested: 9
Assets successful: 9
Rows extracted: ...
Rows inserted: ...
Rows updated: ...
Rows rejected: ...
Status: success
Error Handling

Expected categories:

missing configuration
network timeout
connection failure
HTTP client error
API rate limit
provider error response
malformed response
validation failure
raw-file write failure
PostgreSQL connection failure
SQL constraint violation
transaction failure

Retry only failures that may reasonably succeed later.

Do not retry:

invalid API key
invalid symbol
deterministic schema-validation errors
invalid configuration

Retry may be appropriate for:

timeout
temporary server error
rate limiting after a suitable delay
transient connection errors
Definition of Done

The project is complete only when:

real API data is ingested successfully
raw responses are preserved
PostgreSQL runs reproducibly
initial historical load works
incremental loading works
repeated execution creates no duplicates
corrected rows can be updated
pipeline state is accurate
star schema is populated
analytics return correct results
automated tests cover critical behavior
secrets are excluded from Git
Docker setup works
README explains setup and architecture
selected portfolio outputs are visible
full pipeline can be demonstrated from a clean setup
Sprint Plan
Sprint 1 — Feasibility, API Fundamentals, and Project Definition

Learn:

HTTP request and response basics
API endpoint
query parameters
API key
status codes
JSON response structure
rate limits and credits
provider error responses

Implement:

create Twelve Data account
inspect actual free-plan limits
create local .env
make one controlled request
inspect real AAPL daily response
verify historical access
verify required symbols
record provider constraints

Deliverable:

documented proof that the selected data source is sufficient

Gate:

Do not proceed if the free source is unsuitable.
Sprint 2 — Repository Setup and Configuration

Learn:

configuration versus code
environment variables
secrets management
.env and .env.example
configuration validation

Implement:

repository structure
virtual environment
dependency file
configuration module
safe API-key loading
initial .gitignore
basic application entry point

Deliverable:

project starts safely and validates required configuration
Sprint 3 — API Client

Learn:

requests
timeout
response status
JSON decoding
custom exceptions
dependency boundaries

Implement:

reusable Twelve Data client
time-series request
controlled parameters
API and HTTP error handling

Deliverable:

Python function returns a validated raw response object
Sprint 4 — Raw Data Layer

Learn:

raw-zone purpose
immutable source preservation
file paths
serialization
audit metadata
replayability

Implement:

save successful JSON response
timestamped or run-based path
raw metadata
load raw response for replay

Deliverable:

API responses can be preserved and reprocessed without another request
Sprint 5 — Transformation and Normalization

Learn:

nested JSON
normalization
source metadata versus observations
numeric conversion
date conversion
data contracts

Implement:

parse metadata
normalize values
convert numeric fields
convert dates
produce typed records or DataFrames

Deliverable:

raw API response becomes clean normalized market-price data
Sprint 6 — Validation

Learn:

structural validation
domain validation
rejection strategy
fail-fast versus partial acceptance

Implement:

required-field validation
OHLC relationship checks
duplicate checks
date checks
numeric checks
validation report

Deliverable:

invalid source observations are detected explicitly
Sprint 7 — PostgreSQL Fundamentals and Docker Database

Learn:

PostgreSQL versus SQLite
database server
client connection
Docker image
container
port
volume
Docker Compose
PostgreSQL data types

Implement:

PostgreSQL service
connection module
health check
basic schema initialization

Deliverable:

local PostgreSQL runs reproducibly through Docker Compose
Sprint 8 — Staging Schema and Initial Load

Learn:

staging layer
database schemas
primary keys
unique constraints
parameterized SQL
batch inserts

Implement:

staging tables
initial full historical load
source metadata storage
database-level uniqueness

Deliverable:

historical daily data is stored in PostgreSQL staging
Sprint 9 — Pipeline Run History and State

Learn:

pipeline state
watermarks
control tables
success semantics
run metadata

Implement:

pipeline_run
pipeline_state
start/success/failure recording
last successful date per asset

Deliverable:

the pipeline knows what was processed and records every execution
Sprint 10 — Incremental Extraction

Learn:

full versus incremental load
watermark calculation
inclusive and exclusive date boundaries
overlap windows
late or corrected data

Implement:

determine next extraction date
request only needed ranges
handle assets with different states
safe overlap policy

Deliverable:

later runs retrieve only relevant new or overlapping observations
Sprint 11 — Upserts, Deduplication, and Idempotency

Learn:

PostgreSQL unique constraints
ON CONFLICT
conflict target
EXCLUDED
insert versus update
idempotent pipelines

Implement:

staging upsert
correction handling
duplicate prevention
repeated-run verification

Deliverable:

running the same data twice does not create duplicates
Sprint 12 — Warehouse Modeling

Learn:

OLTP versus OLAP
fact tables
dimension tables
grain
natural keys
surrogate keys
star schema
date dimension

Implement:

finalize warehouse model
create dimensions
create fact table
document grain and relationships

Deliverable:

documented and initialized analytical star schema
Sprint 13 — Warehouse Loading

Learn:

dimension lookups
surrogate-key resolution
fact loading
warehouse upserts
transactional loading

Implement:

load asset dimension
load exchange dimension
generate date dimension
load daily-price fact
preserve referential integrity

Deliverable:

staging data populates the warehouse correctly and repeatedly
Sprint 14 — Analytical SQL

Learn:

window functions
LAG
moving averages
rolling calculations
common table expressions
date aggregation
ranking

Implement selected analytics:

daily returns
monthly returns
moving averages
volatility
best and worst days
asset comparison
drawdown or similar advanced metric

Deliverable:

warehouse supports meaningful financial time-series analytics
Sprint 15 — Reliability, Retries, and Logging

Learn:

transient versus permanent errors
retry policy
exponential backoff
transaction boundaries
structured operational logging

Implement:

safe retries
rate-limit handling
run summaries
secret-safe logging
failure status recording

Deliverable:

pipeline failures are visible, classified, and handled deliberately
Sprint 16 — Automated Testing

Learn and implement:

mocked API tests
transformation tests
validation tests
PostgreSQL integration tests
upsert tests
incremental-load tests
transaction tests
coordinator tests

Deliverable:

critical pipeline behavior is protected without consuming live API credits
Sprint 17 — Containerized Application

Learn:

Dockerfile
application image
service dependencies
environment injection
container networking
startup order

Implement:

pipeline application container
PostgreSQL container
Docker Compose workflow
clean setup instructions

Deliverable:

database and pipeline run reproducibly through containers
Sprint 18 — Scheduling

Choose the simplest meaningful solution.

Learn:

scheduled execution
daily cadence
retries at orchestration level
operational timing
market-day considerations

Implement:

scheduled daily pipeline
manual override
visible scheduled-run logs

Airflow remains optional.

Deliverable:

pipeline can execute automatically on a defined schedule
Sprint 19 — Reports and Portfolio Outputs

Implement:

selected analytical exports
useful charts
pipeline-run summary
architecture diagram
schema diagram
example warehouse outputs

Avoid turning this into another large Pandas-reporting sprint.

Deliverable:

reviewers can see the project’s results without running every component
Sprint 20 — Documentation and Portfolio Polish

Review:

README
setup instructions
.env.example
Docker commands
architecture
schema
incremental strategy
upsert strategy
testing strategy
outputs
limitations
future work
repository cleanliness
full clean-environment verification

Deliverable:

professional portfolio repository
Learning Rules

The same teaching workflow remains mandatory.

Before every new concept:

Explain what it means.
Explain why it exists.
Explain where it fits in the architecture.
Teach the exact syntax.
Show a small unrelated example.
Explain common mistakes.
Give one focused project task.
The user writes the implementation.
Review only important issues.
Continue at a good pace.

Do not:

provide full project files unless explicitly requested
write code that almost completes the assigned task
rush into implementation before teaching
add tools only because they look impressive
repeat Project 2 concepts unnecessarily
hide business logic inside fixtures or helpers
change architecture without explaining the reason

Default language for Project 3 sessions:

Hebrew

Code, identifiers, commands, database names, and technical syntax remain in English.

Architecture Principles
Keep source-specific API logic separate from general pipeline logic.
Preserve raw data before transformation.
Make repeated runs safe.
Use PostgreSQL constraints as part of data integrity.
Do not use Pandas where SQL is the better learning or production choice.
Track pipeline runs and state explicitly.
Advance the watermark only after success.
Keep secrets outside Git.
Test important contracts, not every implementation detail.
Introduce tools gradually.
Prefer a smaller complete system over a large superficial system.
Important Open Decisions

These must be decided during the relevant sprint, not guessed now:

final asset list
exact historical start date
free-account request budget
raw file naming strategy
DataFrame versus typed-record transformation contract
staging schema names
exact warehouse columns
stored versus query-time derived metrics
transaction granularity
overlap window for incremental loads
partial failure policy across multiple assets
scheduling solution
whether Airflow adds enough learning value
which outputs should be committed
Next Session

Begin Project 3 with:

Sprint 1 — Feasibility, API Fundamentals, and Project Definition

First session order:

1. Review this project plan
2. Confirm the project scope
3. Create a Twelve Data account
4. Inspect the actual free-plan dashboard
5. Learn API, HTTP, endpoint, parameters, JSON, and credits
6. Create and protect the API key
7. Send one small manual request
8. Inspect the real response
9. Verify historical access and selected symbols
10. Decide whether Twelve Data passes the feasibility gate

Do not create the full repository architecture before the provider passes the feasibility gate.