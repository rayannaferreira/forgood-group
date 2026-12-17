from django.contrib.auth import authenticate
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from .serializers import (
    AccessTokenSerializer,
    AccountTokenRefreshSerializer,
    AuthenticatedUserSerializer,
    BeneficiaryRegisterSerializer,
    DonorRegisterSerializer,
    LoginResponseSerializer,
    LoginSerializer,
    RefreshRequestSerializer,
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


@extend_schema(
    tags=["Authentication"],
    operation_id="login_user",
    summary="Log in with email and password",
    description=(
        "Sign in with an active account. Email verification and beneficiary "
        "approval are separate from login. The response identifies the linked "
        "profile and returns access and refresh tokens."
    ),
    request=LoginSerializer,
    examples=[
        OpenApiExample(
            "Donor",
            request_only=True,
            value={
                "email": "jordan.miller@example.com",
                "password": "DemoOnly!7BlueRiver",
            },
        ),
        OpenApiExample(
            "Beneficiary",
            request_only=True,
            value={
                "email": "emma.wilson@example.com",
                "password": "DemoOnly!8GreenLake",
            },
        ),
    ],
    responses={
        200: OpenApiResponse(
            response=LoginResponseSerializer,
            description="Authenticated user and token pair. Example tokens are placeholders.",
            examples=[
                OpenApiExample(
                    "Donor login",
                    value={
                        "message": "Login successful.",
                        "access": "<access-token>",
                        "refresh": "<refresh-token>",
                        "user": {
                            "user_id": 12,
                            "first_name": "Jordan",
                            "last_name": "Miller",
                            "email": "jordan.miller@example.com",
                            "phone": "+12025550147",
                            "address": "123 Example Street, Seattle, WA",
                            "role": "donor",
                            "is_verified": False,
                            "donor_id": 5,
                            "beneficiary_id": None,
                        },
                    },
                ),
            ],
        ),
        400: OpenApiResponse(
            response={
                "type": "object",
                "properties": {
                    "error": {"type": "string"},
                    "email": {"type": "array", "items": {"type": "string"}},
                    "password": {"type": "array", "items": {"type": "string"}},
                },
            },
            description="Invalid credentials, inactive account or missing fields.",
            examples=[
                OpenApiExample(
                    "Invalid credentials", value={"error": "Invalid email or password."}
                ),
                OpenApiExample(
                    "Missing password", value={"password": ["This field is required."]}
                ),
            ],
        ),
    },
)
@never_cache
@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def login_user(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = authenticate(request=request, **serializer.validated_data)

    if user is None or not user.is_active:
        return Response(
            {"error": "Invalid email or password."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    refresh = RefreshToken.for_user(user)
    return Response(
        {
            "message": "Login successful.",
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": AuthenticatedUserSerializer(user).data,
        }
    )


@extend_schema_view(
    post=extend_schema(
        tags=["Authentication"],
        operation_id="refresh_access_token",
        summary="Refresh an access token",
        description=(
            "Send the raw refresh token from login in the JSON body. "
            "Keep the original refresh token until it expires."
        ),
        request=RefreshRequestSerializer,
        examples=[
            OpenApiExample(
                "Refresh token from login",
                request_only=True,
                value={"refresh": "<paste-refresh-token-here>"},
            ),
        ],
        responses={
            200: OpenApiResponse(
                response=AccessTokenSerializer,
                description="New access token.",
                examples=[
                    OpenApiExample("Renewed", value={"access": "<new-access-token>"})
                ],
            ),
            400: OpenApiResponse(
                response={
                    "type": "object",
                    "properties": {
                        "refresh": {"type": "array", "items": {"type": "string"}}
                    },
                },
                description="Missing or blank refresh token.",
                examples=[
                    OpenApiExample(
                        "Missing token", value={"refresh": ["This field is required."]}
                    )
                ],
            ),
            401: OpenApiResponse(
                response={
                    "type": "object",
                    "properties": {
                        "detail": {"type": "string"},
                        "code": {"type": "string"},
                    },
                },
                description="Invalid or expired refresh token, or account no longer active.",
                examples=[
                    OpenApiExample(
                        "Invalid token",
                        value={"detail": "Token is invalid", "code": "token_not_valid"},
                    ),
                ],
            ),
        },
    )
)
@method_decorator(never_cache, name="dispatch")
class AccountTokenRefreshView(TokenRefreshView):
    serializer_class = AccountTokenRefreshSerializer
