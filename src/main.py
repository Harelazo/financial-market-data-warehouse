# Run with:         python -m src.main

from datetime import date
from src.api_client import request_time_series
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

def main() -> None:
    symbol = "AAPL"
    interval = "1day"
    data = request_time_series(
        symbol=symbol,
        interval=interval,
    )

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

    if validation_issues:
        print(validation_issues[0])





if __name__ == "__main__":
    main()





