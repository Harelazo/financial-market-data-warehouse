# tests/conftest.py

import pytest
from src.database import initialize_database, create_connection

@pytest.fixture
def test_database(monkeypatch):
    monkeypatch.setenv(
        "POSTGRES_DB",
        "financial_market_test_db",
    )

    initialize_database()

    def delete_test_records() -> None:
        delete_query = """
                TRUNCATE TABLE 
                    market_data.daily_prices,
                    market_data.fact_daily_market_price,
                    market_data.dim_asset,
                    market_data.dim_exchange
                RESTART IDENTITY CASCADE;
        """

        with create_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(delete_query)

    delete_test_records()

    yield

    delete_test_records()
