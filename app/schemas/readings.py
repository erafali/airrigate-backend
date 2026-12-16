from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class ReadingItem(BaseModel):
    device_id: str
    seq: int
    ts: datetime
    value: float


class ReadingListResponse(BaseModel):
    readings: list[ReadingItem]
    next_cursor: str | None = None


class GapItem(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_ts: datetime = Field(alias="from")
    to_ts: datetime = Field(alias="to")
    missing_readings: int