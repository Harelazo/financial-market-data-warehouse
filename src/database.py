import psycopg
from src.transform import MarketPriceRecord
from src.config import(
    get_postgres_settings
)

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
) -> None:
    if not records:
        return

    insert_query = """
        INSERT INTO market_data.daily_prices (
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

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.executemany(
                insert_query,
                values,
            )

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


