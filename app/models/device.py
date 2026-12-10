
from sqlalchemy import Column, String, Integer, ForeignKey, CheckConstraint
from app.database import Base


class Device(Base):
    __tablename__ = "devices"

    id = Column(String, primary_key=True)

    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False, index=True)

    type = Column(String, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "type IN ('flow_meter', 'soil_moisture')",
            name="check_device_type"
        ),
    )
