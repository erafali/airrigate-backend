def test_valid_telemetry_is_accepted(client):
    response = client.post(
        "/telemetry",
        headers={"X-Gateway-Key": "test-gateway-key"},
        json={
            "readings": [
                {
                    "device_id": "TEST-FLOW",
                    "seq": 100,
                    "ts": "2026-11-10T02:00:00Z",
                    "value": 120.5,
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "accepted": 1,
        "duplicates": 0,
        "rejected": [],
    }


def test_duplicate_reading_is_skipped(client):
    payload = {
        "readings": [
            {
                "device_id": "TEST-FLOW",
                "seq": 101,
                "ts": "2026-11-10T02:15:00Z",
                "value": 120.5,
            }
        ]
    }

    headers = {"X-Gateway-Key": "test-gateway-key"}

    first = client.post("/telemetry", headers=headers, json=payload)
    second = client.post("/telemetry", headers=headers, json=payload)

    assert first.json()["accepted"] == 1
    assert second.json()["duplicates"] == 1


def test_missing_gateway_key_returns_401(client):
    response = client.post(
        "/telemetry",
        json={"readings": []},
    )

    assert response.status_code == 401


def test_invalid_gateway_key_returns_401(client):
    response = client.post(
        "/telemetry",
        headers={"X-Gateway-Key": "wrong-key"},
        json={"readings": []},
    )

    assert response.status_code == 401


def test_more_than_500_readings_returns_413(client):
    readings = [
        {
            "device_id": "TEST-FLOW",
            "seq": seq,
            "ts": "2026-11-10T02:00:00Z",
            "value": 100.0,
        }
        for seq in range(1, 502)
    ]

    response = client.post(
        "/telemetry",
        headers={"X-Gateway-Key": "test-gateway-key"},
        json={"readings": readings},
    )

    assert response.status_code == 413


def test_unknown_device_is_rejected(client):
    response = client.post(
        "/telemetry",
        headers={"X-Gateway-Key": "test-gateway-key"},
        json={
            "readings": [
                {
                    "device_id": "UNKNOWN-DEVICE",
                    "seq": 200,
                    "ts": "2026-11-10T02:00:00Z",
                    "value": 100.0,
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["rejected"] == [{"index": 0, "reason": "unknown_device"}]

    rejections = client.get("/farms/1/rejections")

    assert rejections.status_code == 200
    assert any(
        item["reason"] == "unknown_device"
        for item in rejections.json()
    )


def test_out_of_range_reading_is_rejected(client):
    response = client.post(
        "/telemetry",
        headers={"X-Gateway-Key": "test-gateway-key"},
        json={
            "readings": [
                {
                    "device_id": "TEST-FLOW",
                    "seq": 201,
                    "ts": "2026-11-10T02:00:00Z",
                    "value": 2500.0,
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["rejected"] == [{"index": 0, "reason": "out_of_range"}]

from datetime import datetime, timedelta, timezone


def test_invalid_timestamp_is_rejected(client):
    response = client.post(
        "/telemetry",
        headers={"X-Gateway-Key": "test-gateway-key"},
        json={
            "readings": [
                {
                    "device_id": "TEST-FLOW",
                    "seq": 301,
                    "ts": "2026-11-10 25:00",
                    "value": 100.0,
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["rejected"] == [{"index": 0, "reason": "invalid_timestamp"}]

    rejections = client.get("/farms/1/rejections").json()
    assert any(item["reason"] == "invalid_timestamp" for item in rejections)


def test_future_timestamp_is_rejected(client):
    future_time = (
        datetime.now(timezone.utc) + timedelta(minutes=10)
    ).isoformat()

    response = client.post(
        "/telemetry",
        headers={"X-Gateway-Key": "test-gateway-key"},
        json={
            "readings": [
                {
                    "device_id": "TEST-FLOW",
                    "seq": 302,
                    "ts": future_time,
                    "value": 100.0,
                }
            ]
        },
    )

    assert response.status_code == 200
    assert response.json()["rejected"] == [{"index": 0, "reason": "future_timestamp"}]

    rejections = client.get("/farms/1/rejections").json()
    assert any(item["reason"] == "future_timestamp" for item in rejections)
