def test_device_readings_pagination(client):
    first_page = client.get(
        "/devices/TEST-FLOW/readings",
        params={"limit": 2},
    )

    assert first_page.status_code == 200

    first_data = first_page.json()

    assert len(first_data["readings"]) == 2
    assert first_data["next_cursor"] is not None

    second_page = client.get(
        "/devices/TEST-FLOW/readings",
        params={
            "limit": 2,
            "cursor": first_data["next_cursor"],
        },
    )

    assert second_page.status_code == 200

    second_data = second_page.json()

    assert len(second_data["readings"]) == 1
    assert second_data["readings"][0]["seq"] == 3
    assert second_data["next_cursor"] is None


def test_device_gaps_detected(client):
    response = client.get("/devices/TEST-FLOW/gaps")

    assert response.status_code == 200

    gaps = response.json()

    assert len(gaps) == 1
    assert gaps[0]["missing_readings"] == 3


def test_unknown_device_returns_404(client):
    response = client.get("/devices/UNKNOWN-DEVICE/readings")

    assert response.status_code == 404
