#     pytest tests/test_warehouse.py -v

from decimal import Decimal
from datetime import date, datetime, timezone
import pytest
from src.database import(
    create_connection,
    initialize_database,
    get_or_create_exchange_key,
    get_or_create_asset_key,
    get_or_create_date_key,
    load_daily_market_price_fact,
    load_market_price_dimensions,
    load_market_price_warehouse_record
)
from src.transform import(
    MarketPriceRecord
)

@pytest.fixture
def test_database(monkeypatch):
    monkeypatch.setenv(
        "POSTGRES_DB",
        "financial_market_test_db",
    )
    initialize_database()

def test_get_or_create_exchange_key_is_idempotent(
    test_database,
) -> None:
    first_key = get_or_create_exchange_key("TEST_EXCHANGE")
    second_key = get_or_create_exchange_key("TEST_EXCHANGE")
    assert first_key == second_key

    query = """
        SELECT COUNT(*)
        FROM market_data.dim_exchange
        WHERE exchange_name = %s;
        """

    values = (
            "TEST_EXCHANGE",
        )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            row = cursor.fetchone()

    assert row is not None
    assert row[0] == 1


def test_get_or_create_asset_key_is_idempotent(
    test_database,
) -> None:

    exchange_key = get_or_create_exchange_key("TEST_EXCHANGE")

    first_asset_key = get_or_create_asset_key(
            source_name = "test_source",
            symbol = "TEST",
            currency ="USD",
            exchange_key =  exchange_key
    )
    second_asset_key = get_or_create_asset_key(
            source_name = "test_source",
            symbol = "TEST",
            currency ="USD",
            exchange_key =  exchange_key
    )
    assert first_asset_key == second_asset_key

    query = """
        SELECT COUNT(*)
        FROM market_data.dim_asset
        WHERE source_name = %s
            AND symbol = %s
            AND exchange_key = %s;
    """

    values = (
            "test_source",
            "TEST",
            exchange_key,
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            row = cursor.fetchone()

    assert row is not None
    assert row[0] == 1





def test_get_or_create_asset_key_updates_currency(
    test_database,
) -> None:

    exchange_key = get_or_create_exchange_key("TEST_EXCHANGE")

    first_asset_key = get_or_create_asset_key(
            source_name = "test_source",
            symbol = "TEST",
            currency ="USD",
            exchange_key =  exchange_key
    )
    second_asset_key = get_or_create_asset_key(
            source_name = "test_source",
            symbol = "TEST",
            currency ="EUR",
            exchange_key =  exchange_key
    )
    assert first_asset_key == second_asset_key

    query = """
        SELECT currency
        FROM market_data.dim_asset
        WHERE source_name = %s
            AND symbol = %s
            AND exchange_key = %s;
    """

    values = (
            "test_source",
            "TEST",
            exchange_key,
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            row = cursor.fetchone()

    assert row is not None
    assert row[0] == "EUR"


def test_get_or_create_date_key_is_idempotent(
    test_database,
) -> None:

    test_date = date(2026, 8, 7)

    first_date_key = get_or_create_date_key(test_date)
    second_date_key = get_or_create_date_key(test_date)

    assert first_date_key == second_date_key == 20260807

    query = """
        SELECT date_key, year, month, day_of_month 
            FROM market_data.dim_date 
            WHERE full_date = %s;
    """

    values = (
        test_date,
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            rows = cursor.fetchall()

    assert len(rows) == 1
    date_key, year, month, day_of_month = rows[0]
    assert year == 2026
    assert month == 8
    assert day_of_month == 7
    assert date_key == 20260807


def test_load_daily_market_price_fact_inserts_record(
    test_database,
) -> None:

    record =  MarketPriceRecord (
        source_name = "test_source",
        symbol = "TEST",
        interval = "1day",
        currency = "USD", 
        exchange  = "TEST_EXCHANGE",
        price_date = date(2026, 8, 7),
        open_price=Decimal("100.00"),
        high_price=Decimal("110.00"),
        low_price=Decimal("95.00"),
        close_price=Decimal("105.00"),
        volume=1000,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )

    asset_key, date_key = load_market_price_dimensions(record)
    load_daily_market_price_fact(
        record=record,
        asset_key=asset_key,
        date_key=date_key,
    )


    query = """
        SELECT
            open_price,
            high_price,
            low_price,
            close_price,
            volume
        FROM market_data.fact_daily_market_price
        WHERE asset_key = %s
            AND date_key = %s;
    """

    values = (
        asset_key,
        date_key,
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            rows = cursor.fetchall()

    assert len(rows) == 1
    open_price, high_price, low_price, close_price,volume  = rows[0]
    assert open_price == Decimal("100.00")
    assert high_price == Decimal("110.00")
    assert low_price == Decimal("95.00")
    assert close_price == Decimal("105.00")
    assert volume == 1000


def test_load_daily_market_price_fact_is_idempotent(
    test_database,
) -> None:

    record =  MarketPriceRecord (
        source_name = "test_source",
        symbol = "TEST",
        interval = "1day",
        currency = "USD", 
        exchange  = "TEST_EXCHANGE",
        price_date = date(2026, 8, 7),
        open_price=Decimal("100.00"),
        high_price=Decimal("110.00"),
        low_price=Decimal("95.00"),
        close_price=Decimal("105.00"),
        volume=1000,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )

    asset_key, date_key = load_market_price_dimensions(record)
    load_daily_market_price_fact(
        record=record,
        asset_key=asset_key,
        date_key=date_key,
    )
    load_daily_market_price_fact(
        record=record,
        asset_key=asset_key,
        date_key=date_key,
    )

    query = """
        SELECT COUNT(*)
        FROM market_data.fact_daily_market_price
        WHERE asset_key = %s
            AND date_key = %s;
    """

    values = (
        asset_key,
        date_key,
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            row = cursor.fetchone()

    assert row is not None
    assert row[0] == 1



def test_load_daily_market_price_fact_updates_corrected_record(
    test_database,
) -> None:


    original_record =  MarketPriceRecord (
        source_name = "test_source",
        symbol = "TEST",
        interval = "1day",
        currency = "USD", 
        exchange  = "TEST_EXCHANGE",
        price_date = date(2026, 8, 7),
        open_price=Decimal("100.00"),
        high_price=Decimal("110.00"),
        low_price=Decimal("95.00"),
        close_price=Decimal("105.00"),
        volume=1000,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )

    asset_key, date_key = load_market_price_dimensions(original_record)
    load_daily_market_price_fact(
        record=original_record,
        asset_key=asset_key,
        date_key=date_key,
    )

    corrected_record =  MarketPriceRecord (
        source_name = "test_source",
        symbol = "TEST",
        interval = "1day",
        currency = "USD", 
        exchange  = "TEST_EXCHANGE",
        price_date = date(2026, 8, 7),
        open_price=Decimal("100.00"),
        high_price=Decimal("110.00"),
        low_price=Decimal("95.00"),
        close_price=Decimal("107.50"),
        volume=1500,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )

    asset_key, date_key = load_market_price_dimensions(corrected_record)
    load_daily_market_price_fact(
        record=corrected_record,
        asset_key=asset_key,
        date_key=date_key,
    )


    query = """
        SELECT
            close_price,
            volume
        FROM market_data.fact_daily_market_price
        WHERE asset_key = %s
            AND date_key = %s;
    """

    values = (
        asset_key,
        date_key,
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            rows = cursor.fetchall()

    assert len(rows) == 1
    close_price, volume  = rows[0]
    assert close_price == Decimal("107.50")
    assert volume == 1500





def test_load_market_price_warehouse_record_loads_complete_warehouse_record(
    test_database,
) -> None:


    record =  MarketPriceRecord (
        source_name = "test_source",
        symbol = "TEST_ORCHESTRATION",
        interval = "1day",
        currency = "USD", 
        exchange  = "TEST_EXCHANGE",
        price_date = date(2026, 8, 8),
        open_price=Decimal("100.00"),
        high_price=Decimal("110.00"),
        low_price=Decimal("95.00"),
        close_price=Decimal("105.00"),
        volume=1000,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )
    load_market_price_warehouse_record(record)
    

    query = """
        SELECT
            asset.symbol,
            exchange.exchange_name,
            calendar.full_date,
            fact.close_price,
            fact.volume
        FROM market_data.fact_daily_market_price AS fact
        JOIN market_data.dim_asset AS asset
            ON fact.asset_key = asset.asset_key
        JOIN market_data.dim_exchange AS exchange
            ON asset.exchange_key = exchange.exchange_key
        JOIN market_data.dim_date AS calendar
            ON fact.date_key = calendar.date_key
        WHERE asset.source_name = %s
            AND asset.symbol = %s
            AND calendar.full_date = %s;
    """

    values = (
        "test_source",
        "TEST_ORCHESTRATION",
        date(2026, 8, 8),
    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            rows = cursor.fetchall()

    assert len(rows) == 1

    symbol, exchange_name, full_date, close_price, volume = rows[0]

    assert symbol == "TEST_ORCHESTRATION"
    assert exchange_name == "TEST_EXCHANGE"
    assert full_date == date(2026, 8, 8)
    assert close_price == Decimal("105.00")
    assert volume == 1000


