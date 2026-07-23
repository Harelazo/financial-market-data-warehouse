import os

from dotenv import load_dotenv
from dataclasses import dataclass

load_dotenv()


def get_twelve_data_api_key() -> str:
    value = os.getenv("TWELVE_DATA_API_KEY")

    if not value:
        raise RuntimeError(
            "Missing required environment variable: TWELVE_DATA_API_KEY"
        )

    return value


@dataclass(frozen=True)
class PostgresSettings:
    host: str
    port: int
    dbname: str
    user: str
    password: str

def get_postgres_settings() -> PostgresSettings:
    required_vars = [
        "POSTGRES_HOST",
        "POSTGRES_PORT",
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
    ]
    missing_vars =[]
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)

    if missing_vars:
        raise RuntimeError(f"Missing required environment variables: {missing_vars}")
    try:
       int_port = int(os.getenv("POSTGRES_PORT"))
    except (ValueError, TypeError):
        raise RuntimeError("POSTGRES_PORT must be a valid integer")

    return PostgresSettings (
            host = os.getenv("POSTGRES_HOST"),
            port = int_port,
            dbname = os.getenv("POSTGRES_DB"),
            user = os.getenv("POSTGRES_USER"),
            password = os.getenv("POSTGRES_PASSWORD")
    )









