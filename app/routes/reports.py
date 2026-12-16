
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Zone, Farm
from app.schemas.reporting import (
    DailyReport,
    IrrigationEvent,
    RejectionItem,
)
from app.services.reporting_service import (
    get_zone_daily,
    get_zone_irrigation_events,
    get_farm_rejections,
)

router = APIRouter()


@router.get(
    "/zones/{zone_id}/daily",
    response_model=list[DailyReport],
)
def zone_daily_report(
    zone_id: int,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    db: Session = Depends(get_db),
):
    if from_date > to_date:
        raise HTTPException(
            status_code=422,
            detail="'from' date must not be after 'to' date",
        )

    reports = get_zone_daily(
        db, zone_id, from_date, to_date
    )

    if reports is None:
        raise HTTPException(404, "Zone not found")

    return reports



@router.get(
    "/zones/{zone_id}/irrigation-events",
    response_model=list[IrrigationEvent],
)
def zone_irrigation_events(
    zone_id: int,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    db: Session = Depends(get_db),
):
    if from_date > to_date:
        raise HTTPException(
            status_code=422,
            detail="'from' date must not be after 'to' date",
        )

    events = get_zone_irrigation_events(
        db, zone_id, from_date, to_date
    )

    if events is None:
        raise HTTPException(404, "Zone not found")

    return events



@router.get(
    "/farms/{farm_id}/rejections",
    response_model=list[RejectionItem],
)
def farm_rejections(
    farm_id: int,
    reason: str | None = None,
    db: Session = Depends(get_db),
):
    farm = db.query(Farm).filter(
        Farm.id == farm_id
    ).first()

    if farm is None:
        raise HTTPException(404, "Farm not found")

    return get_farm_rejections(db, farm_id, reason)
