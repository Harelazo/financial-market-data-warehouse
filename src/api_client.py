
import logging
import time
from datetime import date

import requests

from src.config import get_twelve_data_api_key


logger = logging.getLogger(__name__)


class TwelveDataNoDataError(Exception):
    pass


class TwelveDataAPIError(Exception):
    pass


class TwelveDataConnectionError(Exception):
    pass


class TwelveDataHTTPError(Exception):
    def __init__(
        self,
        status_code: int,
        message: str,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code


def request_time_series(
    symbol: str,
    interval: str,
    start_date: date,
    end_date: date,
    max_attempts: int = 3,
    base_delay: float = 1,
) -> dict:
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string")

    if not isinstance(interval, str) or not interval.strip():
        raise ValueError("interval must be a non-empty string")

    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")

    if base_delay < 0:
        raise ValueError("base_delay must not be negative")

    api_key = get_twelve_data_api_key()
    url = "https://api.twelvedata.com/time_series"

    params = {
        "symbol": symbol,
        "interval": interval,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "apikey": api_key,
    }

    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(
                url,
                params=params,
                timeout=10,
            )

        except requests.exceptions.Timeout as error:
            if attempt == max_attempts:
                raise TwelveDataConnectionError(
                    "Twelve Data request timed out"
                ) from error

            delay = base_delay * (2 ** (attempt - 1))

            logger.warning(
                "Twelve Data request timed out; retrying: "
                "symbol=%s attempt=%s/%s delay=%s",
                symbol,
                attempt,
                max_attempts,
                delay,
            )

            time.sleep(delay)
            continue

        except requests.exceptions.ConnectionError as error:
            if attempt == max_attempts:
                raise TwelveDataConnectionError(
                    "Could not connect to Twelve Data"
                ) from error

            delay = base_delay * (2 ** (attempt - 1))

            logger.warning(
                "Twelve Data connection failed; retrying: "
                "symbol=%s attempt=%s/%s delay=%s",
                symbol,
                attempt,
                max_attempts,
                delay,
            )

            time.sleep(delay)
            continue

        try:
            response.raise_for_status()

        except requests.exceptions.HTTPError:
            provider_message = (
                f"Twelve Data returned HTTP {response.status_code}"
            )

            try:
                error_data = response.json()

            except requests.exceptions.JSONDecodeError:
                pass

            else:
                if isinstance(error_data, dict):
                    message = error_data.get("message")

                    if isinstance(message, str) and message.strip():
                        provider_message = message

            if "No data is available" in provider_message:
                raise TwelveDataNoDataError(
                    provider_message
                ) from None

            if (
                is_retryable_http_status(response.status_code)
                and attempt < max_attempts
            ):
                delay = base_delay * (2 ** (attempt - 1))

                logger.warning(
                    "Twelve Data returned retryable HTTP status; retrying: "
                    "symbol=%s status_code=%s attempt=%s/%s delay=%s",
                    symbol,
                    response.status_code,
                    attempt,
                    max_attempts,
                    delay,
                )

                time.sleep(delay)
                continue

            raise TwelveDataHTTPError(
                status_code=response.status_code,
                message=provider_message,
            ) from None

        break

    try:
        data = response.json()

    except requests.exceptions.JSONDecodeError as error:
        raise TwelveDataAPIError(
            "Twelve Data returned invalid JSON"
        ) from error

    if not isinstance(data, dict):
        raise TwelveDataAPIError(
            "Twelve Data returned an unexpected JSON structure"
        )

    if data.get("status") == "error":
        message = data.get(
            "message",
            "Twelve Data returned an unknown error",
        )

        raise TwelveDataAPIError(message)

    if data.get("status") != "ok":
        raise TwelveDataAPIError(
            "Twelve Data returned an unexpected status"
        )

    if (
        not isinstance(data.get("meta"), dict)
        or not isinstance(data.get("values"), list)
    ):
        raise TwelveDataAPIError(
            "Twelve Data returned an invalid time-series structure"
        )

    return data


def is_retryable_http_status(status_code):
    retryable_status_codes = {
        429,
        500,
        502,
        503,
        504,
    }

    return status_code in retryable_status_codes
