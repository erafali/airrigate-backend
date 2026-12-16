
from typing import List

from pydantic import BaseModel


class TelemetryReading(BaseModel):
    device_id: str
    seq: int
    ts: str
    value: float


class TelemetryBatch(BaseModel):
    readings: List[TelemetryReading]


class RejectedTelemetryItem(BaseModel):
    index: int
    reason: str


class TelemetryResponse(BaseModel):
    accepted: int
    duplicates: int
    rejected: List[RejectedTelemetryItem]
