# Run with:         python -m src.main

# source .venv/bin/activate
# docker compose exec database psql -U harry -d financial_market_db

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

def main() -> None:
    symbol = "AAPL"
    interval = "1day" 
    
    database_is_available = check_database_connection()

    if not database_is_available:
        raise RuntimeError("Database health check failed")

    print("Database connection successful: True")

    initialize_database()
    print("Database initialized successfully")

    run_id: int | None = None  
    rows_extracted = 0
    rows_inserted = 0
    rows_updated = 0
    rows_rejected = 0


    pipeline_state = get_pipeline_state(source_name= "twelve_data",symbol= symbol, interval= interval)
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


    print(extraction_plan)
    try:

        run_id = start_pipeline_run(run_type=extraction_plan.load_type,requested_assets=(symbol,),started_at=datetime.now(timezone.utc),)
   
        if not extraction_plan.should_extract:
            print("No market data extraction is required")

            mark_pipeline_run_success(
                run_id=run_id,
                finished_at=datetime.now(timezone.utc),
                rows_extracted=0,
                rows_inserted=0,
                rows_updated = 0,
                rows_rejected=0,
            )
            return

        data = request_time_series(
            symbol=symbol,
            interval=interval,
            start_date=extraction_plan.start_date,
            end_date= extraction_plan.end_date
        )
        rows_extracted = len(data["values"])
        print("Financial Market Data Warehouse started successfully")
        print(f"Symbol: {data['meta']['symbol']}")
        print(f"Status: {data['status']}")
        print(f"Observations: {len(data['values'])}")
        output_path = store_raw_response(
            data=data,
            symbol=symbol,
            interval=interval,
        )
        print(f"Raw response saved to: {output_path}")
        loaded_data = load_raw_response(output_path)
        print(f"Replay matches original: {loaded_data == data}")

        metadata_path = build_raw_metadata_path(output_path)
        ingestion_metadata = load_raw_response(metadata_path)
        
        records = transform_time_series_response(
        data=loaded_data,
        ingestion_metadata = ingestion_metadata
    )   
        validation_issues = validate_market_price_records(records=records,current_date=date.today(),)
        print(f"Observations transformed: {len(records)}")
        print(f"Validation issues: {len(validation_issues)}")
        rows_rejected = len(validation_issues)

        if validation_issues:
            print(validation_issues[0])
            raise RuntimeError("Market-price validation failed")
                    
        rows_inserted, rows_updated = load_market_price_records(records)

        print(f"Market-price records inserted: {rows_inserted}")
        print(f"Market-price records updated: {rows_updated}")
        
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

        print(f"No market data was available: {error}")

        mark_pipeline_run_success(
            run_id=run_id,
            finished_at=datetime.now(timezone.utc),
            rows_extracted=0,
            rows_inserted=0,
            rows_updated=0,
            rows_rejected=0,
        )

    except Exception as error:
        if run_id is not None:
            mark_pipeline_run_failed(
                run_id=run_id,
                finished_at=datetime.now(timezone.utc),
                error_message=str(error),
                rows_extracted=rows_extracted,
                rows_inserted=rows_inserted,
                rows_updated= rows_updated,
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
            rows_updated= rows_updated,
            rows_rejected=rows_rejected,
        )


if __name__ == "__main__":
    main()





