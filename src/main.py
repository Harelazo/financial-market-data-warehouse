# Run with:         python -m src.main

# source .venv/bin/activate
# docker compose exec database psql -U harry -d financial_market_db

import logging
from datetime import datetime, timezone, date
from src.api_client import (
    request_time_series,
    TwelveDataNoDataError,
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
)
from src.incremental import(
    build_extraction_plan,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


def main() -> None:
    symbol = "AAPL"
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


if __name__ == "__main__":
    main()