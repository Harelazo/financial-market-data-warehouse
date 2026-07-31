from dataclasses import dataclass
from datetime import date, timedelta

@dataclass(frozen=True)
class ExtractionPlan:
    load_type: str
    start_date: date
    end_date: date
    should_extract: bool



def build_extraction_plan(last_successful_date: date | None,full_load_start_date: date,end_date: date, overlap_days: int,) -> ExtractionPlan:

    if overlap_days <0:
        raise ValueError("overlap_days cannot be negative")
    should_extract = True

    if last_successful_date is None:
        return ExtractionPlan(
                load_type= "full",
                start_date= full_load_start_date,
                end_date= end_date,
                should_extract= should_extract
        )
    elif  overlap_days >0:
        next_date = last_successful_date - timedelta(days=overlap_days)
        return ExtractionPlan(
                load_type= "incremental",
                start_date= next_date,
                end_date= end_date,
                should_extract= should_extract

        )
    else:
        next_date = last_successful_date + timedelta(days=1)
        if next_date > end_date:
            should_extract = False

        return ExtractionPlan(
                load_type= "incremental",
                start_date= next_date,
                end_date= end_date,
                should_extract= should_extract

        )


