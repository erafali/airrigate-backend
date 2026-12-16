import base64
import math

from datetime import datetime, timezone, timedelta

from sqlalchemy import or_, and_
from sqlalchemy.orm import Session

from app.models import Reading


def encode_cursor(reading: Reading) -> str:
    timestamp = reading.ts

    # SQLite may return naive timestamps; treat stored values as UTC.
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    else:
        timestamp = timestamp.astimezone(timezone.utc)

    cursor_data = f"{timestamp.isoformat()}|{reading.id}"

    return base64.urlsafe_b64encode(
        cursor_data.encode()
    ).decode().rstrip("=")


def decode_cursor(cursor: str):
    padding = "=" * (-len(cursor) % 4)

    decoded = base64.urlsafe_b64decode(
        cursor + padding
    ).decode()

    timestamp, reading_id = decoded.rsplit("|", 1)

    parsed_timestamp = datetime.fromisoformat(timestamp)

    if parsed_timestamp.tzinfo is None:
        raise ValueError("Cursor timestamp must include a timezone")

    return parsed_timestamp.astimezone(timezone.utc), int(reading_id)


def get_device_readings(
    db: Session,
    device_id: str,
    from_ts: datetime | None = None,
    to_ts: datetime | None = None,
    cursor: str | None = None,
    limit: int = 100,
):
    query = db.query(Reading).filter(
        Reading.device_id == device_id
    )

    if from_ts is not None:
        query = query.filter(Reading.ts >= from_ts)

    if to_ts is not None:
        query = query.filter(Reading.ts <= to_ts)

    if cursor:
        cursor_ts, cursor_id = decode_cursor(cursor)

        query = query.filter(
            or_(
                Reading.ts > cursor_ts,
                and_(
                    Reading.ts == cursor_ts,
                    Reading.id > cursor_id
                )
            )
        )

    results = (
        query
        .order_by(Reading.ts.asc(), Reading.id.asc())
        .limit(limit + 1)
        .all()
    )

    has_more = len(results) > limit
    readings = results[:limit]

    next_cursor = None

    if has_more:
        next_cursor = encode_cursor(readings[-1])

    return {
        "readings": readings,
        "next_cursor": next_cursor
    }


def get_device_gaps(db: Session, device_id: str):
    readings = (
        db.query(Reading)
        .filter(Reading.device_id == device_id)
        .order_by(Reading.ts.asc(), Reading.id.asc())
        .all()
    )

    gaps = []

    for previous, current in zip(readings, readings[1:]):
        difference = current.ts - previous.ts

        if difference > timedelta(minutes=30):
            missing_readings = max(
                0,
                math.ceil(
                    difference.total_seconds() / 900
                ) - 1
            )

            gaps.append({
                "from": previous.ts.astimezone(timezone.utc),
                "to": current.ts.astimezone(timezone.utc),
                "missing_readings": missing_readings
            })

    return gaps