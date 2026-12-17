from django.urls import path

from .views import register_donor

urlpatterns = [
    path("register/donor/", register_donor, name="register-donor"),
]
