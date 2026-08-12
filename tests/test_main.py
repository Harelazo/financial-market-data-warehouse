#     pytest tests/test_main.py -v


from datetime import datetime, timezone, date
from unittest.mock import Mock, ANY
import pytest
import src.main as main_module
from src.incremental import ExtractionPlan
from src.api_client import(
    TwelveDataNoDataError
)

from src.database import (
    start_pipeline_run,
    save_pipeline_state,
    get_pipeline_state,
)

def test_main_successful_pipeline_run(monkeypatch):
    extraction_plan = ExtractionPlan(
        load_type="full",
        start_date=date(2021, 1, 1),
        end_date=date(2026, 8, 12),
        should_extract=True,
    )

    api_response = {
        "status": "ok",
        "meta": {
            "symbol": "AAPL",
        },
        "values": [
            {"datetime": "2026-08-11"},
            {"datetime": "2026-08-10"},
        ],
    }

    records = [
        Mock(source_name="twelve_data"),
        Mock(source_name="twelve_data"),
    ]

    latest_stored_date = date(2026, 8, 11)
    run_id = 123

    check_database_connection_mock = Mock(return_value=True)
    initialize_database_mock = Mock()
    get_pipeline_state_mock = Mock(return_value=None)

    build_extraction_plan_mock = Mock(return_value=extraction_plan)
    start_pipeline_run_mock = Mock(return_value=run_id)

    request_time_series_mock = Mock(return_value=api_response)

    store_raw_response_mock = Mock(return_value="fake_raw.json")
    build_raw_metadata_path_mock = Mock(return_value="fake_metadata.json")

    load_raw_response_mock = Mock(
        side_effect=[
            api_response,
            {"captured_at": "fake"},
        ]
    )

    transform_mock = Mock(return_value=records)
    validate_mock = Mock(return_value=[])

    load_market_price_records_mock = Mock(return_value=(2, 0))
    load_warehouse_mock = Mock()

    get_latest_market_price_date_mock = Mock(
        return_value=latest_stored_date
    )

    save_pipeline_state_mock = Mock()
    mark_success_mock = Mock()
    mark_failed_mock = Mock()

    monkeypatch.setattr(
        main_module,
        "check_database_connection",
        check_database_connection_mock,
    )
    monkeypatch.setattr(
        main_module,
        "initialize_database",
        initialize_database_mock,
    )
    monkeypatch.setattr(
        main_module,
        "get_pipeline_state",
        get_pipeline_state_mock,
    )
    monkeypatch.setattr(
        main_module,
        "build_extraction_plan",
        build_extraction_plan_mock,
    )
    monkeypatch.setattr(
        main_module,
        "start_pipeline_run",
        start_pipeline_run_mock,
    )
    monkeypatch.setattr(
        main_module,
        "request_time_series",
        request_time_series_mock,
    )
    monkeypatch.setattr(
        main_module,
        "store_raw_response",
        store_raw_response_mock,
    )
    monkeypatch.setattr(
        main_module,
        "load_raw_response",
        load_raw_response_mock,
    )
    monkeypatch.setattr(
        main_module,
        "build_raw_metadata_path",
        build_raw_metadata_path_mock,
    )
    monkeypatch.setattr(
        main_module,
        "transform_time_series_response",
        transform_mock,
    )
    monkeypatch.setattr(
        main_module,
        "validate_market_price_records",
        validate_mock,
    )
    monkeypatch.setattr(
        main_module,
        "load_market_price_records",
        load_market_price_records_mock,
    )
    monkeypatch.setattr(
        main_module,
        "load_market_price_warehouse_records",
        load_warehouse_mock,
    )
    monkeypatch.setattr(
        main_module,
        "get_latest_market_price_date",
        get_latest_market_price_date_mock,
    )
    monkeypatch.setattr(
        main_module,
        "save_pipeline_state",
        save_pipeline_state_mock,
    )
    monkeypatch.setattr(
        main_module,
        "mark_pipeline_run_success",
        mark_success_mock,
    )
    monkeypatch.setattr(
        main_module,
        "mark_pipeline_run_failed",
        mark_failed_mock,
    )

    main_module.main()

    load_warehouse_mock.assert_called_once_with(records)

    save_pipeline_state_mock.assert_called_once_with(
        source_name="twelve_data",
        symbol="AAPL",
        interval="1day",
        last_successful_date=latest_stored_date,
        last_successful_run_id=run_id,
        updated_at=ANY,
    )

    mark_success_mock.assert_called_once_with(
        run_id=run_id,
        finished_at=ANY,
        rows_extracted=2,
        rows_inserted=2,
        rows_updated=0,
        rows_rejected=0,
    )

    mark_failed_mock.assert_not_called()


