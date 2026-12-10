
from sqlalchemy import Column, Integer, String, Float, ForeignKey
from app.database import Base


class Zone(Base):
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, index=True)

    farm_id = Column(Integer, ForeignKey("farms.id"), nullable=False, index=True)

    name = Column(String, nullable=False)

    area_hectares = Column(Float, nullable=False)

