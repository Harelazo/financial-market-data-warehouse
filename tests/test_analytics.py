#     pytest tests/test_analytics.py -v
#    git status
#    git add .
#    git commit -m "Project updates"
#    git push






from decimal import Decimal
from datetime import date, datetime, timezone
import pytest
from src.database import(
    initialize_database,
    load_market_price_warehouse_record
)
from src.analytics import(
    get_return_since_date
)
from src.transform import(
    MarketPriceRecord
)

def test_get_return_since_date_returns_correct_return(
    test_database,
) -> None:

    first_record =  MarketPriceRecord (
        source_name = "test_source",
        symbol = "TEST_ORCHESTRATION",
        interval = "1day",
        currency = "USD", 
        exchange  = "TEST_EXCHANGE",
        price_date = date(2020, 8, 8),
        open_price=Decimal("60.00"),
        high_price=Decimal("65.00"),
        low_price=Decimal("49.00"),
        close_price=Decimal("50.00"),
        volume=1000,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )
    load_market_price_warehouse_record(first_record)
    

    second_record =  MarketPriceRecord (
        source_name = "test_source",
        symbol = "TEST_ORCHESTRATION",
        interval = "1day",
        currency = "USD", 
        exchange  = "TEST_EXCHANGE",
        price_date = date(2022, 8, 8),
        open_price=Decimal("90.00"),
        high_price=Decimal("110.00"),
        low_price=Decimal("85.00"),
        close_price=Decimal("100.00"),
        volume=1000,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )
    load_market_price_warehouse_record(second_record)
    

    third_record =  MarketPriceRecord (
        source_name = "test_source",
        symbol = "TEST_ORCHESTRATION",
        interval = "1day",
        currency = "USD", 
        exchange  = "TEST_EXCHANGE",
        price_date = date(2025, 8, 8),
        open_price=Decimal("250.00"),
        high_price=Decimal("303.00"),
        low_price=Decimal("220.00"),
        close_price=Decimal("300.00"),
        volume=1000,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )
    load_market_price_warehouse_record(third_record)
    

    start_date, start_price, end_date, end_price, return_pct = get_return_since_date(
        symbol =  "TEST_ORCHESTRATION",
        start_date = date(2021, 8, 8),
    )
    assert start_date == date(2022, 8, 8)
    assert start_price == Decimal("100.00")
    assert end_date == date(2025, 8, 8)
    assert end_price == Decimal("300.00")
    assert return_pct == Decimal("200.00")

