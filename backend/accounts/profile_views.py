"""Authenticated access to the current account's contact information."""

from collections.abc import Mapping

from django.views.decorators.cache import never_cache
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import User
from .serializers import AuthenticatedUserSerializer


class ProfileFieldsSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "phone", "address")
        extra_kwargs = {
            "first_name": {"required": True, "allow_blank": False},
            "last_name": {"required": True, "allow_blank": False},
        }


class EditProfileSerializer(ProfileFieldsSerializer):
    # The original PUT endpoint supports sending just the fields that changed.
    class Meta(ProfileFieldsSerializer.Meta):
        extra_kwargs = {
            field: {"required": False, "allow_blank": False}
            for field in ProfileFieldsSerializer.Meta.fields
        }

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError(
                "Provide at least one of first_name, last_name, phone or address."
            )
        return attrs

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        # Avoid overwriting unrelated changes such as concurrent email verification.
        instance.save(update_fields=list(validated_data))
        return instance


class ProfileUpdateResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    user = ProfileFieldsSerializer()


UNAUTHORIZED = OpenApiResponse(description="Missing, invalid or expired access token.")
UPDATED = "Profile updated successfully."
CONTACT = {
    "first_name": "Jordan",
    "last_name": "Miller",
    "phone": "+12025550147",
    "address": "123 Example Street, Seattle, WA",
}
CHANGES = {"phone": "+12025550199", "address": "789 Example Road, Seattle, WA"}


@extend_schema(
    tags=["Profile"],
    operation_id="current_user",
    summary="Get my profile",
    description=(
        "Return the signed-in user's account details and linked profile IDs. "
        "Use the access token from login. No user ID is required."
    ),
    responses={
        200: OpenApiResponse(
            response=AuthenticatedUserSerializer,
            examples=[OpenApiExample("Donor", value={
                "user_id": 12,
                **CONTACT,
                "email": "jordan.miller@example.com",
                "role": "donor",
                "is_verified": False,
                "donor_id": 5,
                "beneficiary_id": None,
            })],
        ),
        401: UNAUTHORIZED,
    },
)
@never_cache
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def current_user(request):
    return Response(AuthenticatedUserSerializer(request.user).data)


@extend_schema(
    tags=["Profile"],
    operation_id="update_profile",
    summary="Update my profile",
    description=(
        "Send one or more of first_name, last_name, phone and address. "
        "Omitted fields keep their values. Other fields are ignored, except "
        "that a user_id different from the signed-in user's ID is rejected."
    ),
    request=EditProfileSerializer,
    examples=[OpenApiExample("Change contact details", value=CHANGES, request_only=True)],
    responses={
        200: OpenApiResponse(
            response=ProfileUpdateResponseSerializer,
            examples=[OpenApiExample("Updated", value={
                "message": UPDATED,
                "user": {**CONTACT, **CHANGES},
            })],
        ),
        400: OpenApiResponse(
            description="No editable fields or invalid input.",
            response={
                "type": "object",
                "additionalProperties": {"type": "array", "items": {"type": "string"}},
            },
            examples=[OpenApiExample("Blank phone", value={
                "phone": ["This field may not be blank."],
            })],
        ),
        401: UNAUTHORIZED,
        403: OpenApiResponse(description="The supplied user_id differs from your own."),
    },
)
@never_cache
@api_view(["PUT"])
@permission_classes([IsAuthenticated])
def update_profile(request):
    data = request.data
    if isinstance(data, Mapping) and "user_id" in data:
        if str(data["user_id"]) != str(request.user.pk):
            raise PermissionDenied("You can only update your own profile.")

    serializer = EditProfileSerializer(request.user, data=data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"message": UPDATED, "user": serializer.data})
