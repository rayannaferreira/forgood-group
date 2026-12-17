from django.urls import path

from .views import (
    AccountTokenRefreshView,
    login_user,
    register_beneficiary,
    register_donor,
)

urlpatterns = [
    path("register/donor/", register_donor, name="register-donor"),
    path("register/beneficiary/", register_beneficiary, name="register-beneficiary"),
    path("login/", login_user, name="login"),
    path("token/refresh/", AccountTokenRefreshView.as_view(), name="token_refresh"),
]
