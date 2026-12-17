from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q
from rest_framework import serializers
from rest_framework_simplejwt.exceptions import InvalidToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer

from .models import Beneficiary, Donor, User


class BaseRegistrationSerializer(serializers.ModelSerializer):
    # The project also uses the email address as the inherited username.
    email = serializers.EmailField(
        max_length=User._meta.get_field("username").max_length
    )
    password = serializers.CharField(
        write_only=True, trim_whitespace=False, style={"input_type": "password"}
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "password", "phone", "address")
        extra_kwargs = {
            "first_name": {"required": True, "allow_blank": False},
            "last_name": {"required": True, "allow_blank": False},
        }

    def validate_email(self, value):
        email = value.lower()
        username = User.normalize_username(email)
        if len(username) > User._meta.get_field("username").max_length:
            raise serializers.ValidationError("This email address is too long.")
        if self._email_taken(email):
            raise serializers.ValidationError("This email address is unavailable.")
        return email

    @staticmethod
    def _email_taken(email):
        return User.objects.filter(
            Q(email__iexact=email) | Q(username=User.normalize_username(email))
        ).exists()

    def validate(self, attrs):
        candidate = User(
            username=attrs["email"],
            email=attrs["email"],
            first_name=attrs["first_name"],
            last_name=attrs["last_name"],
        )
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages}) from exc
        return attrs

    def _create_account(self, validated_data, *, role, profile_model, **profile_data):
        email = validated_data["email"]
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=email,
                    role=role,
                    is_verified=False,
                    **validated_data,
                )
                profile_model.objects.create(user=user, **profile_data)
        except IntegrityError as exc:
            # A concurrent request may have registered the email after validation.
            if self._email_taken(email):
                raise serializers.ValidationError(
                    {"email": ["This email address is unavailable."]}
                ) from exc
            raise
        return user


class DonorRegisterSerializer(BaseRegistrationSerializer):
    def create(self, validated_data):
        return self._create_account(
            validated_data, role=User.Role.DONOR, profile_model=Donor
        )


class BeneficiaryRegisterSerializer(BaseRegistrationSerializer):
    driver_license = serializers.CharField(
        write_only=True,
        max_length=Beneficiary._meta.get_field("driver_license").max_length,
        help_text="Driver's license number. Use fictional values during development.",
    )

    class Meta(BaseRegistrationSerializer.Meta):
        fields = BaseRegistrationSerializer.Meta.fields + ("driver_license",)

    def create(self, validated_data):
        driver_license = validated_data.pop("driver_license")
        return self._create_account(
            validated_data,
            role=User.Role.BENEFICIARY,
            profile_model=Beneficiary,
            driver_license=driver_license,
            verified_status=Beneficiary.VerifiedStatus.PENDING,
        )


class RegistrationMessageSerializer(serializers.Serializer):
    message = serializers.CharField()


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(
        write_only=True, trim_whitespace=False, style={"input_type": "password"}
    )

    def validate_email(self, value):
        # Both registration endpoints store lowercase email addresses.
        return value.lower()


class AuthenticatedUserSerializer(serializers.ModelSerializer):
    donor_id = serializers.IntegerField(
        source="donor_profile.pk", read_only=True, allow_null=True
    )
    beneficiary_id = serializers.IntegerField(
        source="beneficiary_profile.pk", read_only=True, allow_null=True
    )

    class Meta:
        model = User
        fields = (
            "user_id",
            "first_name",
            "last_name",
            "email",
            "phone",
            "address",
            "role",
            "is_verified",
            "donor_id",
            "beneficiary_id",
        )
        read_only_fields = fields


class LoginResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = AuthenticatedUserSerializer()


class RefreshRequestSerializer(serializers.Serializer):
    refresh = serializers.CharField(
        write_only=True, help_text="Raw refresh token, without Bearer."
    )


class AccessTokenSerializer(serializers.Serializer):
    access = serializers.CharField()


class AccountTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        try:
            return super().validate(attrs)
        except User.DoesNotExist as exc:
            # Simple JWT 5.5.1 looks up the user when refreshing a token.
            raise InvalidToken("Token is invalid or expired") from exc
