"""Wishlist browsing and owner-only writes."""

from django.db import transaction
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    NotAuthenticated,
    PermissionDenied,
    ValidationError,
)
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import (
    SAFE_METHODS,
    BasePermission,
    IsAuthenticatedOrReadOnly,
)
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Beneficiary, User

from .models import Wishlist, WishlistItem
from .serializers import (
    CreatedWishlistSerializer,
    CreateItemUploadSerializer,
    CreateWishlistItemSerializer,
    CreateWishlistSerializer,
    EditWishlistItemSerializer,
    ItemCreatedResponseSerializer,
    ItemQuerySerializer,
    ItemUploadSerializer,
    WishlistCreatedResponseSerializer,
    WishlistItemSerializer,
    WishlistQuerySerializer,
    WishlistSerializer,
)


class WishlistConflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Only active wishlists can be changed."


class ApprovedBeneficiaryOrReadOnly(BasePermission):
    message = "Only approved beneficiaries can manage wishlists and items."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        profile = getattr(request.user, "beneficiary_profile", None)
        return (
            request.user.role == User.Role.BENEFICIARY
            and profile is not None
            and profile.verified_status == Beneficiary.VerifiedStatus.APPROVED
        )


def visible_wishlists(user, *, mine=False):
    public = Q(
        status=Wishlist.Status.ACTIVE,
        beneficiary__verified_status=Beneficiary.VerifiedStatus.APPROVED,
        beneficiary__user__is_active=True,
    )
    if user.is_authenticated and user.role == User.Role.BENEFICIARY:
        own = Q(beneficiary__user=user)
        return Wishlist.objects.filter(own if mine else public | own)
    if mine:
        if not user.is_authenticated:
            raise NotAuthenticated()
        raise PermissionDenied("Only beneficiaries have wishlists.")
    return Wishlist.objects.filter(public)


def wishlist_details(queryset):
    return (
        queryset.select_related("beneficiary__user")
        .prefetch_related("items")
        .order_by("-id")
    )


def visible_items(user):
    return WishlistItem.objects.filter(wishlist__in=visible_wishlists(user)).order_by(
        "id"
    )


def check_owner(wishlist, user):
    if wishlist.beneficiary_id != user.beneficiary_profile.pk:
        raise PermissionDenied("You can only manage your own wishlist.")
    if wishlist.status != Wishlist.Status.ACTIVE:
        raise WishlistConflict()


def item_data(item, request):
    return WishlistItemSerializer(item, context={"request": request}).data


def item_input(request, *, create=False):
    if (request.content_type or "").partition(";")[
        0
    ].strip().lower() == "multipart/form-data":
        return CreateItemUploadSerializer if create else ItemUploadSerializer
    if isinstance(request.data, dict) and "picture" in request.data:
        raise ValidationError({"picture": "Upload a file using multipart/form-data."})
    return CreateWishlistItemSerializer if create else EditWishlistItemSerializer


def remove_unused_picture(picture):
    if picture and not WishlistItem.objects.filter(picture=picture.name).exists():
        picture.storage.delete(picture.name)


@method_decorator(never_cache, name="dispatch")
class WishlistAPI(APIView):
    permission_classes = [IsAuthenticatedOrReadOnly, ApprovedBeneficiaryOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser]


INVALID = OpenApiResponse(description="Invalid fields or query parameters.")
LOGIN = OpenApiResponse(description="Missing or invalid access token.")
DENIED = OpenApiResponse(description="Approved beneficiary and ownership required.")
MISSING = OpenApiResponse(
    description="Resource missing or outside the visible catalog."
)
CONFLICT = OpenApiResponse(
    description="Inactive list, unavailable item or existing donation history."
)
WRITE_ERRORS = {400: INVALID, 401: LOGIN, 403: DENIED, 404: MISSING, 409: CONFLICT}
EDIT_INPUT = {
    "application/json": EditWishlistItemSerializer,
    "multipart/form-data": ItemUploadSerializer,
}
ITEM_EXAMPLE = {
    "name": "School backpack",
    "reason": "Carry books and notebooks to school.",
    "amazon_link": "https://example.com/products/backpack",
    "estimated_value": "39.90",
}


class CreateWishlistView(WishlistAPI):
    @extend_schema(
        tags=["Wishlists"],
        summary="Create a wishlist",
        operation_id="create_wishlist",
        request=CreateWishlistSerializer,
        examples=[
            OpenApiExample(
                "School supplies",
                request_only=True,
                value={
                    "title": "Back to school",
                    "description": "Supplies for the new school year.",
                    "category": "education",
                },
            )
        ],
        responses={
            201: WishlistCreatedResponseSerializer,
            400: INVALID,
            401: LOGIN,
            403: DENIED,
        },
    )
    def post(self, request):
        serializer = CreateWishlistSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        wishlist = serializer.save(beneficiary=request.user.beneficiary_profile)
        return Response(
            {
                "message": "Wishlist created successfully.",
                "wishlist": CreatedWishlistSerializer(wishlist).data,
            },
            status=status.HTTP_201_CREATED,
        )


