from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator


class Farm(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )
    name = models.CharField(max_length=150)
    region = models.CharField(max_length=100)
    province = models.CharField(max_length=100)
    area_ha = models.FloatField(
        validators=[MinValueValidator(0.0001)]
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Prediction(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )
    region = models.CharField(max_length=100)
    province = models.CharField(max_length=100)
    crop = models.CharField(max_length=100)
    climate_reference_year = models.IntegerField()
    area_ha = models.FloatField(
        validators=[MinValueValidator(0.0001)]
    )
    predicted_yield_t_ha = models.FloatField()
    estimated_production_t = models.FloatField()
    model_version = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.crop} - {self.province}"
