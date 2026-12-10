
import json
from pathlib import Path

from app.database import SessionLocal
from app.models import Farm, Zone, Device


BASE_DIR = Path(__file__).resolve().parent.parent
SEED_FILE = BASE_DIR / "data" / "seed.json"


def seed_database():
    with open(SEED_FILE, "r", encoding="utf-8") as file:
        seed_data = json.load(file)

    db = SessionLocal()

    try:
        for farm_data in seed_data["farms"]:
            # Avoid inserting a farm that already exists.
            farm = db.query(Farm).filter_by(
                gateway_key=farm_data["gateway_key"]
            ).first()

            if farm is None:
                farm = Farm(
                    name=farm_data["name"],
                    timezone=farm_data["timezone"],
                    gateway_key=farm_data["gateway_key"],
                )
                db.add(farm)
                db.flush()

            for zone_data in farm_data["zones"]:
                zone = db.query(Zone).filter_by(
                    farm_id=farm.id,
                    name=zone_data["name"]
                ).first()

                if zone is None:
                    zone = Zone(
                        farm_id=farm.id,
                        name=zone_data["name"],
                        area_hectares=zone_data["area_hectares"],
                    )
                    db.add(zone)
                    db.flush()

                for device_data in zone_data["devices"]:
                    device = db.query(Device).filter_by(
                        id=device_data["id"]
                    ).first()

                    if device is None:
                        device = Device(
                            id=device_data["id"],
                            zone_id=zone.id,
                            type=device_data["type"],
                        )
                        db.add(device)

        db.commit()
        print("Database seeded successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
