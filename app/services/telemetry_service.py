import hashlib
import json

from datetime import datetime, timezone, timedelta

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models import (
    Device,
    Zone,
    Reading,
    Farm,
    Rejection
)


def parse_timestamp(timestamp: str):
    """
    Parse an ISO 8601 timestamp.
    Return a UTC datetime if valid, otherwise return None.
    """

    try:
        parsed = datetime.fromisoformat(timestamp)

        # Reject timestamps without timezone information.
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None

        # Convert the timestamp to UTC.
        return parsed.astimezone(timezone.utc)

    except (ValueError, TypeError):
        return None


def is_future_timestamp(timestamp: datetime):
    """
    Check whether a timestamp is more than 5 minutes
    ahead of the current UTC time.
    """

    current_time = datetime.now(timezone.utc)

    return timestamp > current_time + timedelta(minutes=5)



def is_value_in_range(device_type: str, value: float):
    """
    Check whether a sensor reading is within its allowed range.
    """

    if device_type == "flow_meter":
        return 0 <= value <= 2000

    if device_type == "soil_moisture":
        return 0 <= value <= 100

    return False



def get_valid_device(db: Session, device_id: str, farm_id: int):
    """
    Return the device only if it belongs to the authenticated farm.
    Otherwise, return None.
    """

    return (
        db.query(Device)
        .join(Zone, Device.zone_id == Zone.id)
        .filter(
            Device.id == device_id,
            Zone.farm_id == farm_id
        )
        .first()
    )



def reading_exists(db: Session, device_id: str, seq: int):
    """
    Check whether a reading with the same device ID
    and sequence number already exists.
    """

    return (
        db.query(Reading)
        .filter(
            Reading.device_id == device_id,
            Reading.seq == seq
        )
        .first()
        is not None
    )

def create_rejection_fingerprint(
    farm_id: int,
    reason: str,
    raw_payload: dict
):
    """

    Create a consistent SHA-256 fingerprint for a rejected reading.
    Identical payloads from the same farm with the same reason
    produce the same fingerprint.

    """


    fingerprint_data = {
        "farm_id": farm_id,
        "reason": reason,
        "payload": raw_payload
    }

    canonical_data = json.dumps(
        fingerprint_data,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        canonical_data.encode("utf-8")
    ).hexdigest()





def process_telemetry_batch(
    db: Session,
    farm: Farm,
    readings: list
):
    accepted = 0
    duplicates = 0
    rejected = []

    try:
        for index, reading in enumerate(readings):

            # Preserve the original reading as JSON data.
            raw_payload = reading.model_dump(mode="json")

            # Rule 1: Check device existence and farm ownership.
            device = get_valid_device(
                db,
                reading.device_id,
                farm.id
            )

            if device is None:
                reason = "unknown_device"

            else:
                # Rule 2: Validate timestamp.
                parsed_timestamp = parse_timestamp(reading.ts)

                if parsed_timestamp is None:
                    reason = "invalid_timestamp"

                # Rule 3: Check future timestamp.
                elif is_future_timestamp(parsed_timestamp):
                    reason = "future_timestamp"

                # Rule 4: Validate sensor value.
                elif not is_value_in_range(device.type, reading.value):
                    reason = "out_of_range"

                else:
                    reason = None

            # Save invalid readings without storing the same
            # rejection more than once.
            if reason is not None:

                fingerprint = create_rejection_fingerprint(
                    farm.id,
                    reason,
                    raw_payload
                )

                try:
                    with db.begin_nested():
                        db.add(
                            Rejection(
                                farm_id=farm.id,
                                raw_payload=raw_payload,
                                reason=reason,
                                fingerprint=fingerprint
                            )
                        )

                        db.flush()

                except IntegrityError:
                    # This rejection has already been recorded.
                    pass

                # Count it as rejected for this request, even if
                # its rejection record already exists.
                rejected.append({
                    "index": index,
                    "reason": reason
                })
                continue

            # Rule 5: Skip readings that already exist.
            if reading_exists(db, reading.device_id, reading.seq):
                duplicates += 1
                continue

            # Insert valid readings using a savepoint.
            # This isolates simultaneous duplicate conflicts.
            try:
                with db.begin_nested():
                    db.add(
                        Reading(
                            device_id=reading.device_id,
                            seq=reading.seq,
                            ts=parsed_timestamp,
                            value=reading.value
                        )
                    )

                    db.flush()

                accepted += 1

            except IntegrityError:
                # Another request may have inserted this reading
                # at the same time.
                duplicates += 1

        db.commit()

    except Exception:
        db.rollback()
        raise

    return {
        "accepted": accepted,
        "duplicates": duplicates,
        "rejected": rejected
    }
