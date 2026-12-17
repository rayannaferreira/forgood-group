from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    class Role(models.TextChoices):
        BENEFICIARY = "beneficiary", "Beneficiary"
        DONOR = "donor", "Donor"
        ADMIN = "admin", "Admin"

    user_id = models.AutoField(primary_key=True)

    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20)
    address = models.CharField(max_length=255)

    role = models.CharField(max_length=20, choices=Role.choices)

    is_verified = models.BooleanField(default=False)
    # Only the keyed digest is stored. The original code is sent by email.
    verification_code = models.CharField(
        max_length=64, blank=True, null=True, editable=False
    )
    verification_sent_at = models.DateTimeField(null=True, blank=True, editable=False)
    verification_attempts = models.PositiveSmallIntegerField(default=0, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = [
        "username",
        "first_name",
        "last_name",
        "phone",
        "address",
        "role",
    ]

    def __str__(self):
        return f"{self.first_name} {self.last_name} - {self.role}"


class Beneficiary(models.Model):
    class VerifiedStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    id = models.AutoField(primary_key=True)

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="beneficiary_profile"
    )

    driver_license = models.CharField(max_length=100)
    bio = models.TextField(blank=True, null=True)
    story = models.TextField(blank=True, null=True)

    profile_picture = models.ImageField(
        upload_to="beneficiaries/profile_pictures/", blank=True, null=True
    )

    pictures = models.TextField(blank=True, null=True)

    verified_status = models.CharField(
        max_length=20, choices=VerifiedStatus.choices, default=VerifiedStatus.PENDING
    )

    donations_received_qtd = models.IntegerField(default=0)
    total_received_value = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )

    def __str__(self):
        return f"Beneficiary: {self.user.first_name} {self.user.last_name}"


class Donor(models.Model):
    id = models.AutoField(primary_key=True)

    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="donor_profile"
    )

    bio = models.TextField(blank=True, null=True)

    profile_picture = models.ImageField(
        upload_to="donors/profile_pictures/", blank=True, null=True
    )

    show_donations_publicly = models.BooleanField(default=True)
    participate_ranking = models.BooleanField(default=True)

    donations_qtd = models.IntegerField(default=0)

    total_donation_values = models.DecimalField(
        max_digits=10, decimal_places=2, default=0
    )

    impact_score = models.IntegerField(default=0)

    def __str__(self):
        return f"Donor: {self.user.first_name} {self.user.last_name}"
