from datetime import date
from decimal import Decimal
from dataclasses import dataclass
from src.database import create_connection


def get_return_since_date(
    source_name: str,
    symbol: str,
    exchange: str,
    start_date: date,
):

    if not isinstance(source_name, str) or not source_name.strip():
        raise ValueError("source_name must be a non-empty string")
    clean_source_name = source_name.strip()
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string")
    clean_symbol = symbol.strip().upper()
    if not isinstance(exchange, str) or not exchange.strip():
        raise ValueError("exchange must be a non-empty string")
    clean_exchange = exchange.strip().upper()
    if not isinstance(start_date, date):
        raise ValueError("start_date must be a date")

    validate_dates_query = """
            SELECT
                MIN(d.full_date) AS min_date,
                MAX(d.full_date) AS max_date,
                a.asset_key AS asset_key

            FROM market_data.fact_daily_market_price fd
            JOIN market_data.dim_date d
                ON fd.date_key = d.date_key
            JOIN market_data.dim_asset a
                ON fd.asset_key = a.asset_key
            JOIN market_data.dim_exchange e
                ON a.exchange_key = e.exchange_key
            WHERE a.source_name = %s
            AND a.symbol = %s
            AND e.exchange_name = %s
            GROUP BY a.asset_key;

    """
    values = (
        clean_source_name,
        clean_symbol,
        clean_exchange,

    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(validate_dates_query, values)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Asset not found")
        
    min_date, max_date, asset_key = row
    if  min_date is None or max_date is None or asset_key is None:
        raise ValueError("date valitaion failed")
    elif not isinstance(asset_key, int):
        raise ValueError("Failed to recive asset_key")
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
            WHERE fd.asset_key = %s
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
            WHERE fd.asset_key = %s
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
        asset_key,
        start_date,
        asset_key
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(return_since_date_query, values)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Request failed")
            return row







def get_moving_average_info(
    source_name: str,
    symbol: str,
    exchange: str,
):

    if not isinstance(source_name, str) or not source_name.strip():
        raise ValueError("source_name must be a non-empty string")
    clean_source_name = source_name.strip()
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string")
    clean_symbol = symbol.strip().upper()
    if not isinstance(exchange, str) or not exchange.strip():
        raise ValueError("exchange must be a non-empty string")
    clean_exchange = exchange.strip().upper()
    asset_key_query = """
            SELECT
                a.asset_key AS asset_key
            FROM market_data.fact_daily_market_price fd
            JOIN market_data.dim_asset a
                ON fd.asset_key = a.asset_key
            JOIN market_data.dim_exchange e
                ON a.exchange_key = e.exchange_key
            WHERE a.source_name = %s
            AND a.symbol = %s
            AND e.exchange_name = %s

    """
    values = (
        clean_source_name,
        clean_symbol,
        clean_exchange,

    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(asset_key_query, values)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Asset not found")
        
    asset_key, = row
    if  asset_key is None:
        raise ValueError("date valitaion failed")
    elif not isinstance(asset_key, int):
        raise ValueError("Failed to recive asset_key")


    moving_average_query = """
        WITH ranked_data AS (
            SELECT
                d.full_date AS calendar_date,
                fd.close_price AS close_price,
                ROW_NUMBER() OVER (
                    ORDER BY d.full_date DESC
                ) AS row_num
            FROM market_data.fact_daily_market_price fd
            JOIN market_data.dim_date d
                ON fd.date_key = d.date_key
            WHERE fd.asset_key = %s
            ORDER BY d.full_date DESC
            LIMIT 200
),
        ma AS (
            SELECT
                COUNT(*) AS total_rows,
                MAX(close_price) FILTER (WHERE row_num = 1) AS current_price,
                MAX(calendar_date) FILTER (WHERE row_num = 1) AS latest_date,
                CASE
                    WHEN COUNT(*) >= 20
                    THEN AVG(close_price) FILTER (WHERE row_num <= 20)
                    ELSE NULL
                END AS ma_20,
                CASE
                    WHEN COUNT(*) >= 50
                    THEN AVG(close_price) FILTER (WHERE row_num <= 50)
                    ELSE NULL
                END AS ma_50,
                CASE
                    WHEN COUNT(*) >= 100
                    THEN AVG(close_price) FILTER (WHERE row_num <= 100)
                    ELSE NULL
                END AS ma_100,
                CASE
                    WHEN COUNT(*) >= 150
                    THEN AVG(close_price) FILTER (WHERE row_num <= 150)
                    ELSE NULL
                END AS ma_150,
                CASE
                    WHEN COUNT(*) >= 200
                    THEN AVG(close_price) FILTER (WHERE row_num <= 200)
                    ELSE NULL
                END AS ma_200

            FROM ranked_data
)
        SELECT
            latest_date,
            current_price,
            ma_20,
            current_price > ma_20 AS above_ma_20,
            ma_50,
            current_price > ma_50 AS above_ma_50,
            ma_100,
            current_price > ma_100 AS above_ma_100,
            ma_150,
            current_price > ma_150 AS above_ma_150,
            ma_200,
            current_price > ma_200 AS above_ma_200
        FROM ma;

    """
    values = (
        asset_key,
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(moving_average_query, values)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Request failed")
            return row





def get_daily_price_change(
    source_name: str,
    symbol: str,
    exchange: str,
):

    if not isinstance(source_name, str) or not source_name.strip():
        raise ValueError("source_name must be a non-empty string")
    clean_source_name = source_name.strip()
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string")
    clean_symbol = symbol.strip().upper()
    if not isinstance(exchange, str) or not exchange.strip():
        raise ValueError("exchange must be a non-empty string")
    clean_exchange = exchange.strip().upper()
    asset_key_query = """
            SELECT
                a.asset_key AS asset_key
            FROM market_data.dim_asset a
            JOIN market_data.dim_exchange e
                ON a.exchange_key = e.exchange_key
            WHERE a.source_name = %s
            AND a.symbol = %s
            AND e.exchange_name = %s
    """
    values = (
        clean_source_name,
        clean_symbol,
        clean_exchange,

    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(asset_key_query, values)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Asset not found")
        
    asset_key, = row
    if  asset_key is None:
        raise ValueError("date valitaion failed")
    elif not isinstance(asset_key, int):
        raise ValueError("Failed to recive asset_key")


    daily_price_query = """
        WITH market_prices_with_lag AS (
            SELECT
                d.full_date AS latest_date,
                fd.close_price AS latest_price,
                LAG(d.full_date) OVER (
                    ORDER BY d.full_date ASC
                ) AS previous_date,
                LAG(fd.close_price) OVER (
                    ORDER BY d.full_date ASC
                ) AS previous_close
            FROM market_data.fact_daily_market_price fd
            JOIN market_data.dim_date d
                ON fd.date_key = d.date_key
            WHERE fd.asset_key = %s
        )
        SELECT
            latest_date,
            latest_price,
            previous_date,
            previous_close,
            (latest_price - previous_close) AS daily_change,
            ROUND(((latest_price - previous_close) / previous_close) * 100, 2) AS daily_change_pct
        FROM market_prices_with_lag
        ORDER BY latest_date DESC
        LIMIT 1;
    """
    values = (
        asset_key,
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(daily_price_query, values)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Request failed")

    latest_date,latest_price,previous_date,previous_close,daily_change,daily_change_pct, = row
    if previous_close is None:
        raise ValueError("Not enough rows")
    return row


def get_distance_from_all_time_high(
    source_name: str,
    symbol: str,
    exchange: str,
):

    if not isinstance(source_name, str) or not source_name.strip():
        raise ValueError("source_name must be a non-empty string")
    clean_source_name = source_name.strip()
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string")
    clean_symbol = symbol.strip().upper()
    if not isinstance(exchange, str) or not exchange.strip():
        raise ValueError("exchange must be a non-empty string")
    clean_exchange = exchange.strip().upper()
    asset_key_query = """
            SELECT
                a.asset_key AS asset_key
            FROM market_data.dim_asset a
            JOIN market_data.dim_exchange e
                ON a.exchange_key = e.exchange_key
            WHERE a.source_name = %s
            AND a.symbol = %s
            AND e.exchange_name = %s
    """
    values = (
        clean_source_name,
        clean_symbol,
        clean_exchange,

    )
    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(asset_key_query, values)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Asset not found")
        
    asset_key, = row
    if  asset_key is None:
        raise ValueError("date valitaion failed")
    elif not isinstance(asset_key, int):
        raise ValueError("Failed to recive asset_key")


    daily_price_query = """
        WITH market_prices_with_over_max AS (
            SELECT
                d.full_date AS latest_date,
                fd.close_price AS latest_price,
                MAX(fd.close_price) OVER () AS all_time_high
            FROM market_data.fact_daily_market_price fd
            JOIN market_data.dim_date d
                ON fd.date_key = d.date_key
            WHERE fd.asset_key = %s
        )
        SELECT
            latest_price,
            all_time_high,
            (latest_price - all_time_high) AS distance_from_ath,
            ROUND(((latest_price - all_time_high) / all_time_high) * 100, 2) AS distance_from_ath_pct
        FROM market_prices_with_over_max
        ORDER BY latest_date DESC
        LIMIT 1;
    """
    values = (
        asset_key,
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(daily_price_query, values)
            row = cursor.fetchone()
            if row is None:
                raise ValueError("Request failed")
    return row
def get_rolling_volatility_info(
    source_name: str,
    symbol: str,
    exchange: str,
):

    if not isinstance(source_name, str) or not source_name.strip():
        raise ValueError("source_name must be a non-empty string")
    clean_source_name = source_name.strip()

    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string")
    clean_symbol = symbol.strip().upper()

    if not isinstance(exchange, str) or not exchange.strip():
        raise ValueError("exchange must be a non-empty string")
    clean_exchange = exchange.strip().upper()

    asset_key_query = """
        SELECT
            a.asset_key AS asset_key
        FROM market_data.dim_asset a
        JOIN market_data.dim_exchange e
            ON a.exchange_key = e.exchange_key
        WHERE a.source_name = %s
        AND a.symbol = %s
        AND e.exchange_name = %s
    """

    values = (
        clean_source_name,
        clean_symbol,
        clean_exchange,
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(asset_key_query, values)
            row = cursor.fetchone()

            if row is None:
                raise ValueError("Asset not found")

    asset_key, = row

    if asset_key is None:
        raise ValueError("Asset validation failed")
    elif not isinstance(asset_key, int):
        raise ValueError("Failed to receive asset_key")

    volatility_query = """
        WITH base_data AS (
            SELECT
                d.full_date AS full_date,
                fd.close_price AS close_price
            FROM market_data.fact_daily_market_price fd
            JOIN market_data.dim_date d
                ON fd.date_key = d.date_key
            WHERE fd.asset_key = %s
        ),

        previous_price_data AS (
            SELECT
                full_date,
                close_price,
                LAG(close_price) OVER (
                    ORDER BY full_date ASC
                ) AS previous_close
            FROM base_data
        ),

        returns_data AS (
            SELECT
                full_date,
                close_price,
                CASE
                    WHEN previous_close IS NOT NULL
                    THEN ((close_price - previous_close) / previous_close) * 100
                    ELSE NULL
                END AS daily_return
            FROM previous_price_data
        ),

        volatility_data AS (
            SELECT
                full_date,
                close_price,
                COUNT(daily_return) OVER (
                    ORDER BY full_date ASC
                    ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
                ) AS return_count,
                STDDEV_SAMP(daily_return) OVER (
                    ORDER BY full_date ASC
                    ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
                ) AS rolling_volatility_20
            FROM returns_data
        )

        SELECT
            full_date AS latest_date,
            close_price AS current_price,
            CASE
                WHEN return_count = 20
                THEN ROUND(rolling_volatility_20, 2)
                ELSE NULL
            END AS volatility_20
        FROM volatility_data
        ORDER BY full_date DESC
        LIMIT 1;
    """

    values = (
        asset_key,
    )

    with create_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(volatility_query, values)
            row = cursor.fetchone()

            if row is None:
                raise ValueError("Request failed")

            return row


@dataclass
class MarketAnalytics:
    return_since_date: object
    moving_average_info: object
    daily_change_info: object
    all_time_high_info: object
    volatility_info: object


def get_market_analytics(
    source_name: str,
    symbol: str,
    exchange: str,
    start_date: date,
) -> MarketAnalytics:
    return MarketAnalytics(
        return_since_date=get_return_since_date(
            source_name=source_name,
            symbol=symbol,
            exchange=exchange,
            start_date=start_date,
        ),
        moving_average_info=get_moving_average_info(
            source_name=source_name,
            symbol=symbol,
            exchange=exchange,
        ),
        daily_change_info=get_daily_price_change(
            source_name=source_name,
            symbol=symbol,
            exchange=exchange,
        ),
        all_time_high_info=get_distance_from_all_time_high(
            source_name=source_name,
            symbol=symbol,
            exchange=exchange,
        ),
        volatility_info=get_rolling_volatility_info(
            source_name=source_name,
            symbol=symbol,
            exchange=exchange,
        ),
    )