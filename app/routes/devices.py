
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Device
from app.schemas.readings import ReadingListResponse, GapItem
from app.services.reading_service import (
    get_device_readings,
    get_device_gaps,
)

router = APIRouter()


def check_device(db: Session, device_id: str):
    device = db.query(Device).filter(Device.id == device_id).first()

    if device is None:
        raise HTTPException(
            status_code=404,
            detail="Device not found"
        )


@router.get(
    "/devices/{device_id}/readings",
    response_model=ReadingListResponse
)
def list_device_readings(
    device_id: str,
    from_ts: datetime | None = Query(default=None, alias="from"),
    to_ts: datetime | None = Query(default=None, alias="to"),
    cursor: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    check_device(db, device_id)

    if from_ts is not None and from_ts.tzinfo is None:
        raise HTTPException(422, "The 'from' timestamp must include a timezone")

    if to_ts is not None and to_ts.tzinfo is None:
        raise HTTPException(422, "The 'to' timestamp must include a timezone")

    if from_ts and to_ts and from_ts > to_ts:
        raise HTTPException(422, "'from' must not be later than 'to'")

    try:
        return get_device_readings(
            db=db,
            device_id=device_id,
            from_ts=from_ts,
            to_ts=to_ts,
            cursor=cursor,
            limit=limit,
        )
    except (ValueError, UnicodeDecodeError):
        raise HTTPException(422, "Invalid pagination cursor")


@router.get(
    "/devices/{device_id}/gaps",
    response_model=list[GapItem]
)
def list_device_gaps(
    device_id: str,
    db: Session = Depends(get_db),
):
    check_device(db, device_id)
    return get_device_gaps(db, device_id)
