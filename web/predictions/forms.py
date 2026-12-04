from django import forms


class PredictionForm(forms.Form):

    region = forms.CharField(max_length=100)
    province = forms.CharField(max_length=100)
    crop = forms.CharField(max_length=100)

    climate_reference_year = forms.IntegerField(
        min_value=2014,
        max_value=2024
    )

    area_ha = forms.FloatField(
        min_value=0.0001,
        max_value=100000
    )
