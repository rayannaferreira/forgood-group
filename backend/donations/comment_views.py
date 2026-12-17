"""Private donation conversations and beneficiary acknowledgements."""

from django.db import transaction
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import User

from . import donation_services as services
from .donation_serializers import (
    DonationInput,
    ReceiptCommentSerializer,
    ReceiptResponseSerializer,
    ReceivedDonationSerializer,
)
from .donation_views import DonationAPI, IsBeneficiary, LOGIN, MISSING
from .models import Comment
from .serializers import ProductPictureField


class CommentTextSerializer(DonationInput):
    text = serializers.CharField(max_length=1000)


class CreateCommentSerializer(CommentTextSerializer):
    donation = serializers.IntegerField(min_value=1, max_value=2147483647)
    comment_type = serializers.ChoiceField(choices=Comment.CommentType.choices)


class CreatedCommentSerializer(serializers.Serializer):
    message = serializers.CharField()
    comment = ReceiptCommentSerializer()


class CommentFilterSerializer(serializers.Serializer):
    donation = serializers.IntegerField(
        min_value=1, max_value=2147483647, required=False
    )


class ThankYouSerializer(DonationInput):
    thank_you_comment = serializers.CharField(max_length=1000)


class ThankYouUploadSerializer(ThankYouSerializer):
    received_picture = ProductPictureField(
        required=False, help_text="Optional private JPEG, PNG or WebP up to 5 MiB."
    )


def visible_comments(user):
    return (
        Comment.objects.filter(donation__in=services.participant_donations(user))
        .select_related("author")
        .order_by("created_at", "pk")
    )


def editable_comment(user, pk):
    comment = get_object_or_404(
        visible_comments(user).select_for_update(of=("self",)),
        pk=pk,
    )
    if comment.author_id != user.pk:
        raise PermissionDenied("Only the author can change this comment.")
    if comment.comment_type == Comment.CommentType.THANK_YOU:
        raise services.DonationConflict(
            "Use the donation thank-you endpoint for this note."
        )
    return comment


BAD_INPUT = OpenApiResponse(
    description="Invalid fields, empty text or more than 1,000 characters."
)
DENIED = OpenApiResponse(
    description="This operation requires the correct participant or author."
)
CONFLICT = OpenApiResponse(
    description="Manage the existing thank-you through its dedicated route."
)
EDIT_ERRORS = {401: LOGIN, 403: DENIED, 404: MISSING, 409: CONFLICT}


