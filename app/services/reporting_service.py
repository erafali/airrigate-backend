
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.models import Zone, Farm, Device, Reading, Rejection
from app.schemas.reporting import (
    DailyReport,
    DeviceCompleteness,
    IrrigationEvent,
)


def get_zone_daily(db, zone_id, from_date, to_date):
    result = (
        db.query(Zone, Farm)
        .join(Farm, Zone.farm_id == Farm.id)
        .filter(Zone.id == zone_id)
        .first()
    )

    if result is None:
        return None

    zone, farm = result
    farm_timezone = ZoneInfo(farm.timezone)

    start_local = datetime.combine(
        from_date, time.min, tzinfo=farm_timezone
    )
    end_local = datetime.combine(
        to_date + timedelta(days=1), time.min, tzinfo=farm_timezone
    )

    start_utc = start_local.astimezone(timezone.utc)
    end_utc = end_local.astimezone(timezone.utc)

    devices = (
        db.query(Device)
        .filter(Device.zone_id == zone_id)
        .all()
    )

    readings = (
        db.query(Reading, Device)
        .join(Device, Reading.device_id == Device.id)
        .filter(
            Device.zone_id == zone_id,
            Reading.ts >= start_utc,
            Reading.ts < end_utc,
        )
        .order_by(Reading.ts.asc())
        .all()
    )

    daily_data = {}

    current_date = from_date
    while current_date <= to_date:
        daily_data[current_date] = {
            "water": 0.0,
            "moisture": [],
            "counts": {device.id: 0 for device in devices},
        }
        current_date += timedelta(days=1)

    for reading, device in readings:
        local_date = reading.ts.astimezone(farm_timezone).date()
        day_data = daily_data[local_date]

        day_data["counts"][device.id] += 1

        if device.type == "flow_meter":
            day_data["water"] += reading.value

        elif device.type == "soil_moisture":
            day_data["moisture"].append(reading.value)

    reports = []

    for report_date, data in daily_data.items():
        moisture_values = data["moisture"]

        completeness = [
            DeviceCompleteness(
                device_id=device.id,
                received_readings=data["counts"][device.id],
                completeness_percent=round(
                    data["counts"][device.id] / 96 * 100, 1
                ),
            )
            for device in devices
        ]

        reports.append(
            DailyReport(
                date=report_date,
                water_litres=round(data["water"], 1),
                avg_moisture=(
                    round(sum(moisture_values) / len(moisture_values), 1)
                    if moisture_values else None
                ),
                min_moisture=(
                    round(min(moisture_values), 1)
                    if moisture_values else None
                ),
                completeness=completeness,
            )
        )

    return reports



def get_zone_irrigation_events(db, zone_id, from_date, to_date):
    result = (
        db.query(Zone, Farm)
        .join(Farm, Zone.farm_id == Farm.id)
        .filter(Zone.id == zone_id)
        .first()
    )

    if result is None:
        return None

    zone, farm = result
    farm_timezone = ZoneInfo(farm.timezone)

    start_local = datetime.combine(
        from_date, time.min, tzinfo=farm_timezone
    )
    end_local = datetime.combine(
        to_date + timedelta(days=1), time.min, tzinfo=farm_timezone
    )

    start_utc = start_local.astimezone(timezone.utc)
    end_utc = end_local.astimezone(timezone.utc)

    readings = (
        db.query(Reading, Device)
        .join(Device, Reading.device_id == Device.id)
        .filter(
            Device.zone_id == zone_id,
            Device.type == "flow_meter",
            Reading.ts >= start_utc,
            Reading.ts < end_utc,
        )
        .order_by(Device.id, Reading.ts, Reading.id)
        .all()
    )

    events = []
    active_events = {}

    def close_event(device_id):
        active = active_events.pop(device_id, None)

        if active:
            events.append(
                IrrigationEvent(
                    device_id=device_id,
                    start=active["start"],
                    end=active["end"],
                    readings_count=active["count"],
                    total_litres=round(active["total"], 1),
                )
            )

    for reading, device in readings:
        device_id = device.id
        active = active_events.get(device_id)

        if reading.value <= 0:
            close_event(device_id)
            continue

        if active and reading.ts - active["end"] > timedelta(minutes=15):
            close_event(device_id)
            active = None

        if active is None:
            active_events[device_id] = {
                "start": reading.ts,
                "end": reading.ts,
                "count": 1,
                "total": reading.value,
            }
        else:
            active["end"] = reading.ts
            active["count"] += 1
            active["total"] += reading.value

    for device_id in list(active_events):
        close_event(device_id)

    return sorted(events, key=lambda event: event.start)


def get_farm_rejections(db, farm_id, reason=None):
    query = db.query(Rejection).filter(
        Rejection.farm_id == farm_id
    )

    if reason:
        query = query.filter(Rejection.reason == reason)

    return query.order_by(Rejection.received_at.desc()).all()
