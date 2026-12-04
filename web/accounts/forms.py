from django import forms
from django.contrib.auth.models import User


class AccountForm(forms.ModelForm):

    phone = forms.CharField(
        label="Telephone",
        max_length=20,
        required=False
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]

        labels = {
            "first_name": "Prenom",
            "last_name": "Nom",
            "email": "Adresse email",
        }
