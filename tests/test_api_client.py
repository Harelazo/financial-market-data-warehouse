#     pytest tests/test_api_client.py -v


from datetime import date
import requests
import pytest
import time
from src.api_client import(
 TwelveDataAPIError,
 request_time_series,
TwelveDataHTTPError,
TwelveDataConnectionError
)
def test_request_time_series_retries_timeout_then_succeeds(
    monkeypatch,
) -> None:
    call_count = 0

    expected_data = {
        "status": "ok",
        "meta": {},
        "values": [],
    }

    class FakeResponse:
        status_code = 200

        def raise_for_status(self) -> None:
            pass

        def json(self) -> dict:
            return expected_data

    def fake_get(*args, **kwargs):
        nonlocal call_count

        call_count += 1

        if call_count < 3:
            raise requests.exceptions.Timeout

        return FakeResponse()

    monkeypatch.setattr(
        requests,
        "get",
        fake_get,
    )

    result = request_time_series(
        symbol="AAPL",
        interval="1day",
        start_date=date(2025, 1, 1),
        end_date=date(2025, 1, 10),
        max_attempts=3,
        base_delay=0,
    )

    assert result == expected_data
    assert call_count == 3


def test_request_time_series_retries_http_503_then_succeeds(
    monkeypatch,
    caplog,
) -> None:
    call_count = 0

    expected_data = {
        "status": "ok",
        "meta": {},
        "values": [],
    }

    class FakeErrorResponse:
        status_code = 503

        def raise_for_status(self) -> None:
            raise requests.exceptions.HTTPError

        def json(self) -> dict:
            return {
                "message": "Service Unavailable",
            }

    class FakeSuccessResponse:
        status_code = 200

        def raise_for_status(self) -> None:
            pass

        def json(self) -> dict:
            return expected_data

    def fake_get(*args, **kwargs):
        nonlocal call_count
        call_count += 1

        if call_count == 1:
            return FakeErrorResponse()

        return FakeSuccessResponse()

    monkeypatch.setattr(
        requests,
        "get",
        fake_get,
    )

    result = request_time_series(
        symbol="AAPL",
        interval="1day",
        start_date=date(2025, 1, 1),
        end_date=date(2025, 1, 10),
        max_attempts=3,
        base_delay=0,
    )

    assert len(caplog.records) == 1

    record = caplog.records[0]

    assert record.levelname == "WARNING"
    assert "retryable HTTP status" in record.getMessage()
    assert "symbol=AAPL" in record.getMessage()
    assert "status_code=503" in record.getMessage()
    assert "attempt=1/3" in record.getMessage()

    assert result == expected_data
    assert call_count == 2

def test_request_time_series_does_not_retry_http_401(
    monkeypatch,
    caplog,
) -> None:
    call_count = 0

    class FakeResponse:
        status_code = 401

        def raise_for_status(self) -> None:
            raise requests.exceptions.HTTPError

        def json(self) -> dict:
            return {
                "message": "Unauthorized",
            }

    def fake_get(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        return FakeResponse()

    monkeypatch.setattr(
        requests,
        "get",
        fake_get,
    )

    with pytest.raises(TwelveDataHTTPError) as error_info:
        request_time_series(
            symbol="AAPL",
            interval="1day",
            start_date=date(2025, 1, 1),
            end_date=date(2025, 1, 10),
            max_attempts=3,
            base_delay=0,
        )

    assert len(caplog.records) == 0
    assert error_info.value.status_code == 401
    assert call_count == 1
    
def test_request_time_series_raises_after_all_timeout_attempts(
    monkeypatch,
) -> None:
    call_count = 0

    def fake_get(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        raise requests.exceptions.Timeout

    monkeypatch.setattr(
        requests,
        "get",
        fake_get,
    )

    with pytest.raises(TwelveDataConnectionError):
        request_time_series(
            symbol="AAPL",
            interval="1day",
            start_date=date(2025, 1, 1),
            end_date=date(2025, 1, 10),
            max_attempts=3,
            base_delay=0,
        )

    assert call_count == 3



def test_request_time_series_delay_validation(
    monkeypatch,
) -> None:
    call_count = 0
    sleep_calls = []

    def fake_sleep(seconds):
        sleep_calls.append(seconds)

    def fake_get(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        raise requests.exceptions.Timeout

    monkeypatch.setattr(
        requests,
        "get",
        fake_get,
    )
    monkeypatch.setattr(
        time,
        "sleep",
        fake_sleep,
    )

    with pytest.raises(TwelveDataConnectionError):
        request_time_series(
            symbol="AAPL",
            interval="1day",
            start_date=date(2025, 1, 1),
            end_date=date(2025, 1, 10),
            max_attempts=4,
            base_delay=1,
        )

    assert call_count == 4
    assert sleep_calls == [1, 2, 4]