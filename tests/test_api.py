import os
import pytest
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

SYNTHETIC_CI = os.environ.get("AGRI_CI_SYNTHETIC") == "1"

PAYLOAD = {
    "region": "Beni Mellal-Khenifra",
    "province": "azilal",
    "crop": "soft_wheat",
    "climate_reference_year": 2021,
    "area_ha": 10
}


def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["model_loaded"] is True
    assert response.json()["dataset_records"] == (1 if SYNTHETIC_CI else 3651)


def test_regions():
    response = client.get("/regions")
    assert response.status_code == 200
    assert PAYLOAD["region"] in response.json()


def test_provinces():
    response = client.get(
        "/provinces",
        params={"region": PAYLOAD["region"]}
    )
    assert response.status_code == 200
    assert "azilal" in response.json()


def test_crops():
    response = client.get(
        "/crops",
        params={
            "region": PAYLOAD["region"],
            "province": PAYLOAD["province"]
        }
    )
    assert response.status_code == 200
    assert "soft_wheat" in response.json()


def test_years():
    response = client.get(
        "/years",
        params={
            "region": PAYLOAD["region"],
            "province": PAYLOAD["province"],
            "crop": PAYLOAD["crop"]
        }
    )
    assert response.status_code == 200
    assert 2021 in response.json()


def test_model_info():
    response = client.get("/model-info")
    assert response.status_code == 200
    assert response.json()["model"] == "Random Forest"
    assert response.json()["version"] == 1


def test_valid_prediction():
    response = client.post("/predict", json=PAYLOAD)

    assert response.status_code == 200

    result = response.json()

    assert result["predicted_yield_t_ha"] >= 0
    assert result["model_version"] == "1"

    if not SYNTHETIC_CI:
        assert result["predicted_yield_t_ha"] == pytest.approx(
            1.546, abs=0.001
        )


def test_production_calculation():
    response = client.post("/predict", json=PAYLOAD)

    assert response.status_code == 200

    result = response.json()

    expected = (
        result["predicted_yield_t_ha"]
        * result["area_ha"]
    )

    assert result["estimated_production_t"] == pytest.approx(
        expected, abs=0.001
    )


@pytest.mark.parametrize("area", [-5, 0])
def test_invalid_area(area):
    payload = {**PAYLOAD, "area_ha": area}
    response = client.post("/predict", json=payload)
    assert response.status_code == 422


def test_invalid_year():
    payload = {**PAYLOAD, "climate_reference_year": 2050}
    response = client.post("/predict", json=payload)
    assert response.status_code == 422


def test_unknown_province():
    payload = {**PAYLOAD, "province": "unknown"}
    response = client.post("/predict", json=payload)
    assert response.status_code == 404


def test_unknown_crop():
    payload = {**PAYLOAD, "crop": "unknown"}
    response = client.post("/predict", json=payload)
    assert response.status_code == 404


def test_missing_required_field():
    payload = PAYLOAD.copy()
    del payload["crop"]
    response = client.post("/predict", json=payload)
    assert response.status_code == 422


def test_prediction_reproducibility():
    first = client.post("/predict", json=PAYLOAD)
    second = client.post("/predict", json=PAYLOAD)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()

