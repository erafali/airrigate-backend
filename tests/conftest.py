import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.models import Farm, Zone, Device, Reading
from app.main import app


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    farm = Farm(
        id=1,
        name="Test Farm",
        timezone="Asia/Kolkata",
        gateway_key="test-gateway-key",
    )
    db.add(farm)
    db.flush()

    zone = Zone(
        id=1,
        farm_id=1,
        name="Test Zone",
        area_hectares=2.5,
    )
    db.add(zone)
    db.flush()

    device = Device(
        id="TEST-FLOW",
        zone_id=1,
        type="flow_meter",
    )
    db.add(device)
    db.flush()

    # Seed three readings for pagination and gap tests.
    timestamps = [
        datetime(2026, 11, 10, 0, 0, tzinfo=timezone.utc),
        datetime(2026, 11, 10, 1, 0, tzinfo=timezone.utc),
        datetime(2026, 11, 10, 1, 15, tzinfo=timezone.utc),
    ]

    for seq, timestamp in enumerate(timestamps, start=1):
        db.add(
            Reading(
                device_id="TEST-FLOW",
                seq=seq,
                ts=timestamp,
                value=100.0,
            )
        )

    db.commit()
    db.close()

    def override_get_db():
        test_db = TestingSessionLocal()
        try:
            yield test_db
        finally:
            test_db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()

