
from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Farm


def get_authenticated_farm(
    x_gateway_key: str | None = Header(default=None, alias="X-Gateway-Key"),
    db: Session = Depends(get_db),
):
    if not x_gateway_key:
        raise HTTPException(
            status_code=401,
            detail="Missing gateway key"
        )

    farm = db.query(Farm).filter(
        Farm.gateway_key == x_gateway_key
    ).first()

    if farm is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid gateway key"
        )

    return farm
