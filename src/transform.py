from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

@dataclass
class MarketPriceRecord:
    source_name: str
    symbol: str
    interval: str
    currency: str
    exchange: str
    price_date: date
    open_price: Decimal
    high_price: Decimal
    low_price: Decimal
    close_price: Decimal
    volume: int
    captured_at: datetime
    raw_file_path: str

def parse_price_date(value: str) -> date:
    return date.fromisoformat(value)

def parse_price(value: str) -> Decimal:
    return Decimal(value)

def parse_volume(value: str) -> int:
    return int(value)

def parse_captured_at(value: str) -> datetime:

    return datetime.fromisoformat(value)

def transform_observation(
    observation: dict,
    source_name: str,
    symbol: str,
    interval: str,
    currency: str,
    exchange: str,
    captured_at: datetime,
    raw_file_path: str
) -> MarketPriceRecord:
    return MarketPriceRecord (
        source_name = source_name,
        symbol = symbol,
        interval = interval,
        currency = currency, 
        exchange  = exchange,
        price_date =  parse_price_date (observation["datetime"]),
        open_price =  parse_price (observation["open"])  ,   
        high_price =  parse_price (observation["high"])  , 
        low_price =  parse_price (observation["low"])   ,   
        close_price =  parse_price (observation["close"]),   
        volume =  parse_volume (observation["volume"]),
        captured_at = captured_at,
        raw_file_path = raw_file_path
    )

def transform_time_series_response(
    data: dict,
    ingestion_metadata: dict,
) -> list[MarketPriceRecord]:
    metadata = data["meta"]
    observations = data["values"]
    source_name = ingestion_metadata["source"]
    captured_at = parse_captured_at(ingestion_metadata["captured_at"])
    raw_file_path = ingestion_metadata["raw_file_path"]
    records: list[MarketPriceRecord] = []
    for observation in observations:
        temp_market_price = transform_observation(
            observation= observation,
            source_name= source_name,
            symbol = metadata["symbol"],
            interval = metadata["interval"],
            currency = metadata["currency"],
            exchange = metadata["exchange"],
            captured_at = captured_at,
            raw_file_path = raw_file_path,
        )
        records.append(temp_market_price)
    
    return records
