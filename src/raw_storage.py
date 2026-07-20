from pathlib import Path
from datetime import datetime, timezone
import json


def save_raw_response(data: dict,file_path: Path,) -> Path:
    file_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with file_path.open(
        mode="x",
        encoding="utf-8",
    ) as file:
        json.dump(
            data,
            file,
            indent=2,
        )
    return file_path

def validate_filename_component(
    value: str,
) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            "filename component must be a non-empty string"
        )

    cleaned_value = value.strip()
    allowed_special_characters = {"_", "-", "."}

    if not all(
        character.isalnum()
        or character in allowed_special_characters
        for character in cleaned_value
    ):
        raise ValueError(
            "filename component contains unsafe characters"
        )

    return cleaned_value

def build_raw_filename(
    symbol: str,
    interval: str,
    captured_at: datetime,
) -> str:
    validated_symbol = validate_filename_component(symbol)
    validated_interval = validate_filename_component(interval)
    timestamp = captured_at.strftime("%Y%m%dT%H%M%S%fZ")
    filename = f"{validated_symbol}_{validated_interval}_{timestamp}.json"

    return filename

def build_raw_file_path(symbol: str,interval: str,) -> Path:
    captured_at = datetime.now(timezone.utc)
    filename = build_raw_filename(symbol, interval, captured_at)
    parent_path = Path("data/raw")
    return (
        parent_path
        / captured_at.strftime("%Y")
        / captured_at.strftime("%m")
        / captured_at.strftime("%d")
        / filename
    )



def store_raw_response(data: dict,symbol: str,interval: str,) -> Path:
    full_file_path =  build_raw_file_path(symbol, interval)
    saved_file_path = save_raw_response(data,full_file_path)
    return saved_file_path



def load_raw_response(file_path: Path,) -> dict:
    with file_path.open(
        mode="r",
        encoding="utf-8",
    ) as file:
        response = json.load(file)

    return response