def test_main_failure_does_not_advance_state(monkeypatch):
    extraction_plan = ExtractionPlan(
        load_type="full",
        start_date=date(2021, 1, 1),
        end_date=date(2026, 8, 12),
        should_extract=True,
    )

    api_response = {
        "status": "ok",
        "meta": {
            "symbol": "AAPL",
        },
        "values": [
            {"datetime": "2026-08-11"},
            {"datetime": "2026-08-10"},
        ],
    }

    records = [
        Mock(source_name="twelve_data"),
        Mock(source_name="twelve_data"),
    ]

    latest_stored_date = date(2026, 8, 11)
    run_id = 123

    check_database_connection_mock = Mock(return_value=True)
    initialize_database_mock = Mock()
    get_pipeline_state_mock = Mock(return_value=None)

    build_extraction_plan_mock = Mock(return_value=extraction_plan)
    start_pipeline_run_mock = Mock(return_value=run_id)

    request_time_series_mock = Mock(return_value=api_response)

    store_raw_response_mock = Mock(return_value="fake_raw.json")
    build_raw_metadata_path_mock = Mock(return_value="fake_metadata.json")

    load_raw_response_mock = Mock(
        side_effect=[
            api_response,
            {"captured_at": "fake"},
        ]
    )

    transform_mock = Mock(return_value=records)
    validate_mock = Mock(return_value=[])

    load_market_price_records_mock = Mock(
        side_effect=RuntimeError("staging load failed")
    )
    load_warehouse_mock = Mock()

    get_latest_market_price_date_mock = Mock(
        return_value=latest_stored_date
    )

    save_pipeline_state_mock = Mock()
    mark_success_mock = Mock()
    mark_failed_mock = Mock()

    monkeypatch.setattr(
        main_module,
        "check_database_connection",
        check_database_connection_mock,
    )
    monkeypatch.setattr(
        main_module,
        "initialize_database",
        initialize_database_mock,
    )
    monkeypatch.setattr(
        main_module,
        "get_pipeline_state",
        get_pipeline_state_mock,
    )
    monkeypatch.setattr(
        main_module,
        "build_extraction_plan",
        build_extraction_plan_mock,
    )
    monkeypatch.setattr(
        main_module,
        "start_pipeline_run",
        start_pipeline_run_mock,
    )
    monkeypatch.setattr(
        main_module,
        "request_time_series",
        request_time_series_mock,
    )
    monkeypatch.setattr(
        main_module,
        "store_raw_response",
        store_raw_response_mock,
    )
    monkeypatch.setattr(
        main_module,
        "load_raw_response",
        load_raw_response_mock,
    )
    monkeypatch.setattr(
        main_module,
        "build_raw_metadata_path",
        build_raw_metadata_path_mock,
    )
    monkeypatch.setattr(
        main_module,
        "transform_time_series_response",
        transform_mock,
    )
    monkeypatch.setattr(
        main_module,
        "validate_market_price_records",
        validate_mock,
    )
    monkeypatch.setattr(
        main_module,
        "load_market_price_records",
        load_market_price_records_mock,
    )
    monkeypatch.setattr(
        main_module,
        "load_market_price_warehouse_records",
        load_warehouse_mock,
    )
    monkeypatch.setattr(
        main_module,
        "get_latest_market_price_date",
        get_latest_market_price_date_mock,
    )
    monkeypatch.setattr(
        main_module,
        "save_pipeline_state",
        save_pipeline_state_mock,
    )
    monkeypatch.setattr(
        main_module,
        "mark_pipeline_run_success",
        mark_success_mock,
    )
    monkeypatch.setattr(
        main_module,
        "mark_pipeline_run_failed",
        mark_failed_mock,
    )

    with pytest.raises(RuntimeError):
        main_module.main()

    mark_failed_mock.assert_called_once_with(
                run_id=run_id,
                finished_at=ANY,
                error_message="staging load failed",
                rows_extracted=2,
                rows_inserted=0,
                rows_updated=0,
                rows_rejected=0,
    )
    mark_success_mock.assert_not_called()
    save_pipeline_state_mock.assert_not_called()
    load_warehouse_mock.assert_not_called()



