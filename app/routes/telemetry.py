from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Farm
from app.schemas.telemetry import TelemetryBatch, TelemetryResponse
from app.services.telemetry_service import process_telemetry_batch
from app.utils.auth import get_authenticated_farm


router = APIRouter()


@router.post("/telemetry", response_model=TelemetryResponse)
def ingest_telemetry(
    batch: TelemetryBatch,
    farm: Farm = Depends(get_authenticated_farm),
    db: Session = Depends(get_db),
):
    if len(batch.readings) > 500:
        raise HTTPException(
            status_code=413,
            detail="A maximum of 500 readings is allowed per request"
        )

    result = process_telemetry_batch(
        db=db,
        farm=farm,
        readings=batch.readings
    )

    return result