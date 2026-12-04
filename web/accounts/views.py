from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from .models import Profile


def register(request):
    if request.user.is_authenticated:
        return redirect("home")

    form = UserCreationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save()
        Profile.objects.create(user=user)
        login(request, user)
        return redirect("home")

    return render(request, "accounts/register.html", {
        "form": form
    })


@login_required
def home(request):
    if request.user.is_staff:
        return redirect("admin_dashboard")

    return redirect("farmer_dashboard")

from .forms import AccountForm
from django.contrib import messages
from django.db import transaction


@login_required
def account_settings(request):

    profile, _ = Profile.objects.get_or_create(
        user=request.user
    )

    form = AccountForm(
        request.POST or None,
        instance=request.user,
        initial={"phone": profile.phone}
    )

    if request.method == "POST" and form.is_valid():

        with transaction.atomic():
            form.save()
            profile.phone = form.cleaned_data["phone"]
            profile.save(update_fields=["phone"])

        messages.success(
            request,
            "Vos informations ont ete mises a jour."
        )

        return redirect("account_settings")

    return render(request, "accounts/profile.html", {
        "form": form
    })

