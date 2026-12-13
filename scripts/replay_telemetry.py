
import json
from pathlib import Path

import httpx


BASE_URL = "http://127.0.0.1:8000"
GATEWAY_KEY = "ga-gw-7f3c91"
BATCH_SIZE = 100

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_DIR / "data" / "telemetry.jsonl"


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

    headers = {"X-Gateway-Key": GATEWAY_KEY}

    with httpx.Client(timeout=60.0) as client:
        total_batches = (
            len(readings) + BATCH_SIZE - 1
        ) // BATCH_SIZE

        for batch_number, start in enumerate(
            range(0, len(readings), BATCH_SIZE),
            start=1,
        ):
            batch = readings[start:start + BATCH_SIZE]

            response = client.post(
                f"{BASE_URL}/telemetry",
                headers=headers,
                json={"readings": batch},
            )

            response.raise_for_status()
            result = response.json()

            accepted_total += result["accepted"]
            duplicate_total += result["duplicates"]
            rejected_total += result["rejected"]

            print(
                f"Batch {batch_number}/{total_batches}: "
                f"sent={len(batch)}, "
                f"accepted={result['accepted']}, "
                f"duplicates={result['duplicates']}, "
                f"rejected={result['rejected']}"
            )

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
    all_readings = load_readings()

    print(f"Loaded {len(all_readings)} readings.")
    print(f"Batch size: {BATCH_SIZE}\n")

    replay_readings(all_readings)







