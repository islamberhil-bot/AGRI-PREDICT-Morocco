from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum, Avg
from django.contrib.auth.models import User
from django.conf import settings

from predictions.models import Prediction, Farm
from predictions.services import api_get

import pandas as pd
import json
import requests


@login_required
def farmer_dashboard(request):
    return render(request, "dashboard/farmer.html")


@staff_member_required(login_url="/accounts/login/")
def admin_dashboard(request):

    root = settings.BASE_DIR.parent

    metrics_path = root / "reports/evaluation/final_metrics.json"

    metrics = {}

    if metrics_path.exists():
        metrics = json.loads(
            metrics_path.read_text(encoding="utf-8-sig")
        )

    try:
        health = api_get("health")
    except requests.RequestException:
        health = {
            "status": "unavailable",
            "dataset_records": None
        }

    comparisons = []

    for filename in [
        "ml_leaderboard.csv",
        "flaml_results.csv",
        "h2o_results.csv"
    ]:
        path = root / "reports/results" / filename

        if path.exists():
            df = pd.read_csv(path)

            comparisons.append({
                "name": path.stem,
                "table": df.to_html(
                    index=False,
                    border=0,
                    classes="results-table"
                )
            })

    context = {
        "user_count": User.objects.filter(is_staff=False).count(),
        "prediction_count": Prediction.objects.count(),
        "farm_count": Farm.objects.count(),
        "recent_predictions": Prediction.objects.select_related(
            "user"
        )[:15],
        "metrics": metrics,
        "health": health,
        "comparisons": comparisons,
    }

    return render(request, "dashboard/admin.html", context)
