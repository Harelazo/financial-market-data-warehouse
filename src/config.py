import os

from dotenv import load_dotenv


load_dotenv()


def get_twelve_data_api_key() -> str:
    value = os.getenv("TWELVE_DATA_API_KEY")

    if not value:
        raise RuntimeError(
            "Missing required environment variable: TWELVE_DATA_API_KEY"
        )

    return value