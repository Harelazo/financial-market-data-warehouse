from datetime import date, timedelta
from src.incremental import build_extraction_plan
import pytest






def test_build_extraction_plan_returns_full_plan_when_state_is_missing() -> None:

    last_successful_date=None
    full_load_start_date = date(2021, 1, 1)
    end_date = date(2026, 7, 28)
    overlap_days = 3


    result = build_extraction_plan(last_successful_date, full_load_start_date,end_date,overlap_days)

    assert result.load_type == "full"
    assert result.start_date == full_load_start_date
    assert result.end_date == end_date
    assert result.should_extract is True



def test_build_extraction_plan_starts_after_watermark_without_overlap() -> None:

    last_successful_date = date(2026, 7, 22)
    full_load_start_date = date(2021, 1, 1)
    end_date = date(2026, 7, 28)
    overlap_days = 0


    result = build_extraction_plan(last_successful_date, full_load_start_date,end_date,overlap_days)

    assert result.load_type == "incremental"
    assert result.start_date == last_successful_date + timedelta(days=1)
    assert result.end_date == end_date
    assert result.should_extract is True

def test_build_extraction_plan_next_date_bigger_than_end_date() -> None:

    last_successful_date = date(2026, 7, 28)
    full_load_start_date = date(2026, 7, 28)
    end_date = date(2026, 7, 28)
    overlap_days = 0

    result = build_extraction_plan(last_successful_date, full_load_start_date,end_date,overlap_days)

    assert result.load_type == "incremental"
    assert result.start_date == last_successful_date + timedelta(days=1)
    assert result.end_date == end_date
    assert result.should_extract is False

def test_build_extraction_plan_starts_before_watermark_with_overlap() -> None:

    last_successful_date = date(2026, 7, 22)
    full_load_start_date = date(2021, 1, 1)
    end_date = date(2026, 7, 28)
    overlap_days = 2


    result = build_extraction_plan(last_successful_date, full_load_start_date,end_date,overlap_days)

    assert result.load_type == "incremental"
    assert result.start_date == last_successful_date - timedelta(days=2)
    assert result.end_date == end_date
    assert result.should_extract is True


def test_build_extraction_plan_rejects_negative_overlap() -> None:

    last_successful_date = date(2026, 7, 22)
    full_load_start_date = date(2021, 1, 1)
    end_date = date(2026, 7, 28)
    overlap_days = -1


    with pytest.raises(ValueError):
        build_extraction_plan(last_successful_date, full_load_start_date,end_date,overlap_days)