from django.urls import path

from . import donation_views, views

urlpatterns = [
    path(
        "create-wishlist/", views.CreateWishlistView.as_view(), name="create-wishlist"
    ),
    path("wishlists/", views.WishlistListView.as_view(), name="wishlist-list"),
    path(
        "wishlists/<int:pk>/",
        views.WishlistDetailView.as_view(),
        name="wishlist-detail",
    ),
    path(
        "create-wishlist-item/",
        views.CreateWishlistItemView.as_view(),
        name="create-wishlist-item",
    ),
    path(
        "wishlist-items/",
        views.WishlistItemListView.as_view(),
        name="wishlistitem-list",
    ),
    path(
        "wishlist-items/<int:pk>/",
        views.WishlistItemDetailView.as_view(),
        name="wishlistitem-detail",
    ),
    path(
        "create-donation/",
        donation_views.CreateDonationView.as_view(),
        name="create-donation",
    ),
    path(
        "update-tracking/",
        donation_views.UpdateTrackingView.as_view(),
        name="update-tracking",
    ),
    path("donations/", donation_views.DonationListView.as_view(), name="donation-list"),
    path(
        "donations/<int:donation_id>/",
        donation_views.DonationDetailView.as_view(),
        name="donation-detail",
    ),
    path(
        "donations/<int:donation_id>/confirm-receipt/",
        donation_views.ConfirmReceiptView.as_view(),
        name="confirm-receipt",
    ),
    path(
        "donations/<int:donation_id>/receipt-picture/",
        donation_views.ReceiptPictureView.as_view(),
        name="donation-receipt-picture",
    ),
]
