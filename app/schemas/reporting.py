
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel


class DeviceCompleteness(BaseModel):
    device_id: str
    received_readings: int
    completeness_percent: float


class DailyReport(BaseModel):
    date: date
    water_litres: float
    avg_moisture: float | None
    min_moisture: float | None
    completeness: list[DeviceCompleteness]


class IrrigationEvent(BaseModel):
    device_id: str
    start: datetime
    end: datetime
    readings_count: int
    total_litres: float


class RejectionItem(BaseModel):
    id: int
    received_at: datetime
    raw_payload: Any
    reason: str
