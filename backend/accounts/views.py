from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .serializers import (
    BeneficiaryRegisterSerializer,
    DonorRegisterSerializer,
    RegistrationMessageSerializer,
)


DONOR_CREATED = "Donor account created successfully."
BENEFICIARY_CREATED = "Beneficiary account created successfully."


def _registration_responses(message, missing_field):
    return {
        201: OpenApiResponse(
            response=RegistrationMessageSerializer,
            description="User and linked profile created.",
            examples=[OpenApiExample("Created", value={"message": message})],
        ),
        400: OpenApiResponse(
            response={
                "type": "object",
                "additionalProperties": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            description="Validation errors grouped by field.",
            examples=[
                OpenApiExample(
                    "Email unavailable",
                    value={"email": ["This email address is unavailable."]},
                ),
                OpenApiExample(
                    "Missing " + missing_field.replace("_", " "),
                    value={missing_field: ["This field is required."]},
                ),
            ],
        ),
    }


@extend_schema(
    tags=["Accounts"],
    operation_id="register_donor",
    summary="Register a donor",
    description=(
        "Create an unverified user and a linked donor profile. All six fields "
        "are required. Use a unique email address and a password that meets "
        "the Django password policy. No access token is required or returned."
    ),
    request=DonorRegisterSerializer,
    examples=[
        OpenApiExample(
            "Donor registration",
            request_only=True,
            value={
                "first_name": "Jordan",
                "last_name": "Miller",
                "email": "jordan.miller@example.com",
                "password": "DemoOnly!7BlueRiver",
                "phone": "+12025550147",
                "address": "123 Example Street, Seattle, WA",
            },
        ),
    ],
    responses=_registration_responses(DONOR_CREATED, "phone"),
)
@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def register_donor(request):
    serializer = DonorRegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"message": DONOR_CREATED}, status=status.HTTP_201_CREATED)


@extend_schema(
    tags=["Accounts"],
    operation_id="register_beneficiary",
    summary="Register a beneficiary",
    description=(
        "Create an unverified user and a pending beneficiary profile. "
        "All seven fields are required. The email must be available across "
        "all account types. No token is required or issued."
    ),
    request=BeneficiaryRegisterSerializer,
    examples=[
        OpenApiExample(
            "Beneficiary registration",
            request_only=True,
            value={
                "first_name": "Emma",
                "last_name": "Wilson",
                "email": "emma.wilson@example.com",
                "password": "DemoOnly!8GreenLake",
                "phone": "+12025550148",
                "address": "456 Example Avenue, Seattle, WA",
                "driver_license": "DEMO-000123",
            },
        ),
    ],
    responses=_registration_responses(BENEFICIARY_CREATED, "driver_license"),
)
@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def register_beneficiary(request):
    serializer = BeneficiaryRegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"message": BENEFICIARY_CREATED}, status=status.HTTP_201_CREATED)
