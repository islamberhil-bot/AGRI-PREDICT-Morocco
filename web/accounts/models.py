from django.db import models
from django.contrib.auth.models import User


class Profile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )
    phone = models.CharField(max_length=20, blank=True)
    language = models.CharField(
        max_length=2,
        choices=[
            ("fr", "Francais"),
            ("ar", "Arabe")
        ],
        default="fr"
    )

    def __str__(self):
        return self.user.username