class WishlistListView(WishlistAPI):
    @extend_schema(
        tags=["Wishlists"],
        summary="Browse wishlists",
        operation_id="list_wishlists",
        description="Public active lists plus your own lists. Use mine=true for only your lists.",
        parameters=[WishlistQuerySerializer],
        responses={
            200: WishlistSerializer(many=True),
            400: INVALID,
            401: LOGIN,
            403: DENIED,
        },
    )
    def get(self, request):
        query = WishlistQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        params = query.validated_data
        lists = visible_wishlists(request.user, mine=params["mine"])
        if "category" in params:
            lists = lists.filter(category=params["category"])
        return Response(
            WishlistSerializer(
                wishlist_details(lists), many=True, context={"request": request}
            ).data
        )


class WishlistDetailView(WishlistAPI):
    @extend_schema(
        tags=["Wishlists"],
        summary="Get a wishlist with its items",
        operation_id="retrieve_wishlist",
        responses={200: WishlistSerializer, 404: MISSING},
    )
    def get(self, request, pk):
        wishlist = get_object_or_404(
            wishlist_details(visible_wishlists(request.user)), pk=pk
        )
        return Response(WishlistSerializer(wishlist, context={"request": request}).data)


class CreateWishlistItemView(WishlistAPI):
    @extend_schema(
        tags=["Wishlist items"],
        summary="Add an item to my wishlist",
        operation_id="create_wishlist_item",
        description="Use the returned wishlist.id. Choose multipart/form-data for a product photo.",
        request={
            "application/json": CreateWishlistItemSerializer,
            "multipart/form-data": CreateItemUploadSerializer,
        },
        examples=[
            OpenApiExample(
                "Backpack", request_only=True, value={"wishlist": 1, **ITEM_EXAMPLE}
            )
        ],
        responses={201: ItemCreatedResponseSerializer, **WRITE_ERRORS},
    )
    @transaction.atomic
    def post(self, request):
        serializer = item_input(request, create=True)(data=request.data)
        serializer.is_valid(raise_exception=True)
        wishlist = get_object_or_404(
            visible_wishlists(request.user).select_for_update(of=("self",)),
            pk=serializer.validated_data["wishlist"],
        )
        check_owner(wishlist, request.user)
        item = serializer.save(wishlist=wishlist)
        return Response(
            {
                "message": "Wishlist item created successfully.",
                "item": item_data(item, request),
            },
            status=status.HTTP_201_CREATED,
        )


class WishlistItemListView(WishlistAPI):
    @extend_schema(
        tags=["Wishlist items"],
        summary="Browse items",
        operation_id="list_wishlist_items",
        parameters=[ItemQuerySerializer],
        responses={200: WishlistItemSerializer(many=True), 400: INVALID},
    )
    def get(self, request):
        query = ItemQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        items = visible_items(request.user)
        if "wishlist" in query.validated_data:
            items = items.filter(wishlist_id=query.validated_data["wishlist"])
        return Response(
            WishlistItemSerializer(items, many=True, context={"request": request}).data
        )


class WishlistItemDetailView(WishlistAPI):
    @extend_schema(
        tags=["Wishlist items"],
        summary="Get an item",
        operation_id="retrieve_wishlist_item",
        responses={200: WishlistItemSerializer, 404: MISSING},
    )
    def get(self, request, pk):
        return Response(
            item_data(get_object_or_404(visible_items(request.user), pk=pk), request)
        )

    def editable_item(self, request, pk):
        # Lock both rows while checking availability and applying a write.
        items = (
            visible_items(request.user).select_related("wishlist").select_for_update()
        )
        item = get_object_or_404(items, pk=pk)
        check_owner(item.wishlist, request.user)
        if item.status != WishlistItem.Status.AVAILABLE or item.donations.exists():
            raise WishlistConflict(
                "Only available items without donation history can be changed."
            )
        return item

    @transaction.atomic
    def update(self, request, pk, *, partial):
        item = self.editable_item(request, pk)
        previous = item.picture
        serializer = item_input(request)(item, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        if previous and previous.name != item.picture.name:
            transaction.on_commit(lambda: remove_unused_picture(previous), robust=True)
        return Response(item_data(item, request))

    @extend_schema(
        tags=["Wishlist items"],
        summary="Update selected item fields",
        operation_id="patch_wishlist_item",
        request=EDIT_INPUT,
        examples=[
            OpenApiExample(
                "New estimate", request_only=True, value={"estimated_value": "34.50"}
            )
        ],
        responses={200: WishlistItemSerializer, **WRITE_ERRORS},
    )
    def patch(self, request, pk):
        return self.update(request, pk, partial=True)

    @extend_schema(
        tags=["Wishlist items"],
        summary="Replace the editable item details",
        operation_id="replace_wishlist_item",
        request=EDIT_INPUT,
        examples=[OpenApiExample("Backpack", request_only=True, value=ITEM_EXAMPLE)],
        responses={200: WishlistItemSerializer, **WRITE_ERRORS},
    )
    def put(self, request, pk):
        return self.update(request, pk, partial=False)

    @extend_schema(
        tags=["Wishlist items"],
        summary="Remove an available item",
        operation_id="delete_wishlist_item",
        responses={204: None, 401: LOGIN, 403: DENIED, 404: MISSING, 409: CONFLICT},
    )
    @transaction.atomic
    def delete(self, request, pk):
        item = self.editable_item(request, pk)
        previous = item.picture
        item.delete()
        if previous:
            transaction.on_commit(lambda: remove_unused_picture(previous), robust=True)
        return Response(status=status.HTTP_204_NO_CONTENT)
