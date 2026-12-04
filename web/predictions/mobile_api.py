import requests

from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.authtoken.models import Token

from accounts.models import Profile
from predictions.models import Prediction
from predictions.forms import PredictionForm
from predictions.services import api_get, api_predict


@api_view(["POST"])
@permission_classes([AllowAny])
def mobile_login(request):

    user = authenticate(
        username=request.data.get("username"),
        password=request.data.get("password")
    )

    if user is None or user.is_staff:
        return Response(
            {"error": "Identifiants incorrects"},
            status=401
        )

    token, _ = Token.objects.get_or_create(user=user)

    return Response({
        "token": token.key,
        "username": user.username
    })


@api_view(["POST"])
@permission_classes([AllowAny])
def mobile_register(request):

    form = UserCreationForm(request.data)

    if not form.is_valid():
        return Response(
            {"errors": form.errors},
            status=400
        )

    with transaction.atomic():
        user = form.save()
        Profile.objects.create(user=user)
        token = Token.objects.create(user=user)

    return Response({
        "token": token.key,
        "username": user.username
    }, status=201)


@api_view(["POST"])
def mobile_logout(request):

    Token.objects.filter(user=request.user).delete()

    return Response({"status": "disconnected"})


@api_view(["GET"])
def mobile_profile(request):

    return Response({
        "username": request.user.username,
        "email": request.user.email
    })


@api_view(["GET"])
def mobile_options(request, resource):

    allowed = {
        "regions": [],
        "provinces": ["region"],
        "crops": ["region", "province"],
        "years": ["region", "province", "crop"]
    }

    if resource not in allowed:
        return Response(
            {"error": "Invalid resource"},
            status=404
        )

    params = {
        key: request.query_params.get(key, "")
        for key in allowed[resource]
    }

    try:
        return Response(api_get(resource, params))

    except requests.RequestException:
        return Response(
            {"error": "Service indisponible"},
            status=503
        )


@api_view(["POST"])
def mobile_predict(request):

    form = PredictionForm(request.data)

    if not form.is_valid():
        return Response(
            {"errors": form.errors},
            status=400
        )

    try:
        result = api_predict(form.cleaned_data)

    except requests.RequestException:
        return Response(
            {"error": "Estimation indisponible"},
            status=503
        )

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

    return Response({
        "id": prediction.pk,
        **result
    }, status=201)


@api_view(["GET"])
def mobile_history(request):

    predictions = Prediction.objects.filter(
        user=request.user
    ).values(
        "id",
        "region",
        "province",
        "crop",
        "climate_reference_year",
        "area_ha",
        "predicted_yield_t_ha",
        "estimated_production_t",
        "created_at"
    )

    return Response(list(predictions))

from accounts.forms import AccountForm
from django.contrib.auth.forms import PasswordChangeForm


@api_view(["GET", "PUT"])
def mobile_account(request):

    profile, _ = Profile.objects.get_or_create(
        user=request.user
    )

    if request.method == "PUT":

        form = AccountForm(
            request.data,
            instance=request.user
        )

        if not form.is_valid():
            return Response(
                {"errors": form.errors},
                status=400
            )

        with transaction.atomic():
            form.save()
            profile.phone = form.cleaned_data["phone"]
            profile.save(update_fields=["phone"])

    return Response({
        "username": request.user.username,
        "first_name": request.user.first_name,
        "last_name": request.user.last_name,
        "email": request.user.email,
        "phone": profile.phone
    })


@api_view(["POST"])
def mobile_change_password(request):

    form = PasswordChangeForm(
        request.user,
        request.data
    )

    if not form.is_valid():
        return Response(
            {"errors": form.errors},
            status=400
        )

    with transaction.atomic():
        form.save()

        Token.objects.filter(
            user=request.user
        ).delete()

    return Response({
        "status": "password_changed"
    })


import pandas as pd
from django.conf import settings


@api_view(["GET"])
def mobile_prediction_details(request, pk):

    try:
        prediction = Prediction.objects.get(
            pk=pk,
            user=request.user
        )

    except Prediction.DoesNotExist:
        return Response(
            {"error": "Estimation introuvable"},
            status=404
        )

    data = pd.read_csv(
        settings.BASE_DIR.parent /
        "data/processed/agri_predict_dataset.csv"
    )

    selected = data[
        (data.region == prediction.region) &
        (data.location_key == prediction.province) &
        (data.crop == prediction.crop) &
        (data.year == prediction.climate_reference_year)
    ]

    if selected.empty:
        return Response({
            "location": None,
            "climate": None
        })

    row = selected.iloc[0]

    return Response({
        "location": {
            "latitude": float(row.latitude),
            "longitude": float(row.longitude)
        },
        "climate": {
            "rainfall": float(row.rainfall_mm),
            "temperature": float(row.temperature_mean),
            "humidity": float(row.humidity_mean),
            "rainy_days": int(row.rainy_days),
            "dry_days": int(row.dry_days)
        }
    })

