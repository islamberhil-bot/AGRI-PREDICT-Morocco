from django.contrib import admin
from .models import Farm, Prediction

@admin.register(Farm)
class FarmAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "region", "area_ha")
    search_fields = ("name", "user__username")
    list_filter = ("region",)


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "crop",
        "province",
        "predicted_yield_t_ha",
        "created_at"
    )
    list_filter = ("crop", "region", "climate_reference_year")
    search_fields = ("user__username", "province")