def test_main_no_data_marks_run_success_without_advancing_state(monkeypatch):
    extraction_plan = ExtractionPlan(
        load_type="full",
        start_date=date(2021, 1, 1),
        end_date=date(2026, 8, 12),
        should_extract=True,
    )

    api_response = {
    }

    records = [
        Mock(source_name="twelve_data"),
        Mock(source_name="twelve_data"),
    ]

    latest_stored_date = date(2026, 8, 11)
    run_id = 123

    check_database_connection_mock = Mock(return_value=True)
    initialize_database_mock = Mock()
    get_pipeline_state_mock = Mock(return_value=None)

    build_extraction_plan_mock = Mock(return_value=extraction_plan)
    start_pipeline_run_mock = Mock(return_value=run_id)

    request_time_series_mock = Mock(side_effect=TwelveDataNoDataError("No data is available"))
    store_raw_response_mock = Mock(return_value="fake_raw.json")
    build_raw_metadata_path_mock = Mock(return_value="fake_metadata.json")

    load_raw_response_mock = Mock(
        side_effect=[
            api_response,
            {"captured_at": "fake"},
        ]
    )

    transform_mock = Mock(return_value=records)
    validate_mock = Mock(return_value=[])

    load_market_price_records_mock = Mock()
    load_warehouse_mock = Mock()

    get_latest_market_price_date_mock = Mock(
        return_value=latest_stored_date
    )

    save_pipeline_state_mock = Mock()
    mark_success_mock = Mock()
    mark_failed_mock = Mock()

    monkeypatch.setattr(
        main_module,
        "check_database_connection",
        check_database_connection_mock,
    )
    monkeypatch.setattr(
        main_module,
        "initialize_database",
        initialize_database_mock,
    )
    monkeypatch.setattr(
        main_module,
        "get_pipeline_state",
        get_pipeline_state_mock,
    )
    monkeypatch.setattr(
        main_module,
        "build_extraction_plan",
        build_extraction_plan_mock,
    )
    monkeypatch.setattr(
        main_module,
        "start_pipeline_run",
        start_pipeline_run_mock,
    )
    monkeypatch.setattr(
        main_module,
        "request_time_series",
        request_time_series_mock,
    )
    monkeypatch.setattr(
        main_module,
        "store_raw_response",
        store_raw_response_mock,
    )
    monkeypatch.setattr(
        main_module,
        "load_raw_response",
        load_raw_response_mock,
    )
    monkeypatch.setattr(
        main_module,
        "build_raw_metadata_path",
        build_raw_metadata_path_mock,
    )
    monkeypatch.setattr(
        main_module,
        "transform_time_series_response",
        transform_mock,
    )
    monkeypatch.setattr(
        main_module,
        "validate_market_price_records",
        validate_mock,
    )
    monkeypatch.setattr(
        main_module,
        "load_market_price_records",
        load_market_price_records_mock,
    )
    monkeypatch.setattr(
        main_module,
        "load_market_price_warehouse_records",
        load_warehouse_mock,
    )
    monkeypatch.setattr(
        main_module,
        "get_latest_market_price_date",
        get_latest_market_price_date_mock,
    )
    monkeypatch.setattr(
        main_module,
        "save_pipeline_state",
        save_pipeline_state_mock,
    )
    monkeypatch.setattr(
        main_module,
        "mark_pipeline_run_success",
        mark_success_mock,
    )
    monkeypatch.setattr(
        main_module,
        "mark_pipeline_run_failed",
        mark_failed_mock,
    )

    main_module.main()

    mark_success_mock.assert_called_once_with(
        run_id=run_id,
        finished_at=ANY,
        rows_extracted=0,
        rows_inserted=0,
        rows_updated=0,
        rows_rejected=0,
    )
    mark_failed_mock.assert_not_called()
    save_pipeline_state_mock.assert_not_called()
    load_market_price_records_mock.assert_not_called()
    load_warehouse_mock.assert_not_called()
    store_raw_response_mock.assert_not_called()


