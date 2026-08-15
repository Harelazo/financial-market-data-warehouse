# Run with:         python -m src.main AAPL

# source .venv/bin/activate
# docker compose exec database psql -U harry -d financial_market_db

#      docker compose run --rm --build pipeline \python -m src.main AAPL MSFT now --start-date 2025-01-01


import argparse
import logging
from datetime import datetime, timezone, date
from src.api_client import (
    request_time_series,
    TwelveDataNoDataError,
    TwelveDataHTTPError,
)
from src.analytics import (
    get_market_analytics,
    MarketAnalytics,
)
from src.raw_storage import(
    store_raw_response,
    load_raw_response,
    build_raw_metadata_path
)
from src.transform import(
    transform_time_series_response,
)
from src.validate import(
    validate_market_price_records
)
from src.database import(
    check_database_connection,
    get_pipeline_state,
    initialize_database,
    load_market_price_records,
    start_pipeline_run,
    mark_pipeline_run_success,
    mark_pipeline_run_failed,
    save_pipeline_state,
    get_latest_market_price_date,
    load_market_price_warehouse_records,
    get_asset_exchange,
)
from src.incremental import(
    build_extraction_plan,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


def run_pipeline(symbol: str) -> None:
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol cannot be empty")
    interval = "1day"

    database_is_available = check_database_connection()

    if not database_is_available:
        raise RuntimeError("Database health check failed")

    logger.info("Database health check passed")

    initialize_database()
    logger.info("Database initialized successfully")

    run_id: int | None = None
    rows_extracted = 0
    rows_inserted = 0
    rows_updated = 0
    rows_rejected = 0

    pipeline_state = get_pipeline_state(source_name="twelve_data", symbol=symbol, interval=interval)
    if pipeline_state is None:
        last_successful_date = None
    else:
        last_successful_date = pipeline_state.last_successful_date

    extraction_plan = build_extraction_plan(
        last_successful_date=last_successful_date,
        full_load_start_date=date(2021, 1, 1),
        end_date=date.today(),
        overlap_days=3,
    )

    logger.debug("Extraction plan: %s", extraction_plan)

    try:
        run_id = start_pipeline_run(
            run_type=extraction_plan.load_type,
            requested_assets=(symbol,),
            started_at=datetime.now(timezone.utc),
        )

        if not extraction_plan.should_extract:
            logger.info(
                "No market data extraction required: symbol=%s interval=%s",
                symbol,
                interval,
            )

            mark_pipeline_run_success(
                run_id=run_id,
                finished_at=datetime.now(timezone.utc),
                rows_extracted=0,
                rows_inserted=0,
                rows_updated=0,
                rows_rejected=0,
            )
            return

        data = request_time_series(
            symbol=symbol,
            interval=interval,
            start_date=extraction_plan.start_date,
            end_date=extraction_plan.end_date,
        )
        rows_extracted = len(data["values"])

        logger.info(
            "Market data extraction succeeded: symbol=%s status=%s observations=%s",
            data["meta"]["symbol"],
            data["status"],
            rows_extracted,
        )

        output_path = store_raw_response(
            data=data,
            symbol=symbol,
            interval=interval,
        )
        logger.info("Raw response saved: path=%s", output_path)

        loaded_data = load_raw_response(output_path)
        logger.debug("Raw replay matches original: %s", loaded_data == data)

        metadata_path = build_raw_metadata_path(output_path)
        ingestion_metadata = load_raw_response(metadata_path)

        records = transform_time_series_response(
            data=loaded_data,
            ingestion_metadata=ingestion_metadata,
        )
        logger.info("Market data transformed: records=%s", len(records))

        validation_issues = validate_market_price_records(
            records=records,
            current_date=date.today(),
        )
        rows_rejected = len(validation_issues)

        if validation_issues:
            logger.error(
                "Market-price validation failed: issues=%s first_issue=%s",
                rows_rejected,
                validation_issues[0],
            )
            raise RuntimeError("Market-price validation failed")

        logger.info("Market-price validation passed: issues=0")

        rows_inserted, rows_updated = load_market_price_records(records)
        logger.info(
            "Market-price staging load completed: inserted=%s updated=%s",
            rows_inserted,
            rows_updated,
        )

        load_market_price_warehouse_records(records)

        latest_stored_date = get_latest_market_price_date(
            source_name=records[0].source_name,
            symbol=symbol,
            interval=interval,
        )

        if latest_stored_date is None:
            raise RuntimeError(
                "No stored market-price date was found after database processing"
            )

        save_pipeline_state(
            source_name=records[0].source_name,
            symbol=symbol,
            interval=interval,
            last_successful_date=latest_stored_date,
            last_successful_run_id=run_id,
            updated_at=datetime.now(timezone.utc),
        )

    except TwelveDataNoDataError as error:
        if run_id is None:
            raise RuntimeError(
                "No-data response occurred before a pipeline run was created"
            ) from error

        logger.warning(
            "No market data available: run_id=%s symbol=%s interval=%s error_message=%s",
            run_id,
            symbol,
            interval,
            str(error),
        )

        mark_pipeline_run_success(
            run_id=run_id,
            finished_at=datetime.now(timezone.utc),
            rows_extracted=0,
            rows_inserted=0,
            rows_updated=0,
            rows_rejected=0,
        )

        logger.info(
            "Pipeline completed successfully with no data: run_id=%s",
            run_id,
        )
    except TwelveDataHTTPError as error:
        if run_id is not None:
            logger.error(
                "Market data request failed: run_id=%s symbol=%s interval=%s error_message=%s",
                run_id,
                symbol,
                interval,
                str(error),
            )

            mark_pipeline_run_failed(
                run_id=run_id,
                finished_at=datetime.now(timezone.utc),
                error_message=str(error),
                rows_extracted=rows_extracted,
                rows_inserted=rows_inserted,
                rows_updated=rows_updated,
                rows_rejected=rows_rejected,
            )

        raise
    except Exception as error:
        if run_id is not None:
            logger.exception(
                "Pipeline failed: run_id=%s symbol=%s interval=%s error_type=%s error_message=%s",
                run_id,
                symbol,
                interval,
                type(error).__name__,
                str(error),
            )

            mark_pipeline_run_failed(
                run_id=run_id,
                finished_at=datetime.now(timezone.utc),
                error_message=str(error),
                rows_extracted=rows_extracted,
                rows_inserted=rows_inserted,
                rows_updated=rows_updated,
                rows_rejected=rows_rejected,
            )

        raise

    else:
        if run_id is None:
            raise RuntimeError("Pipeline completed without a run ID")

        mark_pipeline_run_success(
            run_id=run_id,
            finished_at=datetime.now(timezone.utc),
            rows_extracted=rows_extracted,
            rows_inserted=rows_inserted,
            rows_updated=rows_updated,
            rows_rejected=rows_rejected,
        )
        logger.info(
            "Pipeline completed successfully: "
            "run_id=%s rows_extracted=%s rows_inserted=%s "
            "rows_updated=%s rows_rejected=%s",
            run_id,
            rows_extracted,
            rows_inserted,
            rows_updated,
            rows_rejected,
)

def format_number(value) -> str:
    if value is None:
        return "N/A"
    return f"{value:.2f}"
def format_above(value) -> str:
    if value is None:
        return "N/A"
    return "Yes" if value else "No"
def print_market_analytics(
    symbol: str,
    analytics: MarketAnalytics,
) -> None:
    (
        start_date,
        start_price,
        end_date,
        end_price,
        return_pct,
    ) = analytics.return_since_date

    (
        latest_date,
        current_price,
        ma_20,
        above_ma_20,
        ma_50,
        above_ma_50,
        ma_100,
        above_ma_100,
        ma_150,
        above_ma_150,
        ma_200,
        above_ma_200,
    ) = analytics.moving_average_info

    (
        daily_latest_date,
        daily_latest_price,
        previous_date,
        previous_close,
        daily_change,
        daily_change_pct,
    ) = analytics.daily_change_info

    (
        ath_latest_price,
        all_time_high,
        distance_from_ath,
        distance_from_ath_pct,
    ) = analytics.all_time_high_info

    (
        volatility_date,
        volatility_current_price,
        volatility_20,
    ) = analytics.volatility_info

    print()
    print(f"=== {symbol} Analytics ===")
    print()

    print("Daily Change")
    print(f"Date: {daily_latest_date}")
    print(f"Price: ${daily_latest_price:.2f}")
    print(f"Previous close: ${previous_close:.2f}")
    print(f"Change: ${daily_change:+.2f} ({daily_change_pct:+.2f}%)")
    print()

    print(f"Return Since {start_date}")
    print(f"Start price: ${start_price:.2f}")
    print(f"Current price: ${end_price:.2f}")
    print(f"Return: {return_pct:+.2f}%")
    print()

    print("Moving Averages")
    print(f"20-day:  {format_number(ma_20)} | Above: {format_above(above_ma_20)}")
    print(f"50-day:  {format_number(ma_50)} | Above: {format_above(above_ma_50)}")
    print(f"100-day: {format_number(ma_100)} | Above: {format_above(above_ma_100)}")
    print(f"150-day: {format_number(ma_150)} | Above: {format_above(above_ma_150)}")
    print(f"200-day: {format_number(ma_200)} | Above: {format_above(above_ma_200)}")
    print()

    print("All-Time High")
    print(f"ATH: ${all_time_high:.2f}")
    print(f"Current price: ${ath_latest_price:.2f}")
    print(
        f"Distance from ATH: "
        f"${distance_from_ath:.2f} ({distance_from_ath_pct:.2f}%)"
    )
    print()

    print("20-Day Volatility")

    if volatility_20 is None:
        print("Volatility: N/A - not enough historical data")
    else:
        print(f"Volatility: {volatility_20:.2f}%")

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the financial market pipeline and analytics."
    )

    parser.add_argument(
        "symbols",
        nargs="+",
        help="Ticker symbols, for example: AAPL MSFT NVDA",
    )

    parser.add_argument(
        "--start-date",
        type=date.fromisoformat,
        required=True,
        help="Start date for return calculation in YYYY-MM-DD format",
    )

    args = parser.parse_args()

    symbols = [symbol.strip().upper() for symbol in args.symbols]
    symbols = list(dict.fromkeys(symbols))
    had_failure = False
    for symbol in symbols:
        try:
            print()
            print("=" * 50)
            print(f"Processing {symbol}")
            print("=" * 50)
            run_pipeline(symbol)

            exchange = get_asset_exchange(
                source_name="twelve_data",
                symbol=symbol,
            )

            if exchange is None:
                print(f"No market data found for ticker {symbol}.")
                continue

            analytics = get_market_analytics(
                source_name="twelve_data",
                symbol=symbol,
                exchange=exchange,
                start_date=args.start_date,
            )

            print_market_analytics(
                symbol=symbol,
                analytics=analytics,
            )

        except TwelveDataHTTPError:
            had_failure = True
            print(f"Invalid or unsupported ticker: {symbol}")

        except ValueError as error:
            had_failure = True
            print(f"Error: {error}")
    if had_failure:
        raise SystemExit(1)

if __name__ == "__main__":
    main()



