"""ForGood REST API settings. Load the project environment before importing."""

import os
from datetime import timedelta

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
}

# accounts.User uses user_id as its primary key.
SIMPLE_JWT = {
    "SIGNING_KEY": os.environ["JWT_SIGNING_KEY"],
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "user_id",
    "USER_ID_CLAIM": "user_id",
}

# Browser clients send the access token in the Authorization header.
CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
CORS_URLS_REGEX = r"^/api/.*$"
CORS_ALLOW_CREDENTIALS = False

# Local OpenAPI documentation. The URL patterns are gated by DEBUG.
SPECTACULAR_SETTINGS = {
    "TITLE": "ForGood API",
    "ENUM_NAME_OVERRIDES": {
        "DonationStatus": "donations.models.Donation.Status",
        "TrackingUpdateStatus": ["pending", "purchased", "shipped", "cancelled"],
        "WishlistStatus": "donations.models.Wishlist.Status",
        "WishlistItemStatus": "donations.models.WishlistItem.Status",
    },
    "DESCRIPTION": (
        "ForGood connects donors and beneficiaries through wishlists "
        "and donations. This reference lists the API operations registered "
        "in the current build."
    ),
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_PERMISSIONS": ["rest_framework.permissions.AllowAny"],
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
}
