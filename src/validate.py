from dataclasses import dataclass
from datetime import date
from src.transform import MarketPriceRecord




@dataclass
class MarketDataValidationIssue:
    symbol: str
    price_date: date
    field_name: str
    issue: str


def check_negative_prices(record: MarketPriceRecord,) -> list[MarketDataValidationIssue]:
    price_fields = (
        "open_price",
        "high_price",
        "low_price",
        "close_price",
    )
    issues: list[MarketDataValidationIssue] = []
    for field_name in price_fields:
        value = getattr(record, field_name)   
        if value < 0:
            issues.append (MarketDataValidationIssue(
                symbol=record.symbol,
                price_date=record.price_date,
                field_name=field_name,
                issue="negative_price",
            ))
    return issues

def check_negative_volume(record: MarketPriceRecord,) -> list[MarketDataValidationIssue]: 
    issues: list[MarketDataValidationIssue] = []
    if record.volume < 0:
          issues.append (MarketDataValidationIssue(
            symbol=record.symbol,
            price_date=record.price_date,
            field_name="volume",
            issue="negative_volume",
        ))
    return issues

def check_ohlc_relationships(record: MarketPriceRecord,) -> list[MarketDataValidationIssue]:
    issues: list[MarketDataValidationIssue] = []
    if record.high_price < record.low_price:
          issues.append (MarketDataValidationIssue(
            symbol=record.symbol,
            price_date=record.price_date,
            field_name="high_price,low_price",
            issue="high_below_low",
        ))
    if record.high_price < record.open_price:
          issues.append (MarketDataValidationIssue(
            symbol=record.symbol,
            price_date=record.price_date,
            field_name="high_price,open_price",
            issue="high_below_open",
        ))
    if record.high_price < record.close_price:
          issues.append (MarketDataValidationIssue(
            symbol=record.symbol,
            price_date=record.price_date,
            field_name="high_price,close_price",
            issue="high_below_close",
        ))
    if record.low_price > record.open_price:
          issues.append (MarketDataValidationIssue(
            symbol=record.symbol,
            price_date=record.price_date,
            field_name="low_price,open_price",
            issue="low_above_open",
        ))
    if record.low_price > record.close_price:
          issues.append (MarketDataValidationIssue(
            symbol=record.symbol,
            price_date=record.price_date,
            field_name="low_price,close_price",
            issue="low_above_close",
        ))
    return issues

def check_future_date(record: MarketPriceRecord,current_date: date,) -> list[MarketDataValidationIssue]:
    issues: list[MarketDataValidationIssue] = []
    if record.price_date > current_date:
        issues.append (MarketDataValidationIssue(
            symbol=record.symbol,
            price_date=record.price_date,
            field_name="price_date",
            issue="future_date",
        ))
    return issues 

def check_duplicate_records(records: list[MarketPriceRecord],) -> list[MarketDataValidationIssue]:
    issues: list[MarketDataValidationIssue] = []
    seen_keys: set[tuple[str, date]] = set()
    for record in records:
        key = (record.symbol, record.price_date)
        if key in seen_keys:
            issues.append (MarketDataValidationIssue(
                symbol=record.symbol,
                price_date=record.price_date,
                field_name="symbol,price_date",
                issue="duplicate_record",
            ))
        else:
            seen_keys.add(key)
    return issues


def validate_market_price_record(record: MarketPriceRecord,current_date: date,) -> list[MarketDataValidationIssue]:
    issues: list[MarketDataValidationIssue] = []
    negative_prices = check_negative_prices(record)
    issues.extend(negative_prices)
    negative_volume = check_negative_volume(record)
    issues.extend(negative_volume)
    ohlc_relationships = check_ohlc_relationships(record)
    issues.extend(ohlc_relationships)
    future_date = check_future_date(record,current_date)
    issues.extend(future_date)
    return issues

def validate_market_price_records(records: list[MarketPriceRecord],current_date: date,) -> list[MarketDataValidationIssue]:
    issues: list[MarketDataValidationIssue] = []
    for record in records:
        issues.extend(validate_market_price_record(record=record,current_date=current_date,))
    issues.extend(check_duplicate_records(records))
    return issues


