
import os
import json
from pathlib import Path

import httpx


BASE_URL = "http://127.0.0.1:8000"
BATCH_SIZE = 100

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_DIR / "data" / "telemetry.jsonl"
ENV_FILE = PROJECT_DIR / ".env"


def load_env_file():
    """Load local environment variables without overwriting existing ones."""
    if not ENV_FILE.exists():
        return

    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        name, value = line.split("=", 1)
        os.environ.setdefault(name.strip(), value.strip().strip('"').strip("'"))


def get_gateway_key(device_id):
    if device_id.startswith("GA-"):
        key = os.getenv("GREEN_ACRES_GATEWAY_KEY")
    elif device_id.startswith("HO-"):
        key = os.getenv("HILL_ORCHARD_GATEWAY_KEY")
    else:
        raise ValueError(f"Unknown device ID prefix: {device_id}")

    if not key:
        raise ValueError(f"Gateway key not configured for device: {device_id}")

    return key


def load_readings():
    readings = []

    with DATA_FILE.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            try:
                readings.append(json.loads(line))
            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON on line {line_number}: {error}"
                )

    return readings


def replay_readings(readings):
    accepted_total = 0
    duplicate_total = 0
    rejected_total = 0

    # Separate readings by farm.
    farm_readings = {
        "Green Acres": [],
        "Hill Orchard": [],
    }

    for reading in readings:
        device_id = reading["device_id"]

        if device_id.startswith("GA-"):
            farm_readings["Green Acres"].append(reading)
        elif device_id.startswith("HO-"):
            farm_readings["Hill Orchard"].append(reading)
        else:
            raise ValueError(f"Unknown device ID prefix: {device_id}")

    with httpx.Client(timeout=60.0) as client:
        for farm_name, farm_batch in farm_readings.items():
            if not farm_batch:
                continue

            total_batches = (
                len(farm_batch) + BATCH_SIZE - 1
            ) // BATCH_SIZE

            print(f"\nReplaying readings for {farm_name}...")

            for batch_number, start in enumerate(
                range(0, len(farm_batch), BATCH_SIZE),
                start=1,
            ):
                batch = farm_batch[start:start + BATCH_SIZE]

                headers = {
                    "X-Gateway-Key": get_gateway_key(batch[0]["device_id"])
                }

                response = client.post(
                    f"{BASE_URL}/telemetry",
                    headers=headers,
                    json={"readings": batch},
                )

                response.raise_for_status()
                result = response.json()

                accepted_total += result["accepted"]
                duplicate_total += result["duplicates"]
                rejected_total += len(result["rejected"])

                print(
                    f"Batch {batch_number}/{total_batches}: "
                    f"sent={len(batch)}, "
                    f"accepted={result['accepted']}, "
                    f"duplicates={result['duplicates']}, "
                    f"rejected={len(result['rejected'])}"
                )

                if result["rejected"]:
                    print(f"  Rejection details: {result['rejected']}")

    print("\n========== REPLAY SUMMARY ==========")
    print(f"Total readings in file: {len(readings)}")
    print(f"Accepted:                {accepted_total}")
    print(f"Duplicates:              {duplicate_total}")
    print(f"Rejected:                {rejected_total}")
    print(
        f"Total processed:         "
        f"{accepted_total + duplicate_total + rejected_total}"
    )


if __name__ == "__main__":
    load_env_file()

    all_readings = load_readings()

    print(f"Loaded {len(all_readings)} readings.")
    print(f"Batch size: {BATCH_SIZE}")

    replay_readings(all_readings)
