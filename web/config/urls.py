from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from accounts import views as accounts_views
from dashboard import views as dashboard_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", accounts_views.home, name="home"),

    path("accounts/login/",
         auth_views.LoginView.as_view(
             template_name="accounts/login.html"
         ), name="login"),

    path("accounts/logout/",
         auth_views.LogoutView.as_view(),
         name="logout"),

    path("accounts/register/",
         accounts_views.register, name="register"),

    path("farmer/",
         dashboard_views.farmer_dashboard,
         name="farmer_dashboard"),

    path("management/",
         dashboard_views.admin_dashboard,
         name="admin_dashboard"),
]

from predictions import views as prediction_views

urlpatterns += [
    path("predictions/new/",
         prediction_views.prediction_create,
         name="prediction_create"),

    path("predictions/history/",
         prediction_views.history,
         name="prediction_history"),

    path("options/<str:resource>/",
         prediction_views.options,
         name="prediction_options"),
]

urlpatterns += [
    path(
        "predictions/result/<int:pk>/",
        prediction_views.prediction_result,
        name="prediction_result"
    ),
]


from predictions import mobile_api

urlpatterns += [
    path("api/mobile/login/", mobile_api.mobile_login),
    path("api/mobile/register/", mobile_api.mobile_register),
    path("api/mobile/logout/", mobile_api.mobile_logout),
    path("api/mobile/profile/", mobile_api.mobile_profile),
    path("api/mobile/options/<str:resource>/", mobile_api.mobile_options),
    path("api/mobile/predict/", mobile_api.mobile_predict),
    path("api/mobile/history/", mobile_api.mobile_history),
]


urlpatterns += [

    path(
        "accounts/profile/",
        accounts_views.account_settings,
        name="account_settings"
    ),

    path(
        "accounts/password/",
        auth_views.PasswordChangeView.as_view(
            template_name="accounts/password.html",
            success_url="/accounts/profile/"
        ),
        name="account_password"
    ),

]


urlpatterns += [
    path(
        "api/mobile/account/",
        mobile_api.mobile_account
    ),
    path(
        "api/mobile/password/",
        mobile_api.mobile_change_password
    ),
]


urlpatterns += [
    path(
        "api/mobile/predictions/<int:pk>/",
        mobile_api.mobile_prediction_details
    ),
]

