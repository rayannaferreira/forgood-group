"""Authenticated donation, tracking and receipt endpoints."""

from django.http import FileResponse, Http404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User

from . import donation_services as services
from .donation_serializers import (
    ConfirmReceiptSerializer,
    CreateDonationSerializer,
    DonationResponseSerializer,
    DonationSerializer,
    ReceiptResponseSerializer,
    ReceiptUploadSerializer,
    ReceivedDonationSerializer,
    UpdateTrackingSerializer,
)


class IsDonor(BasePermission):
    message = "A donor account is required."

    def has_permission(self, request, view):
        return request.user.role == User.Role.DONOR and hasattr(request.user, "donor_profile")


class IsBeneficiary(BasePermission):
    message = "A beneficiary account is required."

    def has_permission(self, request, view):
        return request.user.role == User.Role.BENEFICIARY and hasattr(request.user, "beneficiary_profile")


LOGIN = OpenApiResponse(description="Missing, invalid or expired access token.")
MISSING = OpenApiResponse(description="Record not found or outside your donations.")
WRITE_ERRORS = {
    400: OpenApiResponse(description="Invalid or unexpected fields."),
    401: LOGIN,
    403: OpenApiResponse(description="Incorrect account role or missing profile."),
    404: MISSING,
    409: OpenApiResponse(description="Item unavailable or incompatible donation state."),
}


@method_decorator(never_cache, name="dispatch")
class DonationAPI(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]


class CreateDonationView(DonationAPI):
    permission_classes = [IsAuthenticated, IsDonor]

    @extend_schema(
        tags=["Donations"], operation_id="create_donation", summary="Reserve an item",
        description="Send the wishlist item ID. The server takes the donor from the token "
                    "and the value from the current estimate. No payment is processed.",
        request=CreateDonationSerializer,
        examples=[OpenApiExample("Available item", request_only=True, value={"wishlist_item": 1})],
        responses={201: DonationResponseSerializer, **WRITE_ERRORS},
    )
    def post(self, request):
        data = CreateDonationSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        donation = services.reserve_item(request.user, **data.validated_data)
        return Response({
            "message": "Donation created successfully.",
            "donation": DonationSerializer(donation, context={"request": request}).data,
        }, status=status.HTTP_201_CREATED)


class DonationListView(DonationAPI):
    @extend_schema(
        tags=["Donations"], operation_id="list_my_donations",
        summary="List donations I sent or received",
        description="Includes pending and completed records involving the signed-in account.",
        responses={200: DonationSerializer(many=True), 401: LOGIN},
    )
    def get(self, request):
        rows = services.donation_details(request.user)
        return Response(DonationSerializer(rows, many=True, context={"request": request}).data)


class DonationDetailView(DonationAPI):
    @extend_schema(
        tags=["Donations"], operation_id="retrieve_my_donation",
        summary="Check my donation and tracking information",
        responses={200: DonationSerializer, 401: LOGIN, 404: MISSING},
    )
    def get(self, request, donation_id):
        row = get_object_or_404(services.donation_details(request.user), pk=donation_id)
        return Response(DonationSerializer(row, context={"request": request}).data)


class UpdateTrackingView(DonationAPI):
    permission_classes = [IsAuthenticated, IsDonor]

    @extend_schema(
        tags=["Donations"], operation_id="update_tracking", summary="Update shipment tracking",
        description="Only the donor can update a shipment. A tracking number is required "
                    "for shipped. Cancellation is possible before shipping. "
                    "Only the beneficiary can confirm delivery.",
        request=UpdateTrackingSerializer,
        examples=[
            OpenApiExample("Ship", request_only=True, value={
                "donation_id": 1, "status": "shipped",
                "tracking_number": "DEMO-1001", "tracking_status": "In transit",
            }),
            OpenApiExample("Purchase", request_only=True, value={
                "donation_id": 1, "status": "purchased",
            }),
            OpenApiExample("Cancel before shipping", request_only=True, value={
                "donation_id": 1, "status": "cancelled",
            }),
        ],
        responses={200: DonationResponseSerializer, **WRITE_ERRORS},
    )
    def put(self, request):
        data = UpdateTrackingSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        donation = services.update_tracking(request.user, **data.validated_data)
        return Response({
            "message": "Tracking updated successfully.",
            "donation": DonationSerializer(donation, context={"request": request}).data,
        })


class ConfirmReceiptView(DonationAPI):
    permission_classes = [IsAuthenticated, IsBeneficiary]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    @extend_schema(
        tags=["Donations"], operation_id="confirm_receipt", summary="Confirm receipt of an item",
        description="Only the beneficiary can confirm actual receipt, including a handoff "
                    "without carrier tracking. The confirmation is final. Send {} for "
                    "confirmation alone or use multipart/form-data for an optional image.",
        request={
            "application/json": ConfirmReceiptSerializer,
            "multipart/form-data": ReceiptUploadSerializer,
            "application/x-www-form-urlencoded": ConfirmReceiptSerializer,
        },
        examples=[OpenApiExample("Thank you", request_only=True, value={
            "thank_you_comment": "Thank you for the backpack!",
        })],
        responses={200: ReceiptResponseSerializer, **WRITE_ERRORS},
    )
    def patch(self, request, donation_id):
        kind = (request.content_type or "").partition(";")[0].strip().lower()
        form = ReceiptUploadSerializer if kind == "multipart/form-data" else ConfirmReceiptSerializer
        data = form(data=request.data)
        data.is_valid(raise_exception=True)
        donation = services.confirm_receipt(request.user, donation_id, **data.validated_data)
        return Response({
            "detail": "Recebimento confirmado com sucesso.",
            "donation": ReceivedDonationSerializer(donation, context={"request": request}).data,
        })


class ReceiptPictureView(DonationAPI):
    @extend_schema(
        tags=["Donations"], operation_id="get_receipt_picture", summary="View a private receipt photo",
        responses={(200, "image/jpeg"): OpenApiTypes.BINARY, 401: LOGIN, 404: MISSING},
    )
    def get(self, request, donation_id):
        donation = get_object_or_404(services.participant_donations(request.user), pk=donation_id)
        if not donation.received_picture:
            raise Http404
        try:
            photo = donation.received_picture.open("rb")
        except FileNotFoundError as exc:
            raise Http404 from exc
        return FileResponse(photo, content_type="image/jpeg", filename="receipt.jpg")
