"""Request and response formats for wishlists and their items."""

from decimal import Decimal
from io import BytesIO
from uuid import uuid4

from django.core.files.base import ContentFile
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field
from PIL import Image, ImageOps
from rest_framework import serializers

from accounts.models import Beneficiary

from .models import Wishlist, WishlistItem


class PublicBeneficiarySerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(source="user.first_name", read_only=True)
    last_name = serializers.CharField(source="user.last_name", read_only=True)

    class Meta:
        model = Beneficiary
        fields = (
            "id",
            "first_name",
            "last_name",
            "bio",
            "story",
            "profile_picture",
            "verified_status",
            "donations_received_qtd",
            "total_received_value",
        )
        read_only_fields = fields


class WishlistItemHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = WishlistItem
        fields = (
            "id",
            "name",
            "reason",
            "amazon_link",
            "picture",
            "estimated_value",
            "status",
            "created_at",
        )
        read_only_fields = fields


class WishlistItemSerializer(WishlistItemHistorySerializer):
    class Meta(WishlistItemHistorySerializer.Meta):
        fields = ("wishlist",) + WishlistItemHistorySerializer.Meta.fields
        read_only_fields = fields


class WishlistSerializer(serializers.ModelSerializer):
    beneficiary = PublicBeneficiarySerializer(read_only=True)
    items = WishlistItemHistorySerializer(many=True, read_only=True)

    class Meta:
        model = Wishlist
        fields = (
            "id",
            "beneficiary",
            "title",
            "description",
            "category",
            "status",
            "created_at",
            "items",
        )
        read_only_fields = fields


class CreateWishlistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wishlist
        fields = ("title", "description", "category")

    def validate(self, attrs):
        if {
            "beneficiary",
            "beneficiary_id",
            "status",
            "items",
        } & self.initial_data.keys():
            raise serializers.ValidationError(
                "Send only title, description and category. Add items separately."
            )
        return attrs


class CreatedWishlistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wishlist
        fields = (
            "id",
            "beneficiary",
            "title",
            "description",
            "category",
            "status",
            "created_at",
        )
        read_only_fields = fields


class WishlistCreatedResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    wishlist = CreatedWishlistSerializer()


class ItemCreatedResponseSerializer(serializers.Serializer):
    message = serializers.CharField()
    item = WishlistItemSerializer()


@extend_schema_field(OpenApiTypes.BINARY)
class ProductPictureField(serializers.ImageField):
    """Store a normalized product photo without the original filename or EXIF."""

    def to_internal_value(self, data):
        if getattr(data, "size", 0) > 5 * 1024 * 1024:
            raise serializers.ValidationError("The picture must be at most 5 MiB.")
        try:
            upload = super().to_internal_value(data)
            with Image.open(upload) as image:
                if image.format not in {"JPEG", "PNG", "WEBP"}:
                    raise serializers.ValidationError("Use a JPEG, PNG or WebP image.")
                if image.width * image.height > 16_000_000:
                    raise serializers.ValidationError(
                        "The picture exceeds 16 megapixels."
                    )
                image = ImageOps.exif_transpose(image).convert("RGBA")
                image.thumbnail((1600, 1600))
                background = Image.new("RGB", image.size, "white")
                background.paste(image, mask=image.getchannel("A"))
                output = BytesIO()
                background.save(output, format="JPEG", quality=88)
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            raise serializers.ValidationError("Invalid image.") from exc
        return ContentFile(output.getvalue(), name=f"{uuid4().hex}.jpg")


class EditWishlistItemSerializer(serializers.ModelSerializer):
    estimated_value = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01")
    )

    class Meta:
        model = WishlistItem
        fields = ("name", "reason", "amazon_link", "estimated_value")

    def validate_amazon_link(self, value):
        if not value.lower().startswith(("http://", "https://")):
            raise serializers.ValidationError("Use an HTTP or HTTPS product URL.")
        return value

    def validate(self, attrs):
        if "status" in self.initial_data:
            raise serializers.ValidationError(
                {"status": "Item status is managed by the server."}
            )
        if self.instance is not None and (
            "wishlist" in self.initial_data or "wishlist_id" in self.initial_data
        ):
            raise serializers.ValidationError({"wishlist": "An item cannot be moved."})
        if not attrs:
            raise serializers.ValidationError("Provide at least one editable field.")
        return attrs


class CreateWishlistItemSerializer(EditWishlistItemSerializer):
    wishlist = serializers.IntegerField(min_value=1, max_value=2147483647)

    class Meta(EditWishlistItemSerializer.Meta):
        fields = ("wishlist",) + EditWishlistItemSerializer.Meta.fields


class ItemUploadSerializer(EditWishlistItemSerializer):
    picture = ProductPictureField(
        required=False, help_text="JPEG, PNG or WebP up to 5 MiB."
    )

    class Meta(EditWishlistItemSerializer.Meta):
        fields = EditWishlistItemSerializer.Meta.fields + ("picture",)


class CreateItemUploadSerializer(ItemUploadSerializer):
    wishlist = serializers.IntegerField(min_value=1, max_value=2147483647)

    class Meta(ItemUploadSerializer.Meta):
        fields = ("wishlist",) + ItemUploadSerializer.Meta.fields


class WishlistQuerySerializer(serializers.Serializer):
    mine = serializers.BooleanField(required=False, default=False)
    category = serializers.ChoiceField(
        choices=Wishlist.Category.choices, required=False
    )


class ItemQuerySerializer(serializers.Serializer):
    wishlist = serializers.IntegerField(
        required=False, min_value=1, max_value=2147483647
    )
