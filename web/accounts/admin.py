import csv

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.http import HttpResponse
from django.db.models import Count

from .models import Profile


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    extra = 0


@admin.action(description="Suspendre les comptes selectionnes")
def suspend_users(modeladmin, request, queryset):
    count = queryset.filter(is_staff=False).update(is_active=False)
    modeladmin.message_user(request, f"{count} compte(s) suspendu(s).")


@admin.action(description="Reactiver les comptes selectionnes")
def activate_users(modeladmin, request, queryset):
    count = queryset.filter(is_staff=False).update(is_active=True)
    modeladmin.message_user(request, f"{count} compte(s) reactive(s).")


@admin.action(description="Exporter les agriculteurs en CSV")
def export_users(modeladmin, request, queryset):
    response = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    response["Content-Disposition"] = (
        'attachment; filename="agriculteurs.csv"'
    )

    response.write("\ufeff")
    writer = csv.writer(response)

    writer.writerow([
        "Identifiant",
        "Email",
        "Compte actif",
        "Date inscription"
    ])

    for user in queryset.filter(is_staff=False):
        writer.writerow([
            user.username,
            user.email,
            user.is_active,
            user.date_joined.strftime("%Y-%m-%d")
        ])

    return response


admin.site.unregister(User)


@admin.register(User)
class FarmerUserAdmin(UserAdmin):

    inlines = [ProfileInline]

    list_display = (
        "username",
        "email",
        "account_type",
        "is_active",
        "prediction_count",
        "date_joined",
        "last_login"
    )

    list_filter = (
        "is_active",
        "is_staff",
        "date_joined"
    )

    search_fields = (
        "username",
        "email",
        "first_name",
        "last_name"
    )

    actions = [
        suspend_users,
        activate_users,
        export_users
    ]

    list_per_page = 25

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            total_predictions=Count("prediction")
        )

    @admin.display(description="Type de compte")
    def account_type(self, obj):
        return "Administrateur" if obj.is_staff else "Agriculteur"

    @admin.display(description="Estimations", ordering="total_predictions")
    def prediction_count(self, obj):
        return obj.total_predictions

    def has_delete_permission(self, request, obj=None):
        if not request.user.is_superuser:
            return False
        if obj and (obj.pk == request.user.pk or obj.is_staff):
            return False
        return super().has_delete_permission(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)

        if not request.user.is_superuser:
            actions.pop("export_users", None)
            actions.pop("suspend_users", None)
            actions.pop("activate_users", None)

        return actions


admin.site.register(Profile)

admin.site.site_header = "AGRI-PREDICT Morocco"
admin.site.site_title = "Administration agricole"
admin.site.index_title = "Centre de gestion et de supervision"
