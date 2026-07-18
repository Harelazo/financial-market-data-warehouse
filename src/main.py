# Run with:         python -m src.main

from src.config import get_twelve_data_api_key


def main() -> None:
    _ = get_twelve_data_api_key()
    print("Financial Market Data Warehouse started successfully")


if __name__ == "__main__":
    main()