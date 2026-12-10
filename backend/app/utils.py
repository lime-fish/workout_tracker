from datetime import datetime, timezone

DATE_RANGE_DESCRIPTION = (
    "Дата и время в формате ISO 8601, границы включаются. Для выборки по целому "
    "дню передавайте конец дня, например 2026-12-31T23:59:59"
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_utc_naive(dt: datetime) -> datetime:
    if dt.utcoffset() is None:
        return dt
    return dt.astimezone(timezone.utc).replace(tzinfo=None)