def test_main_no_work_skips_extraction(monkeypatch):
    extraction_plan = ExtractionPlan(
        load_type="full",
        start_date=date(2021, 1, 1),
        end_date=date(2026, 8, 12),
        should_extract=False,
    )

    run_id = 123

    check_database_connection_mock = Mock(return_value=True)
    initialize_database_mock = Mock()
    get_pipeline_state_mock = Mock(return_value=None)

    build_extraction_plan_mock = Mock(return_value=extraction_plan)
    request_time_series_mock = Mock()
    start_pipeline_run_mock = Mock(return_value=run_id)

    save_pipeline_state_mock = Mock()
    mark_success_mock = Mock()
    mark_failed_mock = Mock()

    monkeypatch.setattr(
        main_module,
        "check_database_connection",
        check_database_connection_mock,
    )
    monkeypatch.setattr(
        main_module,
        "initialize_database",
        initialize_database_mock,
    )
    monkeypatch.setattr(
        main_module,
        "get_pipeline_state",
        get_pipeline_state_mock,
    )
    monkeypatch.setattr(
        main_module,
        "build_extraction_plan",
        build_extraction_plan_mock,
    )
    monkeypatch.setattr(
        main_module,
        "request_time_series",
        request_time_series_mock,
    )
    monkeypatch.setattr(
        main_module,
        "start_pipeline_run",
        start_pipeline_run_mock,
    )
    monkeypatch.setattr(
        main_module,
        "save_pipeline_state",
        save_pipeline_state_mock,
    )
    monkeypatch.setattr(
        main_module,
        "mark_pipeline_run_success",
        mark_success_mock,
    )
    monkeypatch.setattr(
        main_module,
        "mark_pipeline_run_failed",
        mark_failed_mock,
    )

    main_module.main()

    mark_success_mock.assert_called_once_with(
        run_id=run_id,
        finished_at=ANY,
        rows_extracted=0,
        rows_inserted=0,
        rows_updated=0,
        rows_rejected=0,
    )
    request_time_series_mock.assert_not_called()
    save_pipeline_state_mock.assert_not_called()
    mark_failed_mock.assert_not_called()

def test_pipeline_state_cannot_move_backwards(test_database):
    source_name = "test_source"
    symbol = "TEST"
    interval = "1day"

    current_date = date(2026, 8, 11)
    older_date = date(2026, 8, 9)

    first_run_id = start_pipeline_run(
        run_type="full",
        requested_assets=(symbol,),
        started_at=datetime.now(timezone.utc),
    )

    save_pipeline_state(
        source_name=source_name,
        symbol=symbol,
        interval=interval,
        last_successful_date=current_date,
        last_successful_run_id=first_run_id,
        updated_at=datetime.now(timezone.utc),
    )

    state_before = get_pipeline_state(
        source_name=source_name,
        symbol=symbol,
        interval=interval,
    )

    assert state_before is not None
    assert state_before.last_successful_date == current_date

    second_run_id = start_pipeline_run(
        run_type="incremental",
        requested_assets=(symbol,),
        started_at=datetime.now(timezone.utc),
    )

    with pytest.raises(RuntimeError):
        save_pipeline_state(
            source_name=source_name,
            symbol=symbol,
            interval=interval,
            last_successful_date=older_date,
            last_successful_run_id=second_run_id,
            updated_at=datetime.now(timezone.utc),
        )

    state_after = get_pipeline_state(
        source_name=source_name,
        symbol=symbol,
        interval=interval,
    )

    assert state_after is not None
    assert state_after.last_successful_date == current_date
    assert state_after.last_successful_run_id == first_run_id