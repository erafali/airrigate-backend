
from sqlalchemy import (
    Column,
    Integer,
    Float,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index,
    String
)

from app.database import Base


class Reading(Base):
    __tablename__ = "readings"

    id = Column(Integer, primary_key=True, index=True)

    device_id = Column(
        String,
        ForeignKey("devices.id"),
        nullable=False
    )

    seq = Column(Integer, nullable=False)

    ts = Column(DateTime(timezone=True), nullable=False)

    value = Column(Float, nullable=False)

    __table_args__ = (  # prevent duplicate readings
        UniqueConstraint(
            "device_id",
            "seq",
            name="uq_device_seq"
        ),
        Index("ix_readings_device_ts", "device_id", "ts"),
    )
