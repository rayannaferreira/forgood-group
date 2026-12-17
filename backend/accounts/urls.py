from django.urls import path

from .views import register_beneficiary, register_donor

urlpatterns = [
    path("register/donor/", register_donor, name="register-donor"),
    path("register/beneficiary/", register_beneficiary, name="register-beneficiary"),
]
