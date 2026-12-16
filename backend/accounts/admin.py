from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Beneficiary, Donor, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        (
            "ForGood profile",
            {
                "fields": ("phone", "address", "role", "is_verified", "created_at"),
            },
        ),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "ForGood profile",
            {
                "fields": (
                    "email",
                    "first_name",
                    "last_name",
                    "phone",
                    "address",
                    "role",
                ),
            },
        ),
    )
    readonly_fields = ("created_at",)
    list_display = (
        "email",
        "username",
        "first_name",
        "last_name",
        "role",
        "is_verified",
        "is_staff",
    )
    list_filter = ("role", "is_verified") + UserAdmin.list_filter


@admin.register(Beneficiary)
class BeneficiaryAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "verified_status",
        "donations_received_qtd",
        "total_received_value",
    )
    list_filter = ("verified_status",)
    search_fields = ("user__email", "user__first_name", "user__last_name")
    list_select_related = ("user",)


@admin.register(Donor)
class DonorAdmin(admin.ModelAdmin):
    list_display = ("user", "donations_qtd", "total_donation_values", "impact_score")
    list_filter = ("participate_ranking", "show_donations_publicly")
    search_fields = ("user__email", "user__first_name", "user__last_name")
    list_select_related = ("user",)
