from datetime import date
from decimal import Decimal

from src.database import create_connection


def get_return_since_date(
    symbol: str,
    start_date: date,
):
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string")
    clean_symbol = symbol.strip().upper()
    if not isinstance(start_date, date):
        raise ValueError("start_date must be a date")

    validate_dates_query = """
            SELECT
                MIN(d.full_date) AS min_date,
                MAX(d.full_date) AS max_date

            FROM market_data.fact_daily_market_price fd
            JOIN market_data.dim_date d
                ON fd.date_key = d.date_key
            JOIN market_data.dim_asset a
                ON fd.asset_key = a.asset_key
            WHERE a.symbol = %s
    """

    values = (
        clean_symbol,
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(validate_dates_query, values)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("date valitaion failed")
        
    min_date, max_date = row
    if  min_date is None or max_date is None:
        raise ValueError("date valitaion failed")
    elif start_date < min_date or start_date > max_date:
        raise ValueError(f"Please enter date from {min_date} to {max_date}")


    return_since_date_query = """
        WITH starting_price AS (
            SELECT
                d.full_date AS calendar_date,
                fd.close_price AS close_price
            FROM market_data.fact_daily_market_price fd
            JOIN market_data.dim_date d
                ON fd.date_key = d.date_key
            JOIN market_data.dim_asset a
                ON fd.asset_key = a.asset_key
            WHERE a.symbol = %s
                AND d.full_date >= %s
            ORDER BY d.full_date ASC
            LIMIT 1
),
        ending_price AS (
            SELECT
                d.full_date AS calendar_date,
                fd.close_price AS close_price
            FROM market_data.fact_daily_market_price fd
            JOIN market_data.dim_date d
                ON fd.date_key = d.date_key
            JOIN market_data.dim_asset a
                ON fd.asset_key = a.asset_key
            WHERE a.symbol = %s
            ORDER BY d.full_date DESC
            LIMIT 1
)
        SELECT
            starting_price.calendar_date AS start_date,
            starting_price.close_price AS start_price,
            ending_price.calendar_date AS end_date,
            ending_price.close_price AS end_price,
            ROUND((ending_price.close_price - starting_price.close_price) / starting_price.close_price * 100, 2) AS return_pct
        FROM starting_price, ending_price;

    """
    values = (
        clean_symbol,
        start_date,
        clean_symbol
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(return_since_date_query, values)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Request failed")
            return row





