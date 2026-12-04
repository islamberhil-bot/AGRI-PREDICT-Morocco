import requests
from django.conf import settings


def api_get(endpoint, params=None):
    response = requests.get(
        f"{settings.API_BASE_URL}/{endpoint}",
        params=params,
        timeout=15
    )
    response.raise_for_status()
    return response.json()


def api_predict(payload):
    response = requests.post(
        f"{settings.API_BASE_URL}/predict",
        json=payload,
        timeout=20
    )
    response.raise_for_status()
    return response.json()
