# Run with:         python -m src.main

from src.api_client import request_time_series
from src.raw_storage import( 
    store_raw_response,
    load_raw_response,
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






if __name__ == "__main__":
    main()





