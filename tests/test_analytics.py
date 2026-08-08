#     pytest tests/test_analytics.py -v
#    git status
#    git add .
#    git commit -m "Project updates"
#    git push





from datetime import timedelta
from decimal import Decimal
from datetime import date, datetime, timezone
from pickle import NONE
from re import S
import pytest
from src.database import(
    initialize_database,
    load_market_price_warehouse_record,
    load_market_price_warehouse_records,
)
from src.analytics import(
    get_return_since_date,
    get_moving_average_info,
    get_daily_price_change,
    get_distance_from_all_time_high,
    get_rolling_volatility_info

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
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
        start_date = date(2021, 8, 8),
    )
    assert start_date == date(2022, 8, 8)
    assert start_price == Decimal("100.00")
    assert end_date == date(2025, 8, 8)
    assert end_price == Decimal("300.00")
    assert return_pct == Decimal("200.00")

def test_get_return_since_date_raises_for_missing_asset(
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

    with pytest.raises(ValueError):
        get_return_since_date(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "missing",
        start_date = date(2021, 8, 8),
        )


def test_get_return_since_date_raises_for_start_date_is_before_min_date(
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

    with pytest.raises(ValueError):
        get_return_since_date(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
        start_date = date(2004, 8, 8),
        )



def test_get_return_since_date_raises_for_start_date_is_after_max_date(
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

    with pytest.raises(ValueError):
        get_return_since_date(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
        start_date = date(2030, 8, 8),
        )


def test_get_moving_average_info_returns_correct_averages(
    test_database,
) -> None:
    records = []
    for i in range (1,201):
        record =  MarketPriceRecord (
            source_name = "test_source",
            symbol = "TEST_ORCHESTRATION",
            interval = "1day",
            currency = "USD", 
            exchange  = "TEST_EXCHANGE",
            price_date = date(2025, 1, 1) + timedelta(days=i),
            open_price=Decimal(i),
            high_price=Decimal(i),
            low_price=Decimal(i),
            close_price=Decimal(i),
            volume=1000,
            captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
            raw_file_path="data/raw/test_insert.json",
            )
        records.append(record)

    load_market_price_warehouse_records(records)

    latest_date, current_price, ma_20, above_ma_20, ma_50, above_ma_50, ma_100, above_ma_100, ma_150, above_ma_150, ma_200, above_ma_200 = get_moving_average_info(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
    )
    assert latest_date == date(2025, 7, 20)

    assert current_price == Decimal("200.00")

    assert ma_20 == Decimal("190.50")
    assert above_ma_20 is True

    assert ma_50 == Decimal("175.50")
    assert above_ma_50 is True

    assert ma_100 == Decimal("150.50")
    assert above_ma_100 is True

    assert ma_150 == Decimal("125.50")
    assert above_ma_150 is True

    assert ma_200 == Decimal("100.50")
    assert above_ma_200 is True





def test_get_moving_average_info_returns_none_when_history_is_insufficient(
    test_database,
) -> None:
    records = []
    for i in range (1,76):
        record =  MarketPriceRecord (
            source_name = "test_source",
            symbol = "TEST_ORCHESTRATION",
            interval = "1day",
            currency = "USD", 
            exchange  = "TEST_EXCHANGE",
            price_date = date(2025, 1, 1) + timedelta(days=i),
            open_price=Decimal(i),
            high_price=Decimal(i),
            low_price=Decimal(i),
            close_price=Decimal(i),
            volume=1000,
            captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
            raw_file_path="data/raw/test_insert.json",
            )
        records.append(record)

    load_market_price_warehouse_records(records)

    latest_date, current_price, ma_20, above_ma_20, ma_50, above_ma_50, ma_100, above_ma_100, ma_150, above_ma_150, ma_200, above_ma_200 = get_moving_average_info(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
    )
    assert latest_date == date(2025, 3, 17)

    assert current_price == Decimal("75.00")

    assert ma_20 == Decimal("65.50")
    assert above_ma_20 is True

    assert ma_50 == Decimal("50.50")
    assert above_ma_50 is True

    assert ma_100 is None
    assert above_ma_100 is None

    assert ma_150 is None
    assert above_ma_150 is None

    assert ma_200 is None
    assert above_ma_200 is None


def test_get_moving_average_info_raises_for_missing_asset(
    test_database,
) -> None:
    records = []
    for i in range (1,76):
        record =  MarketPriceRecord (
            source_name = "test_source",
            symbol = "TEST_ORCHESTRATION",
            interval = "1day",
            currency = "USD", 
            exchange  = "TEST_EXCHANGE",
            price_date = date(2025, 1, 1) + timedelta(days=i),
            open_price=Decimal(i),
            high_price=Decimal(i),
            low_price=Decimal(i),
            close_price=Decimal(i),
            volume=1000,
            captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
            raw_file_path="data/raw/test_insert.json",
            )
        records.append(record)

    load_market_price_warehouse_records(records)

    with pytest.raises(ValueError):
        get_moving_average_info(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "missing",
        )


def test_get_daily_price_change_correct_return(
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

    latest_date,latest_price,previous_date,previous_close,daily_change,daily_change_pct = get_daily_price_change(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
    )
    assert latest_date == date(2025, 8, 8)
    assert latest_price == Decimal("300.00")
    assert previous_date == date(2022, 8, 8)
    assert previous_close == Decimal("100.00")
    assert daily_change == Decimal("200.00")
    assert daily_change_pct == Decimal("200.00")


def test_get_daily_price_change_raises_for_insufficient_history(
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

    with pytest.raises(ValueError):
        get_daily_price_change(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
        )




def test_get_daily_price_change_raises_for_missing_asset(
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
    
    with pytest.raises(ValueError):
        get_daily_price_change(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "missing",
        )



def test_get_distance_from_all_time_high_correct_return(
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
        open_price=Decimal("200.00"),
        high_price=Decimal("200.00"),
        low_price=Decimal("200.00"),
        close_price=Decimal("200.00"),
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
        open_price=Decimal("140.00"),
        high_price=Decimal("140.00"),
        low_price=Decimal("140.00"),
        close_price=Decimal("140.00"),
        volume=1000,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )
    load_market_price_warehouse_record(third_record)

    latest_price,all_time_high,distance_from_ath,distance_from_ath_pct = get_distance_from_all_time_high(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
    )
    assert latest_price == Decimal("140.00")
    assert all_time_high == Decimal("200.00")
    assert distance_from_ath == Decimal("-60.00")
    assert distance_from_ath_pct == Decimal("-30.00")




def test_get_distance_from_all_time_high_correct_return_max_is_latest(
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
        open_price=Decimal("140.00"),
        high_price=Decimal("140.00"),
        low_price=Decimal("140.00"),
        close_price=Decimal("140.00"),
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
        open_price=Decimal("200.00"),
        high_price=Decimal("200.00"),
        low_price=Decimal("200.00"),
        close_price=Decimal("200.00"),
        volume=1000,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )
    load_market_price_warehouse_record(third_record)

    latest_price,all_time_high,distance_from_ath,distance_from_ath_pct = get_distance_from_all_time_high(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
    )
    assert latest_price == Decimal("200.00")
    assert all_time_high == Decimal("200.00")
    assert distance_from_ath == Decimal("0")
    assert distance_from_ath_pct == Decimal("0")


            
def test_get_distance_from_all_time_high_raises_for_missing_asset(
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
        open_price=Decimal("140.00"),
        high_price=Decimal("140.00"),
        low_price=Decimal("140.00"),
        close_price=Decimal("140.00"),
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
        open_price=Decimal("200.00"),
        high_price=Decimal("200.00"),
        low_price=Decimal("200.00"),
        close_price=Decimal("200.00"),
        volume=1000,
        captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
        raw_file_path="data/raw/test_insert.json",
        )
    load_market_price_warehouse_record(third_record)

    with pytest.raises(ValueError):
        get_distance_from_all_time_high(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "missing",
        )


def test_get_rolling_volatility_info_returns_correct_averages(
    test_database,
) -> None:
    records = []
    for i in range (1,22):
        record =  MarketPriceRecord (
            source_name = "test_source",
            symbol = "TEST_ORCHESTRATION",
            interval = "1day",
            currency = "USD", 
            exchange  = "TEST_EXCHANGE",
            price_date = date(2025, 1, 1) + timedelta(days=i),
            open_price=Decimal(i),
            high_price=Decimal(i),
            low_price=Decimal(i),
            close_price=Decimal(i),
            volume=1000,
            captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
            raw_file_path="data/raw/test_insert.json",
            )
        records.append(record)

    load_market_price_warehouse_records(records)

    latest_date, current_price, volatility_20 = get_rolling_volatility_info(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
    )
    assert latest_date == date(2025, 1, 22)
    assert current_price == Decimal("21")
    assert volatility_20 == Decimal("22.35")    



def test_get_rolling_volatility_info_returns_none_for_not_enough_data(
    test_database,
) -> None:
    records = []
    for i in range (1,21):
        record =  MarketPriceRecord (
            source_name = "test_source",
            symbol = "TEST_ORCHESTRATION",
            interval = "1day",
            currency = "USD", 
            exchange  = "TEST_EXCHANGE",
            price_date = date(2025, 1, 1) + timedelta(days=i),
            open_price=Decimal(i),
            high_price=Decimal(i),
            low_price=Decimal(i),
            close_price=Decimal(i),
            volume=1000,
            captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
            raw_file_path="data/raw/test_insert.json",
            )
        records.append(record)

    load_market_price_warehouse_records(records)

    latest_date, current_price, volatility_20 = get_rolling_volatility_info(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "TEST_EXCHANGE",
    )
    assert latest_date == date(2025, 1, 21)
    assert current_price == Decimal("20")
    assert volatility_20 is None  


            
def test_get_rolling_volatility_info_raises_for_missing_asset(
    test_database,
) -> None:
    records = []
    for i in range (1,21):
        record =  MarketPriceRecord (
            source_name = "test_source",
            symbol = "TEST_ORCHESTRATION",
            interval = "1day",
            currency = "USD", 
            exchange  = "TEST_EXCHANGE",
            price_date = date(2025, 1, 1) + timedelta(days=i),
            open_price=Decimal(i),
            high_price=Decimal(i),
            low_price=Decimal(i),
            close_price=Decimal(i),
            volume=1000,
            captured_at = datetime(2026, 8, 7, 10, 0, tzinfo=timezone.utc),
            raw_file_path="data/raw/test_insert.json",
            )
        records.append(record)

    load_market_price_warehouse_records(records)


    with pytest.raises(ValueError):
        get_rolling_volatility_info(
        source_name =  "test_source", 
        symbol =  "TEST_ORCHESTRATION",
        exchange =  "missing",
        )
