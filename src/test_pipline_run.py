from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class PipelineRunStart:
    run_type: str
    requested_assets: tuple[str, ...]
    started_at: datetime





pipeline_test = PipelineRunStart(run_type="initial", requested_assets=("AAPL",), started_at=datetime.now(timezone.utc),)

