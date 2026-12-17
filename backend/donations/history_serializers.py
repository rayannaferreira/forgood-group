"""Separate representations for the two participants and for public readers."""

from rest_framework import serializers

from .donation_serializers import ReceivedDonationSerializer, ReceiptCommentSerializer
from .models import Donation, Wishlist
from .serializers import PublicBeneficiarySerializer, WishlistItemHistorySerializer


class HistoryEntrySerializer(ReceivedDonationSerializer):
    donor_id = serializers.IntegerField(read_only=True)
    beneficiary_id = serializers.IntegerField(
        source="wishlist_item.wishlist.beneficiary_id",
        read_only=True,
    )
    comments = ReceiptCommentSerializer(many=True, read_only=True)

    class Meta(ReceivedDonationSerializer.Meta):
        fields = ReceivedDonationSerializer.Meta.fields + (
            "donor_id",
            "beneficiary_id",
            "comments",
        )
        read_only_fields = fields


class ReceivingSummarySerializer(serializers.Serializer):
    total_donations = serializers.IntegerField()
    delivered_donations = serializers.IntegerField()
    in_progress_donations = serializers.IntegerField()
    cancelled_donations = serializers.IntegerField()
    total_received_value = serializers.DecimalField(max_digits=22, decimal_places=2)


class ReceivingHistorySerializer(serializers.Serializer):
    summary = ReceivingSummarySerializer()
    donations = HistoryEntrySerializer(many=True)


class PublicWishlistSerializer(serializers.ModelSerializer):
    items = WishlistItemHistorySerializer(many=True, read_only=True)

    class Meta:
        model = Wishlist
        fields = (
            "id",
            "title",
            "description",
            "category",
            "status",
            "created_at",
            "items",
        )
        read_only_fields = fields


class PublicDeliverySerializer(serializers.ModelSerializer):
    item = WishlistItemHistorySerializer(source="wishlist_item", read_only=True)
    wishlist_id = serializers.IntegerField(
        source="wishlist_item.wishlist_id", read_only=True
    )
    wishlist_title = serializers.CharField(
        source="wishlist_item.wishlist.title", read_only=True
    )
    donor_name = serializers.SerializerMethodField()

    class Meta:
        model = Donation
        fields = (
            "id",
            "item",
            "wishlist_id",
            "wishlist_title",
            "donor_name",
            "status",
            "donated_at",
            "delivered_at",
            "donation_value",
        )
        read_only_fields = fields

    def get_donor_name(self, obj) -> str:
        donor = obj.donor
        if not donor.show_donations_publicly or not donor.user.is_active:
            return "Anonymous donor"
        return donor.user.get_full_name() or "Anonymous donor"


class ImpactSerializer(serializers.Serializer):
    donations_received = serializers.IntegerField()
    total_received_value = serializers.DecimalField(max_digits=22, decimal_places=2)
    delivered_items = serializers.IntegerField()
    active_wishlists = serializers.IntegerField()
    completed_wishlists = serializers.IntegerField()


class RecipientHistorySerializer(serializers.Serializer):
    beneficiary = PublicBeneficiarySerializer()
    impact = ImpactSerializer()
    active_wishlists = PublicWishlistSerializer(many=True)
    completed_wishlists = PublicWishlistSerializer(many=True)
    previous_donations = PublicDeliverySerializer(many=True)


class RankingSerializer(serializers.Serializer):
    position = serializers.IntegerField()
    donor_id = serializers.IntegerField(allow_null=True)
    donor = serializers.CharField()
    profile_picture = serializers.CharField(allow_null=True)
    total_donations = serializers.IntegerField()
    delivered_donations = serializers.IntegerField()
    total_value = serializers.DecimalField(
        max_digits=22, decimal_places=2, allow_null=True
    )
    impact_score = serializers.IntegerField()
    show_donations_publicly = serializers.BooleanField()
