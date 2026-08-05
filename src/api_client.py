import requests
from datetime import date
from src.config import get_twelve_data_api_key

class TwelveDataNoDataError(Exception):
    pass
class TwelveDataAPIError(Exception):
    pass

class TwelveDataConnectionError(Exception):
    pass
class TwelveDataHTTPError(Exception):
    def __init__(self,status_code: int,message: str,) -> None:
        super().__init__(message)
        self.status_code = status_code

def request_time_series(
    symbol: str,
    interval: str,
    start_date: date,
    end_date: date
) -> dict:
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string")
    if not isinstance(interval, str) or not interval.strip():
        raise ValueError("interval must be a non-empty string")

    api_key = get_twelve_data_api_key()
    url = "https://api.twelvedata.com/time_series"

    params = {
        "symbol": symbol,
        "interval": interval,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "apikey": api_key,
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=10,
        )
    except requests.exceptions.Timeout as error:
        raise TwelveDataConnectionError(
             "Twelve Data request timed out"
        ) from error
    except requests.exceptions.ConnectionError as error:
        raise TwelveDataConnectionError(
             "Could not connect to Twelve Data"
        ) from error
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
            raise TwelveDataNoDataError(provider_message) from None
            
        raise TwelveDataHTTPError(
            status_code=response.status_code,
            message=provider_message,
        ) from None

    try:
        data = response.json()
    except requests.exceptions.JSONDecodeError as error:
        raise TwelveDataAPIError(
            "Twelve Data returned invalid JSON"
        ) from error

    if not isinstance(data, dict):
        raise TwelveDataAPIError("Twelve Data returned an unexpected JSON structure")

    if data.get("status") == "error":
        message = data.get("message","Twelve Data returned an unknown error",)
        raise TwelveDataAPIError(message)

    if data.get("status") != "ok":
        raise TwelveDataAPIError("Twelve Data returned an unexpected status")
    if not isinstance(data.get("meta"), dict) or not isinstance(data.get("values"), list):
        raise TwelveDataAPIError(
            "Twelve Data returned an invalid time-series structure")

    return data