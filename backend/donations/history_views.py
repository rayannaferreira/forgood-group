"""JWT-scoped histories, approved beneficiary pages and public donor ranking."""

from decimal import Decimal

from django.db.models import Count, F, Prefetch, Q, Sum
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from accounts.models import Beneficiary, Donor, User

from .donation_services import donation_details
from .donation_views import DonationAPI, IsBeneficiary, IsDonor, LOGIN
from .history_serializers import (
    HistoryEntrySerializer,
    RankingSerializer,
    ReceivingHistorySerializer,
    RecipientHistorySerializer,
)
from .models import Comment, Donation, Wishlist


PRIVATE_ERRORS = {
    401: LOGIN,
    403: OpenApiResponse(
        description="Wrong role or requested profile does not match the token."
    ),
}


def private_history(request, key, profile):
    # Accept old clients passing their own profile ID. The JWT is always authoritative.
    if any(value != str(profile.pk) for value in request.query_params.getlist(key)):
        raise PermissionDenied("Only your own history is available.")
    comments = Comment.objects.select_related("author").order_by("created_at", "pk")
    return donation_details(request.user).prefetch_related(
        Prefetch("comments", queryset=comments)
    )


class DonationHistoryView(DonationAPI):
    permission_classes = [IsAuthenticated, IsDonor]

    @extend_schema(
        tags=["History"],
        operation_id="donation_history",
        summary="View my donation history",
        description="Newest first. Includes cancelled donations and participant comments.",
        responses={200: HistoryEntrySerializer(many=True), **PRIVATE_ERRORS},
    )
    def get(self, request):
        rows = private_history(request, "donor_id", request.user.donor_profile)
        return Response(
            HistoryEntrySerializer(rows, many=True, context={"request": request}).data
        )


class ReceivingHistoryView(DonationAPI):
    permission_classes = [IsAuthenticated, IsBeneficiary]

    @extend_schema(
        tags=["History"],
        operation_id="receiving_history",
        summary="View my receiving history",
        description="All records for my wishlists. Only delivered donations contribute to received value.",
        responses={200: ReceivingHistorySerializer, **PRIVATE_ERRORS},
    )
    def get(self, request):
        rows = list(
            private_history(request, "beneficiary_id", request.user.beneficiary_profile)
        )
        delivered = [row for row in rows if row.status == Donation.Status.DELIVERED]
        cancelled = sum(row.status == Donation.Status.CANCELLED for row in rows)
        summary = {
            "total_donations": len(rows),
            "delivered_donations": len(delivered),
            "in_progress_donations": len(rows) - len(delivered) - cancelled,
            "cancelled_donations": cancelled,
            "total_received_value": sum(
                (row.donation_value for row in delivered), Decimal("0.00")
            ),
        }
        return Response(
            ReceivingHistorySerializer(
                {"summary": summary, "donations": rows},
                context={"request": request},
            ).data
        )


class PublicHistoryAPI(DonationAPI):
    authentication_classes = []
    permission_classes = [AllowAny]


class RecipientHistoryView(PublicHistoryAPI):
    @extend_schema(
        tags=["Public"],
        operation_id="recipient_history",
        summary="View a beneficiary's public history",
        description="Use the beneficiary profile ID from a wishlist. Only approved active accounts, "
        "visible lists and confirmed deliveries are included. Messages and receipts stay private.",
        responses={
            200: RecipientHistorySerializer,
            404: OpenApiResponse(description="No public profile for that ID."),
        },
    )
    def get(self, request, beneficiary_id):
        profile = get_object_or_404(
            Beneficiary.objects.select_related("user"),
            pk=beneficiary_id,
            verified_status=Beneficiary.VerifiedStatus.APPROVED,
            user__is_active=True,
            user__role=User.Role.BENEFICIARY,
        )
        lists = (
            profile.wishlists.filter(
                status__in=(Wishlist.Status.ACTIVE, Wishlist.Status.COMPLETED),
            )
            .prefetch_related("items")
            .order_by("-created_at", "-pk")
        )
        active = [row for row in lists if row.status == Wishlist.Status.ACTIVE]
        completed = [row for row in lists if row.status == Wishlist.Status.COMPLETED]
        delivered = list(
            Donation.objects.filter(
                wishlist_item__wishlist__in=lists,
                status=Donation.Status.DELIVERED,
            )
            .select_related("donor__user", "wishlist_item__wishlist")
            .order_by("-delivered_at", "-pk")
        )
        total = sum((row.donation_value for row in delivered), Decimal("0.00"))
        # Match the public totals to the visible records without changing stored profile data.
        profile.donations_received_qtd = len(delivered)
        profile.total_received_value = total
        payload = {
            "beneficiary": profile,
            "impact": {
                "donations_received": len(delivered),
                "total_received_value": total,
                "delivered_items": len({row.wishlist_item_id for row in delivered}),
                "active_wishlists": len(active),
                "completed_wishlists": len(completed),
            },
            "active_wishlists": active,
            "completed_wishlists": completed,
            "previous_donations": delivered,
        }
        return Response(
            RecipientHistorySerializer(payload, context={"request": request}).data
        )


class DonorRankingView(PublicHistoryAPI):
    @extend_schema(
        tags=["Public"],
        operation_id="donor_ranking",
        summary="View the donor ranking",
        description="Ten points per non-cancelled donation plus 25 for each confirmed delivery. "
        "Only active donors who participate and have a qualifying donation are ranked.",
        responses={200: RankingSerializer(many=True)},
    )
    def get(self, request):
        qualifying = ~Q(donations__status=Donation.Status.CANCELLED)
        donors = (
            Donor.objects.filter(
                participate_ranking=True,
                user__is_active=True,
                user__role=User.Role.DONOR,
            )
            .select_related("user")
            .annotate(
                qualifying_count=Count("donations", filter=qualifying),
                delivery_count=Count(
                    "donations", filter=Q(donations__status=Donation.Status.DELIVERED)
                ),
                qualifying_value=Sum("donations__donation_value", filter=qualifying),
            )
            .filter(qualifying_count__gt=0)
            .annotate(points=F("qualifying_count") * 10 + F("delivery_count") * 25)
            .order_by("-points", "-delivery_count", "-qualifying_count", "pk")
        )
        ranking = []
        for position, donor in enumerate(donors, start=1):
            public = donor.show_donations_publicly
            picture = None
            if public and donor.profile_picture:
                picture = request.build_absolute_uri(donor.profile_picture.url)
            ranking.append(
                {
                    "position": position,
                    "donor_id": donor.pk if public else None,
                    "donor": (donor.user.get_full_name() or "Donor")
                    if public
                    else "Anonymous donor",
                    "profile_picture": picture,
                    "total_donations": donor.qualifying_count,
                    "delivered_donations": donor.delivery_count,
                    "total_value": donor.qualifying_value if public else None,
                    "impact_score": donor.points,
                    "show_donations_publicly": public,
                }
            )
        return Response(RankingSerializer(ranking, many=True).data)
