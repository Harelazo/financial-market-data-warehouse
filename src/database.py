import psycopg
from src.transform import MarketPriceRecord
from datetime import datetime, timezone, date
from dataclasses import dataclass
from src.config import(
    get_postgres_settings
)
@dataclass(frozen=True)
class PipelineState:
    last_successful_date: date
    last_successful_run_id: int
    updated_at: datetime

def create_connection() -> psycopg.Connection:
    settings = get_postgres_settings()
    connection = psycopg.connect(
        host=settings.host,
        port=settings.port,
        dbname=settings.dbname,
        user=settings.user,
        password=settings.password,
    )
    return connection

def check_database_connection() -> bool:
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            row = cursor.fetchone()
        return row is not None and row[0] == 1



def initialize_database() -> None:
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("CREATE SCHEMA IF NOT EXISTS market_data")
            create_market_prices_table(cursor= cursor)  
            create_pipeline_run_table(cursor= cursor)  
            create_pipeline_state_table(cursor= cursor)


def create_market_prices_table(
    cursor: psycopg.Cursor,
) -> None:

    ddl_query = """
    CREATE TABLE IF NOT EXISTS market_data.daily_prices (
        price_id      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        source_name   TEXT NOT NULL,
        symbol        TEXT NOT NULL,
        interval      TEXT NOT NULL,
        currency      TEXT NOT NULL,
        exchange      TEXT NOT NULL,
        price_date    DATE NOT NULL,
        open_price    NUMERIC NOT NULL,
        high_price    NUMERIC NOT NULL,
        low_price     NUMERIC NOT NULL,
        close_price   NUMERIC NOT NULL,
        volume        BIGINT NOT NULL,
        captured_at   TIMESTAMPTZ NOT NULL,
        raw_file_path TEXT NOT NULL,
        CONSTRAINT uq_daily_prices_business_key UNIQUE (
            source_name,
            symbol,
            interval,
            price_date
        )
    );
    """
    cursor.execute(ddl_query)


def load_market_price_records(
    records: list[MarketPriceRecord],
) -> tuple[int, int]:
    if not records:
        return 0,0

    insert_query = """
        INSERT INTO market_data.daily_prices AS existing(
            source_name,
            symbol,
            interval,
            currency,
            exchange,
            price_date,
            open_price,
            high_price,
            low_price,
            close_price,
            volume,
            captured_at,
            raw_file_path
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s
        )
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
    """

    values = [
        (
            record.source_name,
            record.symbol,
            record.interval,
            record.currency,
            record.exchange,
            record.price_date,
            record.open_price,
            record.high_price,
            record.low_price,
            record.close_price,
            record.volume,
            record.captured_at,
            record.raw_file_path,
        )
        for record in records
    ]
    rows_inserted = 0
    rows_updated = 0

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.executemany(
                insert_query,
                values,
                returning=True,
            )

            for result_cursor in cursor.results():
                result = result_cursor.fetchone()

                if result is None:
                    continue

                was_inserted, was_updated = result

                if was_inserted:
                    rows_inserted += 1

                if was_updated:
                    rows_updated += 1

    return rows_inserted, rows_updated

def market_prices_exist() -> bool:
    select_query = """
        SELECT EXISTS (
            SELECT 1
            FROM market_data.daily_prices
        );
    """

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(select_query)
            row = cursor.fetchone()

    return row is not None and row[0]



def create_pipeline_run_table(cursor: psycopg.Cursor,) -> None:
    ddl_query = """
        CREATE TABLE IF NOT EXISTS market_data.pipeline_run (
        run_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        started_at TIMESTAMPTZ NOT NULL,
        finished_at TIMESTAMPTZ,
        status TEXT NOT NULL
            CHECK (status IN ('running', 'success', 'failed')),
        run_type TEXT NOT NULL,
        requested_assets TEXT[] NOT NULL,
        rows_extracted INTEGER NOT NULL DEFAULT 0
            CHECK (rows_extracted >= 0),
        rows_inserted INTEGER NOT NULL DEFAULT 0
            CHECK (rows_inserted >= 0),
        rows_updated INTEGER NOT NULL DEFAULT 0
            CHECK (rows_updated >= 0),
        rows_rejected INTEGER NOT NULL DEFAULT 0
            CHECK (rows_rejected >= 0),
        error_message TEXT
);
    """
    cursor.execute(ddl_query)
    alter_query = """
        ALTER TABLE market_data.pipeline_run
        ADD COLUMN IF NOT EXISTS rows_updated
            INTEGER NOT NULL DEFAULT 0;
    """

    cursor.execute(alter_query)


def start_pipeline_run(
    run_type: str,
    requested_assets: tuple[str, ...],
    started_at: datetime,
) -> int:
    insert_query = """
        INSERT INTO market_data.pipeline_run (
            started_at,
            status,
            run_type,
            requested_assets
        )
        VALUES (%s, %s, %s, %s)
        RETURNING run_id;
    """

    values = (
        started_at,
        "running",
        run_type,
        list(requested_assets),
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                insert_query,
                values,
            )
            row = cursor.fetchone()

            if row is None:
                raise RuntimeError(
                    "pipeline run insert did not return a run ID"
                )

            return row[0]



