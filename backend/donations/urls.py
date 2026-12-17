from django.urls import path

from . import views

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
]
