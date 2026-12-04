import requests

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages

from .forms import PredictionForm
from .models import Prediction
from .services import api_get, api_predict


@login_required
def prediction_create(request):

    form = PredictionForm(request.POST or None)

    if request.method == "POST":

        if form.is_valid():

            try:
                result = api_predict(form.cleaned_data)

                prediction = Prediction.objects.create(
                    user=request.user,
                    region=result["region"],
                    province=result["province"],
                    crop=result["crop"],
                    climate_reference_year=result["climate_reference_year"],
                    area_ha=result["area_ha"],
                    predicted_yield_t_ha=result["predicted_yield_t_ha"],
                    estimated_production_t=result["estimated_production_t"],
                    model_version=result["model_version"]
                )

                messages.success(
                    request,
                    "Estimation enregistree avec succes."
                )

                return redirect("prediction_result", pk=prediction.pk)

            except requests.RequestException:
                messages.error(
                    request,
                    "Scenario indisponible ou service de prediction inaccessible."
                )
        else:
            messages.error(
                request,
                "Veuillez verifier les informations du formulaire."
            )

    try:
        regions = api_get("regions")
    except requests.RequestException:
        regions = []
        messages.error(request, "API temporairement indisponible.")

    return render(request, "predictions/create.html", {
        "regions": regions,
        "form": form
    })


@login_required
def options(request, resource):

    allowed = {
        "provinces": ["region"],
        "crops": ["region", "province"],
        "years": ["region", "province", "crop"]
    }

    if resource not in allowed:
        return JsonResponse({"error": "Invalid resource"}, status=404)

    params = {
        key: request.GET.get(key, "")
        for key in allowed[resource]
    }

    try:
        result = api_get(resource, params)
        return JsonResponse(result, safe=False)

    except requests.RequestException:
        return JsonResponse(
            {"error": "API unavailable"},
            status=503
        )


@login_required
def history(request):

    predictions = Prediction.objects.filter(
        user=request.user
    )

    return render(request, "predictions/history.html", {
        "predictions": predictions
    })

from django.shortcuts import get_object_or_404
from django.conf import settings
import pandas as pd


@login_required
def prediction_result(request, pk):

    prediction = get_object_or_404(
        Prediction,
        pk=pk,
        user=request.user
    )

    dataset = pd.read_csv(
        settings.BASE_DIR.parent /
        "data/processed/agri_predict_dataset.csv"
    )

    selected = dataset[
        (dataset.region == prediction.region) &
        (dataset.location_key == prediction.province) &
        (dataset.crop == prediction.crop) &
        (dataset.year == prediction.climate_reference_year)
    ]

    climate = None
    location = None

    if not selected.empty:
        row = selected.iloc[0]

        climate = {
            "rainfall": float(row.rainfall_mm),
            "temperature": float(row.temperature_mean),
            "humidity": float(row.humidity_mean),
            "dry_days": int(row.dry_days),
            "rainy_days": int(row.rainy_days),
            "hot_days": int(row.hot_days),
        }

        location = {
            "latitude": float(row.latitude),
            "longitude": float(row.longitude)
        }

    labels = {
        "soft_wheat": "Ble tendre",
        "durum_wheat": "Ble dur",
        "barley": "Orge",
        "maize": "Mais",
        "sugar_beet": "Betterave sucriere",
        "sugar_cane": "Canne a sucre",
        "sunflower": "Tournesol",
        "lentil": "Lentille",
        "chickpea": "Pois chiche"
    }

    return render(
        request,
        "predictions/result.html",
        {
            "prediction": prediction,
            "climate": climate,
            "location": location,
            "crop_label": labels.get(
                prediction.crop,
                prediction.crop.replace("_", " ").capitalize()
            )
        }
    )