def mark_pipeline_run_success(run_id: int,finished_at: datetime, rows_extracted: int, rows_inserted: int, rows_updated: int,rows_rejected: int,) -> None:

    update_query = """
            UPDATE market_data.pipeline_run
            SET
                finished_at = %s,
                status = %s,
                rows_extracted = %s,
                rows_inserted = %s,
                rows_updated = %s,
                rows_rejected = %s,
                error_message = NULL
            WHERE run_id = %s;
    """

    values = (
        finished_at,
        "success",
        rows_extracted,
        rows_inserted,
        rows_updated,
        rows_rejected,
        run_id,
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(update_query,values)
            if cursor.rowcount != 1:
                raise RuntimeError(f"Pipeline run {run_id} was not found")

def mark_pipeline_run_failed(run_id: int,finished_at: datetime,error_message: str,rows_extracted: int,rows_inserted: int,rows_updated: int,rows_rejected: int,) -> None:

    update_query = """
            UPDATE market_data.pipeline_run
            SET
                finished_at = %s,
                status = %s,
                rows_extracted = %s,
                rows_inserted = %s,
                rows_updated = %s,
                rows_rejected = %s,
                error_message = %s
            WHERE run_id = %s;
    """

    values = (
        finished_at,
        "failed",
        rows_extracted,
        rows_inserted,
        rows_updated,
        rows_rejected,
        error_message,
        run_id,
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(update_query,values)
            if cursor.rowcount != 1:
                raise RuntimeError(f"Pipeline run {run_id} was not found")



def create_pipeline_state_table(cursor: psycopg.Cursor,) -> None:
    ddl_query = """
        CREATE TABLE IF NOT EXISTS market_data.pipeline_state (
            source_name TEXT NOT NULL,
            symbol TEXT NOT NULL,
            interval TEXT NOT NULL,
            last_successful_date DATE NOT NULL,
            last_successful_run_id BIGINT NOT NULL,
            updated_at TIMESTAMPTZ NOT NULL,

            PRIMARY KEY (
                source_name,
                symbol,
                interval
            ),

            CONSTRAINT fk_pipeline_state_run
                FOREIGN KEY (last_successful_run_id)
                REFERENCES market_data.pipeline_run(run_id)
);
    """
    cursor.execute(ddl_query)


def get_pipeline_state(source_name: str,symbol: str,interval: str,) -> PipelineState | None:

    query = """
            SELECT
                last_successful_date,
                last_successful_run_id,
                updated_at
            FROM market_data.pipeline_state
            WHERE source_name = %s
            AND symbol = %s
            AND interval = %s;
    """

    values = (
            source_name,
            symbol,
            interval
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query,values)
            row = cursor.fetchone()
    
    if row is None:
        return None
    else:
        return PipelineState(
            last_successful_date=row[0],
            last_successful_run_id=row[1],
            updated_at=row[2],
        )



def insert_pipeline_state(source_name: str,symbol: str,interval: str,last_successful_date: date,last_successful_run_id: int,updated_at: datetime,) -> None:

    query = """
            INSERT INTO market_data.pipeline_state (
                source_name,
                symbol,
                interval,
                last_successful_date,
                last_successful_run_id,
                updated_at
            )
            VALUES (
                %s, %s, %s, %s, %s, %s
            );
    """

    values = (
        source_name,
        symbol,
        interval,
        last_successful_date,
        last_successful_run_id,
        updated_at,
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query,values)

def update_pipeline_state(source_name: str,symbol: str,interval: str,last_successful_date: date,last_successful_run_id: int,updated_at: datetime,) -> None:
    update_query = """
            UPDATE market_data.pipeline_state
            SET
                last_successful_date = %s,
                last_successful_run_id = %s,
                updated_at = %s
            WHERE source_name = %s
            AND symbol = %s
            AND interval = %s
            AND last_successful_date <= %s;
    """

    values = (  
        last_successful_date,
        last_successful_run_id,
        updated_at,
        source_name,
        symbol,
        interval,
        last_successful_date
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(update_query,values)
            if cursor.rowcount != 1:
                raise RuntimeError(
                    "Pipeline state was not updated because it was missing "
                    "or the new checkpoint would move backwards: "
                    f"{source_name}/{symbol}/{interval}"
                    )

def save_pipeline_state(source_name: str,symbol: str,interval: str,last_successful_date: date,last_successful_run_id: int,updated_at: datetime,) -> None:
    
    current_state = get_pipeline_state(source_name= source_name,symbol=symbol,interval=interval,)
    if current_state is None:
        insert_pipeline_state(
            source_name = source_name,
            symbol= symbol,
            interval= interval, 
            last_successful_date= last_successful_date,
            last_successful_run_id= last_successful_run_id,
            updated_at= updated_at,
        )
    else:
        update_pipeline_state(
            source_name = source_name,
            symbol= symbol,
            interval= interval,
            last_successful_date= last_successful_date,
            last_successful_run_id= last_successful_run_id,
            updated_at= updated_at,
        )



def get_latest_market_price_date(source_name: str,symbol: str,interval: str,) -> date | None:

    select_query = """
            SELECT MAX(price_date)
            FROM market_data.daily_prices
            WHERE source_name = %s
            AND symbol = %s
            AND interval = %s;
    """
    values = (  
        source_name,
        symbol,
        interval,
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(select_query, values)
            row = cursor.fetchone()

    
    if row is None or row[0] is None:
        return None

    return row[0]



    