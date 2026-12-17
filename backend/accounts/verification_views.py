from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from .email_verification import request_code, verify_code


class VerificationEmailSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)

    def validate_email(self, value):
        return value.lower()


class VerificationCodeSerializer(VerificationEmailSerializer):
    verification_code = serializers.RegexField(
        regex=r"\A[0-9]{6}\Z",
        trim_whitespace=False,
        write_only=True,
        help_text="Enter the six digits as a string, including leading zeros.",
    )


class SendThrottle(AnonRateThrottle):
    scope = "email_verification_send"
    rate = "10/min"


class ConfirmThrottle(AnonRateThrottle):
    scope = "email_verification_confirm"
    rate = "30/min"


class VerificationMessageSerializer(serializers.Serializer):
    message = serializers.CharField()


REQUEST_MESSAGE = "If this account is eligible, a verification code will be sent."
INVALID_CODE = "Invalid or expired verification code."
THROTTLED = OpenApiResponse(description="Too many requests. Wait before trying again.")


def _message_example(text):
    return OpenApiResponse(
        response=VerificationMessageSerializer,
        examples=[OpenApiExample("Success", value={"message": text})],
    )


@method_decorator(never_cache, name="dispatch")
class SendVerificationCodeView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [SendThrottle]

    @extend_schema(
        tags=["Email verification"],
        operation_id="send_verification_code",
        summary="Request an email verification code",
        description=(
            "Use a registered email. A new code expires after 10 minutes. "
            "Wait 60 seconds before requesting another. The same response "
            "is returned for unknown, inactive and already verified accounts."
        ),
        request=VerificationEmailSerializer,
        examples=[
            OpenApiExample(
                "Registered account",
                value={"email": "emma.wilson@example.com"},
                request_only=True,
            )
        ],
        responses={
            200: _message_example(REQUEST_MESSAGE),
            400: OpenApiResponse(description="Missing or invalid email address."),
            429: THROTTLED,
        },
    )
    def post(self, request):
        serializer = VerificationEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        request_code(serializer.validated_data["email"])
        return Response({"message": REQUEST_MESSAGE})


def _confirmation_schema(operation_id, success_message, *, legacy=False):
    return extend_schema(
        tags=["Email verification"],
        operation_id=operation_id,
        summary="Confirm an email address"
        if not legacy
        else "Confirm email (compatibility route)",
        deprecated=legacy,
        description=(
            "Submit the latest six-digit code once. Five incorrect codes block "
            "further attempts until the current 10-minute window ends. "
            "Email verification does not approve a beneficiary profile."
        ),
        request=VerificationCodeSerializer,
        examples=[
            OpenApiExample(
                "Replace with your code",
                value={
                    "email": "emma.wilson@example.com",
                    "verification_code": "012345",
                },
                request_only=True,
            )
        ],
        responses={
            200: _message_example(success_message),
            400: OpenApiResponse(
                response={"type": "object", "additionalProperties": {}},
                description="Invalid input, invalid code, expired code or exhausted attempts.",
                examples=[
                    OpenApiExample("Invalid code", value={"error": INVALID_CODE})
                ],
            ),
            429: THROTTLED,
        },
    )


@method_decorator(never_cache, name="dispatch")
class VerifyCodeView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ConfirmThrottle]
    success_message = "Account verified successfully."

    @_confirmation_schema("verify_code", success_message)
    def post(self, request):
        serializer = VerificationCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if not verify_code(data["email"], data["verification_code"]):
            return Response({"error": INVALID_CODE}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"message": self.success_message})


class VerifyEmailView(VerifyCodeView):
    """Keep the original client URL and response using the same validation."""

    success_message = "Email verified successfully."

    @_confirmation_schema("verify_email", success_message, legacy=True)
    def post(self, request):
        return super().post(request)
