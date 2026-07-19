# Run with:         python -m src.main

from src.api_client import request_time_series


def main() -> None:
    data = request_time_series(
        symbol="AAPL",
        interval="1day",
    )

    print("Financial Market Data Warehouse started successfully")
    print(f"Symbol: {data['meta']['symbol']}")
    print(f"Status: {data['status']}")
    print(f"Observations: {len(data['values'])}")


if __name__ == "__main__":
    main()