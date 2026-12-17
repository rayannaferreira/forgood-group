"""Input validation and participant-facing donation responses."""

from django.urls import reverse
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import Comment, Donation
from .serializers import ProductPictureField, WishlistItemHistorySerializer


class DonationInput(serializers.Serializer):
    def validate(self, attrs):
        extra = set(self.initial_data) - set(self.fields)
        if extra:
            raise serializers.ValidationError({
                key: "This field cannot be submitted here." for key in sorted(extra)
            })
        return attrs


class CreateDonationSerializer(DonationInput):
    wishlist_item = serializers.IntegerField(min_value=1, max_value=2147483647)


class UpdateTrackingSerializer(DonationInput):
    donation_id = serializers.IntegerField(min_value=1, max_value=2147483647)
    status = serializers.ChoiceField(
        choices=("pending", "purchased", "shipped", "cancelled"), required=False,
    )
    tracking_number = serializers.CharField(max_length=100, required=False)
    tracking_status = serializers.CharField(max_length=100, required=False)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if not (attrs.keys() - {"donation_id"}):
            raise serializers.ValidationError("Add a status, tracking number or tracking update.")
        return attrs


class ConfirmReceiptSerializer(DonationInput):
    thank_you_comment = serializers.CharField(max_length=1000, required=False)


class ReceiptUploadSerializer(ConfirmReceiptSerializer):
    received_picture = ProductPictureField(
        required=False, help_text="Optional JPEG, PNG or WebP, up to 5 MiB and 16 megapixels."
    )


class ReceiptCommentSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.get_full_name", read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "author", "author_name", "donation", "text", "comment_type", "created_at")
        read_only_fields = fields


class DonationSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="wishlist_item.name", read_only=True)
    wishlist_title = serializers.CharField(source="wishlist_item.wishlist.title", read_only=True)
    wishlist_id = serializers.IntegerField(source="wishlist_item.wishlist_id", read_only=True)
    beneficiary_name = serializers.CharField(
        source="wishlist_item.wishlist.beneficiary.user.get_full_name", read_only=True,
    )
    donor_name = serializers.SerializerMethodField()
    received_picture = serializers.SerializerMethodField(allow_null=True)
    thank_you_comment = serializers.SerializerMethodField(allow_null=True)

    class Meta:
        model = Donation
        fields = (
            "id", "wishlist_item", "item_name", "wishlist_id", "wishlist_title",
            "donor", "donor_name", "beneficiary_name", "status", "donation_value",
            "tracking_number", "tracking_status", "donated_at", "delivered_at",
            "received_picture", "thank_you_comment",
        )
        read_only_fields = fields

    def get_donor_name(self, obj) -> str:
        return obj.donor.user.get_full_name() or "Donor"

    def get_received_picture(self, obj) -> str | None:
        if not obj.received_picture:
            return None
        path = reverse("donation-receipt-picture", kwargs={"donation_id": obj.pk})
        return self.context["request"].build_absolute_uri(path)

    @extend_schema_field(ReceiptCommentSerializer(allow_null=True))
    def get_thank_you_comment(self, obj):
        notes = getattr(obj, "receipt_notes", None)
        if notes is None:
            notes = obj.comments.filter(
                comment_type=Comment.CommentType.THANK_YOU
            ).select_related("author").order_by("-created_at", "-id")[:1]
        return ReceiptCommentSerializer(notes[0]).data if notes else None


class ReceivedDonationSerializer(DonationSerializer):
    wishlist_item = WishlistItemHistorySerializer(read_only=True)


class DonationResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    donation = DonationSerializer()


class ReceiptResponseSerializer(serializers.Serializer):
    detail = serializers.CharField()
    donation = ReceivedDonationSerializer()
