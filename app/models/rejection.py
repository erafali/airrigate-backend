
from sqlalchemy import Column, Integer, DateTime, ForeignKey, String, JSON
from sqlalchemy.sql import func

from app.database import Base


class Rejection(Base):
    __tablename__ = "rejections"

    id = Column(Integer, primary_key=True, index=True)

    farm_id = Column(
        Integer,
        ForeignKey("farms.id"),
        nullable=False,
        index=True
    )

    received_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    raw_payload = Column(JSON, nullable=False)

    reason = Column(String, nullable=False, index=True)
