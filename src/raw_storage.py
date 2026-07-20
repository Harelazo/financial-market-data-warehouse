from pathlib import Path
from datetime import datetime, timezone
import json

def save_raw_response(
    data: dict,
    file_path: Path,
) -> Path:
    if file_path.exists():
        raise FileExistsError(
            f"raw file already exists: {file_path}"
        )

    temporary_path = file_path.with_suffix(
        file_path.suffix + ".tmp"
    )

    temporary_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    try:
        with temporary_path.open(
            mode="x",
            encoding="utf-8",
        ) as file:
            json.dump(
                data,
                file,
                indent=2,
            )

        temporary_path.replace(file_path)

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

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

def build_raw_file_path(
    symbol: str,
    interval: str,
    captured_at: datetime,
) -> Path:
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
    captured_at = datetime.now(timezone.utc)
    full_file_path =  build_raw_file_path(symbol, interval,captured_at)
    saved_file_path = save_raw_response(data,full_file_path)
    store_raw_metadata (symbol, interval,captured_at,saved_file_path)
    return saved_file_path



def load_raw_response(file_path: Path,) -> dict:
    with file_path.open(
        mode="r",
        encoding="utf-8",
    ) as file:
        response = json.load(file)
    if not isinstance(response, dict):
        raise ValueError("raw response file must contain a JSON object")

    return response



def build_raw_metadata(symbol: str,interval: str,captured_at: datetime,raw_file_path: Path,) -> dict:
    validated_symbol = validate_filename_component(symbol)
    validated_interval = validate_filename_component(interval)
    time_str = captured_at.isoformat()
    file_path  = raw_file_path.as_posix()

    raw_metadata_dict = {
    "source": "twelve_data",
    "endpoint": "time_series",
    "symbol": validated_symbol,
    "interval": validated_interval,
    "captured_at": time_str,
    "raw_file_path": file_path
}
    return raw_metadata_dict



def build_raw_metadata_path(raw_file_path: Path,) -> Path:
    metadata_filename = f"{raw_file_path.stem}.metadata.json"
    metadata_path = raw_file_path.with_name(metadata_filename)
    return metadata_path

def store_raw_metadata(
    symbol: str,
    interval: str,
    captured_at: datetime,
    raw_file_path: Path,
) -> Path:
    raw_metadata_dict = build_raw_metadata(symbol, interval, captured_at, raw_file_path)
    metadata_file_path = build_raw_metadata_path(raw_file_path)
    saved_file_path = save_raw_response(raw_metadata_dict,metadata_file_path)
    return saved_file_path






