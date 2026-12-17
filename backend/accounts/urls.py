from django.urls import path

from .profile_views import current_user, update_profile
from .verification_views import (
    SendVerificationCodeView,
    VerifyCodeView,
    VerifyEmailView,
)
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
    path(
        "send-verification-code/",
        SendVerificationCodeView.as_view(),
        name="send-verification-code",
    ),
    path("verify-code/", VerifyCodeView.as_view(), name="verify-code"),
    path("verify-email/", VerifyEmailView.as_view(), name="verify-email"),
    path("me/", current_user, name="current-user"),
    path("update-profile/", update_profile, name="update-profile"),
]
