from django.contrib import admin

from .models import Comment, Donation, Wishlist, WishlistItem


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ("title", "beneficiary", "category", "status", "created_at")
    list_filter = ("status", "category")
    search_fields = ("title", "beneficiary__user__email")
    list_select_related = ("beneficiary__user",)


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
    list_display = ("name", "wishlist", "estimated_value", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "wishlist__title")
    list_select_related = ("wishlist",)


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ("wishlist_item", "donor", "donation_value", "status", "donated_at")
    list_filter = ("status", "donated_at")
    search_fields = ("wishlist_item__name", "donor__user__email", "tracking_number")
    list_select_related = ("wishlist_item", "donor__user")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("author", "donation", "comment_type", "created_at")
    list_filter = ("comment_type", "created_at")
    search_fields = ("author__email", "donation__wishlist_item__name", "text")
    list_select_related = ("author", "donation__donor__user", "donation__wishlist_item")