class CreateCommentView(DonationAPI):
    @extend_schema(
        tags=["Comments"],
        operation_id="create_comment",
        summary="Send a private comment",
        description="Use the donor or beneficiary comment type matching your role. "
        "Only the beneficiary can create a thank-you. The JWT identifies the author.",
        request=CreateCommentSerializer,
        examples=[
            OpenApiExample(
                "Donor",
                request_only=True,
                value={
                    "donation": 26,
                    "text": "The backpack is on its way.",
                    "comment_type": "donor_comment",
                },
            ),
            OpenApiExample(
                "Beneficiary",
                request_only=True,
                value={
                    "donation": 26,
                    "text": "Thanks for the update!",
                    "comment_type": "beneficiary_comment",
                },
            ),
        ],
        responses={201: CreatedCommentSerializer, 400: BAD_INPUT, **EDIT_ERRORS},
    )
    @transaction.atomic
    def post(self, request):
        form = CreateCommentSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        donation = get_object_or_404(
            services.participant_donations(request.user).select_for_update(
                of=("self",)
            ),
            pk=data["donation"],
        )
        kind = data["comment_type"]
        required_role = (
            User.Role.DONOR
            if kind == Comment.CommentType.DONOR_COMMENT
            else User.Role.BENEFICIARY
        )
        if request.user.role != required_role:
            raise PermissionDenied("The comment type does not match your role.")
        if kind == Comment.CommentType.THANK_YOU:
            comment = services.save_thank_you(
                donation, request.user, data["text"], create_only=True
            )
        else:
            comment = Comment.objects.create(
                donation=donation,
                author=request.user,
                comment_type=kind,
                text=data["text"],
            )
        return Response(
            {
                "message": "Comment created successfully.",
                "comment": ReceiptCommentSerializer(comment).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CommentListView(DonationAPI):
    @extend_schema(
        tags=["Comments"],
        operation_id="list_comments",
        summary="Read my conversations",
        parameters=[CommentFilterSerializer],
        responses={
            200: ReceiptCommentSerializer(many=True),
            400: BAD_INPUT,
            401: LOGIN,
        },
    )
    def get(self, request):
        query = CommentFilterSerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        comments = visible_comments(request.user)
        if "donation" in query.validated_data:
            comments = comments.filter(donation_id=query.validated_data["donation"])
        return Response(ReceiptCommentSerializer(comments, many=True).data)


class CommentDetailView(DonationAPI):
    @extend_schema(
        tags=["Comments"],
        operation_id="get_comment",
        summary="Read one private comment",
        responses={200: ReceiptCommentSerializer, 401: LOGIN, 404: MISSING},
    )
    def get(self, request, pk):
        comment = get_object_or_404(visible_comments(request.user), pk=pk)
        return Response(ReceiptCommentSerializer(comment).data)

    @extend_schema(
        tags=["Comments"],
        operation_id="edit_comment",
        summary="Edit my comment",
        request=CommentTextSerializer,
        examples=[
            OpenApiExample(
                "New text",
                request_only=True,
                value={"text": "The package shipped today."},
            )
        ],
        responses={200: ReceiptCommentSerializer, 400: BAD_INPUT, **EDIT_ERRORS},
    )
    @transaction.atomic
    def patch(self, request, pk):
        comment = editable_comment(request.user, pk)
        data = CommentTextSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        comment.text = data.validated_data["text"]
        comment.save(update_fields=["text"])
        return Response(ReceiptCommentSerializer(comment).data)

    @extend_schema(
        tags=["Comments"],
        operation_id="delete_comment",
        summary="Remove my comment",
        responses={204: None, **EDIT_ERRORS},
    )
    @transaction.atomic
    def delete(self, request, pk):
        editable_comment(request.user, pk).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class DonationThankYouView(DonationAPI):
    permission_classes = [IsAuthenticated, IsBeneficiary]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    @extend_schema(
        tags=["Comments"],
        operation_id="save_thank_you",
        summary="Add or edit my thank-you",
        description="Does not change the donation status. Omitting the photo keeps the existing one.",
        request={
            "application/json": ThankYouSerializer,
            "multipart/form-data": ThankYouUploadSerializer,
            "application/x-www-form-urlencoded": ThankYouSerializer,
        },
        examples=[
            OpenApiExample(
                "Note",
                request_only=True,
                value={
                    "thank_you_comment": "Thank you! The backpack fits all my books.",
                },
            )
        ],
        responses={
            200: ReceiptResponseSerializer,
            400: BAD_INPUT,
            401: LOGIN,
            403: DENIED,
            404: MISSING,
        },
    )
    @transaction.atomic
    def patch(self, request, donation_id):
        donation = get_object_or_404(
            services.participant_donations(request.user).select_for_update(
                of=("self",)
            ),
            pk=donation_id,
        )
        kind = (request.content_type or "").partition(";")[0].strip().lower()
        form = (
            ThankYouUploadSerializer
            if kind == "multipart/form-data"
            else ThankYouSerializer
        )
        data = form(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        services.save_thank_you(donation, request.user, values["thank_you_comment"])
        if "received_picture" in values:
            services.replace_receipt_picture(donation, values["received_picture"])
        return Response(
            {
                "detail": "Agradecimento salvo com sucesso.",
                "donation": ReceivedDonationSerializer(
                    donation, context={"request": request}
                ).data,
            }
        )
