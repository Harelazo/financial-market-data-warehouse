````markdown
# DAILY_REPORT.md

## Date

2026-07-20

## Project

Project 3 — Financial Market Data Warehouse

## Completed Today

### Sprint 4 — Raw Data Layer

Created:

```text
src/raw_storage.py
````

Implemented:

```python
save_raw_response(
    data: dict,
    file_path: Path,
) -> Path
```

```python
validate_filename_component(
    value: str,
) -> str
```

```python
build_raw_filename(
    symbol: str,
    interval: str,
    captured_at: datetime,
) -> str
```

```python
build_raw_file_path(
    symbol: str,
    interval: str,
) -> Path
```

```python
store_raw_response(
    data: dict,
    symbol: str,
    interval: str,
) -> Path
```

```python
load_raw_response(
    file_path: Path,
) -> dict
```

## Current Raw Storage Behavior

A successful validated API response is now:

```text
requested from Twelve Data
→ returned as a raw Python dict
→ saved as JSON
→ loaded again for replay
```

Raw files are stored under:

```text
data/raw/YYYY/MM/DD/
```

Example:

```text
data/raw/2026/07/20/AAPL_1day_20260720T141530123456Z.json
```

File names include:

* symbol
* interval
* UTC timestamp
* microseconds
* `Z` suffix indicating UTC

Raw files are opened with:

```python
mode="x"
```

This prevents an existing raw file from being overwritten.

Required parent directories are created automatically with:

```python
mkdir(
    parents=True,
    exist_ok=True,
)
```

## Filename Safety

`symbol` and `interval` are validated before being inserted into a file name.

Allowed characters:

```text
letters
numbers
_
-
.
```

Invalid or unsafe values raise `ValueError`.

This protects the storage path from accidental separators and path traversal values such as:

```text
../
/
```

## Replay Verification

The complete flow was tested successfully:

```text
API response
→ save JSON
→ load JSON
→ compare with original dict
```

Verified result:

```text
Replay matches original: True
```

The generated raw JSON file was confirmed on disk.

## Key Lessons

* The Raw Layer preserves source data before transformation.
* Raw preservation supports replayability, debugging and auditability.
* `json.dump()` serializes Python data into a JSON file.
* `json.load()` deserializes JSON back into Python data.
* `Path.parent` returns all path components before the final name.
* `Path.open()` uses the complete path to create or open the file.
* `mkdir(parents=True, exist_ok=True)` creates missing directory trees safely.
* `mode="x"` prevents silent overwriting.
* One logical storage event should use one captured timestamp.
* UTC makes pipeline timestamps consistent across machines and environments.
* Microseconds reduce file-name collisions.
* External values must be validated before being used in file paths.
* Type hints guide static analysis but do not always require duplicate runtime checks.

## Current Architecture

```text
src/main.py
    ↓
src/api_client.py
    ├── src/config.py
    └── Twelve Data API
    ↓
validated raw dict
    ↓
src/raw_storage.py
    ↓
data/raw/YYYY/MM/DD/*.json
    ↓
load_raw_response()
    ↓
replayable raw dict
```

## Next Session

Continue Sprint 4 — Raw Data Layer.

Likely remaining topics:

* raw metadata and storage contract
* whether metadata should be embedded or stored separately
* stronger loading validation
* safe or atomic file writing
* deciding which raw files belong in Git
* small sanitized replay fixture
* final Sprint 4 review

Do not begin transformation, Pandas, PostgreSQL or incremental loading yet.

```
```
