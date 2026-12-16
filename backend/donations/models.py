from django.db import models
from accounts.models import Beneficiary, Donor, User


class Wishlist(models.Model):
    class Category(models.TextChoices):
        EDUCATION = "education", "Education"
        FOOD = "food", "Food"
        HEALTH = "health", "Health"
        CLOTHING = "clothing", "Clothing"
        HOME = "home", "Home"
        BABY = "baby", "Baby"
        PETS = "pets", "Pets"
        WORK = "work", "Work"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        INACTIVE = "inactive", "Inactive"

    id = models.AutoField(primary_key=True)

    beneficiary = models.ForeignKey(
        Beneficiary,
        on_delete=models.CASCADE,
        related_name="wishlists"
    )

    title = models.CharField(max_length=150)
    description = models.TextField()

    category = models.CharField(
        max_length=20,
        choices=Category.choices
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class WishlistItem(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "available", "Available"
        RESERVED = "reserved", "Reserved"
        DONATED = "donated", "Donated"
        DELIVERED = "delivered", "Delivered"

    id = models.AutoField(primary_key=True)

    wishlist = models.ForeignKey(
        Wishlist,
        on_delete=models.CASCADE,
        related_name="items"
    )

    name = models.CharField(max_length=150)
    reason = models.TextField()

    amazon_link = models.URLField(max_length=500)

    picture = models.ImageField(
        upload_to="wishlist_items/",
        blank=True,
        null=True
    )

    estimated_value = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Donation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PURCHASED = "purchased", "Purchased"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    id = models.AutoField(primary_key=True)

    wishlist_item = models.ForeignKey(
        WishlistItem,
        on_delete=models.CASCADE,
        related_name="donations"
    )

    donor = models.ForeignKey(
        Donor,
        on_delete=models.CASCADE,
        related_name="donations"
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    tracking_number = models.CharField(max_length=100, blank=True, null=True)
    tracking_status = models.CharField(max_length=100, blank=True, null=True)

    donated_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(blank=True, null=True)

    donation_value = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    received_picture = models.ImageField(
        upload_to="received_items/",
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.donor.user.first_name} donated {self.wishlist_item.name}"


class Comment(models.Model):
    class CommentType(models.TextChoices):
        DONOR_COMMENT = "donor_comment", "Donor Comment"
        BENEFICIARY_COMMENT = "beneficiary_comment", "Beneficiary Comment"
        THANK_YOU = "thank_you", "Thank You"

    id = models.AutoField(primary_key=True)

    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="comments"
    )

    donation = models.ForeignKey(
        Donation,
        on_delete=models.CASCADE,
        related_name="comments"
    )

    text = models.TextField()

    comment_type = models.CharField(
        max_length=30,
        choices=CommentType.choices
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.comment_type} by {self.author.first_name}"
