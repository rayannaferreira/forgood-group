from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .serializers import DonorRegisterSerializer, RegistrationMessageSerializer


DONOR_CREATED = "Donor account created successfully."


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
    responses={
        201: OpenApiResponse(
            response=RegistrationMessageSerializer,
            description="User and donor profile created.",
            examples=[
                OpenApiExample("Created", value={"message": DONOR_CREATED}),
            ],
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
                    "Missing phone",
                    value={"phone": ["This field is required."]},
                ),
            ],
        ),
    },
)
@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def register_donor(request):
    serializer = DonorRegisterSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"message": DONOR_CREATED}, status=status.HTTP_201_CREATED)
