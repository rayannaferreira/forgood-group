"""Transactional operations for the ForGood donation lifecycle."""

from decimal import Decimal

from django.db import transaction
from django.db.models import Count, Prefetch, Sum
from django.utils import timezone
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.generics import get_object_or_404

from accounts.models import Beneficiary, Donor, User

from .models import Comment, Donation, Wishlist, WishlistItem


class DonationConflict(APIException):
    status_code = 409
    default_detail = "This operation conflicts with the current donation state."


def participant_donations(user):
    donations = Donation.objects.select_related(
        "donor__user",
        "wishlist_item__wishlist__beneficiary__user",
    )
    if user.role == User.Role.DONOR:
        return donations.filter(donor__user=user)
    if user.role == User.Role.BENEFICIARY:
        return donations.filter(wishlist_item__wishlist__beneficiary__user=user)
    return donations.none()


def donation_details(user):
    notes = (
        Comment.objects.filter(comment_type=Comment.CommentType.THANK_YOU)
        .select_related("author")
        .order_by("-created_at", "-id")
    )
    return (
        participant_donations(user)
        .prefetch_related(Prefetch("comments", queryset=notes, to_attr="receipt_notes"))
        .order_by("-donated_at", "-pk")
    )


def set_item_status(item, new_status):
    if item.status != new_status:
        item.status = new_status
        item.save(update_fields=["status"])


@transaction.atomic
def reserve_item(user, wishlist_item):
    # Lock first, then recheck the current row and its donation history.
    candidates = WishlistItem.objects.select_related(
        "wishlist__beneficiary__user",
    ).select_for_update(of=("self", "wishlist", "wishlist__beneficiary"))
    item = get_object_or_404(candidates, pk=wishlist_item)
    owner = item.wishlist.beneficiary
    if (
        item.wishlist.status != Wishlist.Status.ACTIVE
        or owner.verified_status != Beneficiary.VerifiedStatus.APPROVED
        or not owner.user.is_active
    ):
        raise DonationConflict("The wishlist is not accepting donations.")
    if owner.user_id == user.pk:
        raise DonationConflict("You cannot donate to your own wishlist.")
    if item.estimated_value <= 0:
        raise DonationConflict("The item must have a positive estimated value.")
    if (
        item.status != WishlistItem.Status.AVAILABLE
        or item.donations.exclude(status=Donation.Status.CANCELLED).exists()
    ):
        raise DonationConflict("This item is no longer available.")
    donation = Donation.objects.create(
        donor=user.donor_profile,
        wishlist_item=item,
        donation_value=item.estimated_value,
        status=Donation.Status.PENDING,
    )
    set_item_status(item, WishlistItem.Status.RESERVED)
    return donation


NEXT_STATES = {
    Donation.Status.PENDING: {"pending", "purchased", "shipped", "cancelled"},
    Donation.Status.PURCHASED: {"purchased", "shipped", "cancelled"},
    Donation.Status.SHIPPED: {"shipped"},
}


@transaction.atomic
def update_tracking(user, donation_id, **changes):
    donation = get_object_or_404(
        participant_donations(user).select_for_update(of=("self", "wishlist_item")),
        pk=donation_id,
    )
    target = changes.get("status", donation.status)
    if target not in NEXT_STATES.get(donation.status, set()):
        raise DonationConflict("This donation cannot make the requested transition.")
    if (
        target == Donation.Status.SHIPPED
        and not (changes.get("tracking_number", donation.tracking_number) or "").strip()
    ):
        raise ValidationError(
            {"tracking_number": ["A tracking number is required for shipping."]}
        )

    item = donation.wishlist_item
    if item.status == WishlistItem.Status.DELIVERED:
        raise DonationConflict("The item has already been delivered.")
    if target == Donation.Status.CANCELLED:
        changes["tracking_status"] = "Cancelled"
        set_item_status(item, WishlistItem.Status.AVAILABLE)
    elif target in {Donation.Status.PURCHASED, Donation.Status.SHIPPED}:
        set_item_status(item, WishlistItem.Status.DONATED)
        if target != donation.status:
            changes.setdefault("tracking_status", Donation.Status(target).label)
    for name, value in changes.items():
        setattr(donation, name, value)
    donation.save(update_fields=list(changes))
    return donation


def delivery_totals(**filters):
    totals = Donation.objects.filter(
        status=Donation.Status.DELIVERED, **filters
    ).aggregate(
        quantity=Count("pk"),
        value=Sum("donation_value", default=Decimal("0.00")),
    )
    if totals["value"] > Decimal("99999999.99"):
        raise DonationConflict(
            "Delivery total exceeds the current profile field capacity."
        )
    return totals


def refresh_delivery_totals(donation):
    beneficiary = donation.wishlist_item.wishlist.beneficiary
    donor = donation.donor
    received = delivery_totals(wishlist_item__wishlist__beneficiary=beneficiary)
    given = delivery_totals(donor=donor)
    Beneficiary.objects.filter(pk=beneficiary.pk).update(
        donations_received_qtd=received["quantity"],
        total_received_value=received["value"],
    )
    Donor.objects.filter(pk=donor.pk).update(
        donations_qtd=given["quantity"],
        total_donation_values=given["value"],
    )


@transaction.atomic
def confirm_receipt(user, donation_id, thank_you_comment=None, received_picture=None):
    # Serialize confirmations sharing a list, beneficiary or donor before aggregation.
    donation = get_object_or_404(
        participant_donations(user).select_for_update(
            of=(
                "self",
                "wishlist_item",
                "wishlist_item__wishlist",
                "wishlist_item__wishlist__beneficiary",
                "donor",
            )
        ),
        pk=donation_id,
    )
    item = donation.wishlist_item
    if (
        donation.status not in NEXT_STATES
        or item.status == WishlistItem.Status.DELIVERED
    ):
        raise DonationConflict("This donation was already confirmed or cancelled.")

    donation.status = Donation.Status.DELIVERED
    donation.delivered_at = timezone.now()
    donation.tracking_status = "Delivered"
    donation.save(update_fields=["status", "delivered_at", "tracking_status"])
    set_item_status(item, WishlistItem.Status.DELIVERED)
    if thank_you_comment:
        save_thank_you(donation, user, thank_you_comment)
    wishlist = item.wishlist
    if not wishlist.items.exclude(status=WishlistItem.Status.DELIVERED).exists():
        wishlist.status = Wishlist.Status.COMPLETED
        wishlist.save(update_fields=["status"])
    refresh_delivery_totals(donation)
    if received_picture:
        replace_receipt_picture(donation, received_picture)
    return donation


def save_thank_you(donation, user, text, *, create_only=False):
    """The caller must lock this donation row before looking up the note."""
    existing = (
        donation.comments.filter(
            author=user,
            comment_type=Comment.CommentType.THANK_YOU,
        )
        .order_by("-created_at", "-pk")
        .first()
    )
    if existing is None:
        return Comment.objects.create(
            donation=donation,
            author=user,
            text=text,
            comment_type=Comment.CommentType.THANK_YOU,
        )
    if create_only:
        raise DonationConflict(
            "A thank-you already exists. Use the thank-you PATCH endpoint."
        )
    existing.text = text
    existing.save(update_fields=["text"])
    return existing


def replace_receipt_picture(donation, picture):
    previous = donation.received_picture
    donation.received_picture = picture
    donation.save(update_fields=["received_picture"])

    def remove_unused_photo():
        if not Donation.objects.filter(received_picture=previous.name).exists():
            previous.storage.delete(previous.name)

    if previous and previous.name != donation.received_picture.name:
        transaction.on_commit(remove_unused_photo, robust=True)
