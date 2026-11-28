"""Chronological research partitions and point-in-time boundaries."""
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

with (Path(__file__).parent / "clock" / "Prague.tzif").open("rb") as stream:
    PRAGUE = ZoneInfo.from_file(stream, key="Europe/Prague")


def utc_year(year):
    return datetime(year, 1, 1, tzinfo=UTC)


DISCOVERY_START = utc_year(2018)
DISCOVERY_END = utc_year(2021)
HOLDOUT_START = utc_year(2025)
HOLDOUT_END = utc_year(2026)


def folds():
    """Expanding calendar-year folds. All boundaries UTC and right-open."""
    for year in range(DISCOVERY_END.year, HOLDOUT_START.year):
        yield DISCOVERY_START, utc_year(year), utc_year(year + 1)


def aware(stamp):
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("timestamp requires a timezone")
    return stamp


def eligible_training_row(decision, label_end, train_start, test_start, embargo):
    """Exclude labels reaching the boundary, plus a prespecified time buffer."""
    for stamp in (decision, label_end, train_start, test_start):
        aware(stamp)
    if label_end < decision or embargo.total_seconds() < 0 or train_start >= test_start:
        raise ValueError("invalid label interval, fold or embargo")
    return train_start <= decision and label_end < test_start - embargo
