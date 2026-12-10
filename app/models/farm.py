from sqlalchemy import Column, Integer, String
from app.database import Base

class Farm(Base):
    __tablename__ = "farms"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String, nullable=False)

    timezone = Column(String, nullable=False)

    gateway_key = Column(String, unique=True, index=True, nullable=False)


