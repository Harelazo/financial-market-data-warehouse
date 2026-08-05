import pytest

from src.database import (
    create_connection,
    initialize_database,
    load_market_price_records,  
)
from datetime import date, datetime, timezone
from decimal import Decimal

from src.transform import MarketPriceRecord

@pytest.fixture
def test_database(monkeypatch):
    monkeypatch.setenv(
        "POSTGRES_DB",
        "financial_market_test_db",
    )

    initialize_database()

    def delete_test_records() -> None:
        delete_query = """
            DELETE FROM market_data.daily_prices
            WHERE source_name = %s;
        """

        values = (
            "test_provider",
        )
        with create_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(delete_query, values)

    delete_test_records()

    yield

    delete_test_records()


def test_database_connection_uses_test_database(
    test_database,
) -> None:
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT current_database();")
            row = cursor.fetchone()

    assert row is not None
    assert row[0] == "financial_market_test_db"




def test_load_market_price_records_inserts_new_record(
    test_database,
) -> None:
    record = MarketPriceRecord(
        source_name="test_provider",
        symbol="TEST_INSERT",
        interval="1day",
        currency="USD",
        exchange="TEST_EXCHANGE",
        price_date=date(2020, 1, 2),
        open_price=Decimal("100.00"),
        high_price=Decimal("110.00"),
        low_price=Decimal("90.00"),
        close_price=Decimal("105.00"),
        volume=1000,
        captured_at=datetime(
            2026,
            8,
            5,
            10,
            0,
            tzinfo=timezone.utc,
        ),
        raw_file_path="data/raw/test_insert.json",
    )
    rows_inserted, rows_updated = load_market_price_records([record])
    assert rows_inserted == 1
    assert rows_updated == 0


    query = """
            SELECT
                source_name,
                symbol,
                interval,
                price_date,
                close_price,
                volume,
                raw_file_path
            FROM market_data.daily_prices
            WHERE source_name = %s
            AND symbol = %s
            AND interval = %s
            AND price_date = %s;
        """

    values = (
            "test_provider",
            "TEST_INSERT",
            "1day",
            date(2020, 1, 2),
        )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            row = cursor.fetchone()

    assert row is not None
    (
        stored_source_name,
        stored_symbol,
        stored_interval,
        stored_price_date,
        stored_close_price,
        stored_volume,
        stored_raw_file_path,
    ) = row

    assert stored_source_name == record.source_name
    assert stored_symbol == record.symbol
    assert stored_interval == record.interval
    assert stored_price_date == record.price_date
    assert stored_close_price == record.close_price
    assert stored_volume == record.volume
    assert stored_raw_file_path == record.raw_file_path


def test_load_market_price_records_is_idempotent(test_database) -> None:
    record = MarketPriceRecord(
        source_name="test_provider",
        symbol="TEST_IDEMPOTENT",
        interval="1day",
        currency="USD",
        exchange="TEST_EXCHANGE",
        price_date=date(2020, 1, 3),
        open_price=Decimal("100.00"),
        high_price=Decimal("110.00"),
        low_price=Decimal("90.00"),
        close_price=Decimal("105.00"),
        volume=1000,
        captured_at=datetime(2026, 8, 5, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
    )
    
    first_rows_inserted, first_rows_updated = load_market_price_records([record])
    assert first_rows_inserted == 1
    assert first_rows_updated == 0

    second_rows_inserted, second_rows_updated = load_market_price_records([record])
    assert second_rows_inserted == 0
    assert second_rows_updated == 0

    query = """
        SELECT
            source_name,
            symbol,
            interval,
            price_date,
            close_price,    
            volume,
            raw_file_path
        FROM market_data.daily_prices
        WHERE source_name = %s
          AND symbol = %s
          AND interval = %s
          AND price_date = %s;
    """

    values = (
        record.source_name,
        record.symbol,
        record.interval,
        record.price_date,
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            rows = cursor.fetchall() 

    assert len(rows) == 1

    (
        stored_source_name,
        stored_symbol,
        stored_interval,
        stored_price_date,
        stored_close_price,
        stored_volume,
        stored_raw_file_path,
    ) = rows[0]

    assert stored_source_name == record.source_name
    assert stored_symbol == record.symbol
    assert stored_interval == record.interval
    assert stored_price_date == record.price_date
    assert stored_close_price == record.close_price
    assert stored_volume == record.volume
    assert stored_raw_file_path == record.raw_file_path






def test_load_market_price_records_updates_corrected_record(
    test_database,
) -> None:
    original_record = MarketPriceRecord(
        source_name="test_provider",
        symbol="TEST_CORRECTION",
        interval="1day",
        currency="USD",
        exchange="TEST_EXCHANGE",
        price_date=date(2020, 1, 4),
        open_price=Decimal("100.00"),
        high_price=Decimal("110.00"),
        low_price=Decimal("90.00"),
        close_price=Decimal("105.00"),
        volume=1000,
        captured_at=datetime(2026, 8, 5, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_correction_original.json",
    )

    corrected_record = MarketPriceRecord(
        source_name="test_provider",
        symbol="TEST_CORRECTION",
        interval="1day",
        currency="USD",
        exchange="TEST_EXCHANGE",
        price_date=date(2020, 1, 4),
        open_price=Decimal("101.00"),
        high_price=Decimal("112.00"),
        low_price=Decimal("91.00"),
        close_price=Decimal("108.00"),
        volume=1250,
        captured_at=datetime(2026, 8, 5, 11, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_correction_updated.json",
    )
    first_rows_inserted, first_rows_updated = load_market_price_records([original_record])
    assert first_rows_inserted == 1
    assert first_rows_updated == 0

    second_rows_inserted, second_rows_updated = load_market_price_records([corrected_record])
    assert second_rows_inserted == 0
    assert second_rows_updated == 1

    query = """
        SELECT
            source_name,
            symbol,
            interval,
            price_date,
            close_price,    
            volume,
            captured_at,
            raw_file_path
        FROM market_data.daily_prices
        WHERE source_name = %s
          AND symbol = %s
          AND interval = %s
          AND price_date = %s;
    """

    values = (
        corrected_record.source_name,
        corrected_record.symbol,
        corrected_record.interval,
        corrected_record.price_date,
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(query, values)
            rows = cursor.fetchall() 

    assert len(rows) == 1

    (
        stored_source_name,
        stored_symbol,
        stored_interval,
        stored_price_date,
        stored_close_price,
        stored_volume,
        stored_captured_at,
        stored_raw_file_path,
    ) = rows[0]

    assert stored_source_name == corrected_record.source_name
    assert stored_symbol == corrected_record.symbol
    assert stored_interval == corrected_record.interval
    assert stored_price_date == corrected_record.price_date
    assert stored_close_price == corrected_record.close_price
    assert stored_volume == corrected_record.volume
    assert stored_captured_at == corrected_record.captured_at
    assert stored_raw_file_path == corrected_record.raw_file_path



