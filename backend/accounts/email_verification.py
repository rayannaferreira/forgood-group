"""Issue and redeem one-time codes for the address linked to an account."""

import logging
import secrets
from datetime import timedelta
from smtplib import SMTPException

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from .models import User


logger = logging.getLogger(__name__)
CODE_TTL = timedelta(minutes=10)
RESEND_DELAY = timedelta(seconds=60)
MAX_ATTEMPTS = 5
CODE_FIELDS = ("verification_code", "verification_sent_at", "verification_attempts")


def _digest(user, code):
    issued = user.verification_sent_at.isoformat()
    value = f"{user.pk}:{user.email}:{issued}:{code}"
    return salted_hmac(
        "forgood.email-verification", value, algorithm="sha256"
    ).hexdigest()


def _locked_user(email):
    return (
        User.objects.select_for_update()
        .filter(email=email, is_active=True, is_verified=False)
        .first()
    )


def _deliver(user_id, email, digest, code):
    try:
        sent = send_mail(
            "Verify your ForGood email address",
            f"Your ForGood verification code is {code}.\n\n"
            "It expires in 10 minutes. Do not share it. "
            "If you did not request this code, you can ignore this email.",
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=False,
        )
        if sent == 1:
            return
    except (SMTPException, OSError):
        pass

    # Only invalidate this delivery. A newer code must remain usable.
    User.objects.filter(pk=user_id, verification_code=digest).update(
        verification_code=None
    )
    logger.error(
        "ForGood verification email could not be sent. Check the mail backend."
    )


@transaction.atomic
def request_code(email):
    user = _locked_user(email)
    if user is None:
        return

    now = timezone.now()
    if user.verification_sent_at:
        age = now - user.verification_sent_at
        if age < RESEND_DELAY:
            return
        if user.verification_attempts >= MAX_ATTEMPTS and age < CODE_TTL:
            return

    code = f"{secrets.randbelow(1_000_000):06d}"
    user.verification_sent_at = now
    user.verification_attempts = 0
    user.verification_code = _digest(user, code)
    user.save(update_fields=CODE_FIELDS)

    # Deliver only after the database commits, outside the row lock.
    transaction.on_commit(
        lambda: _deliver(user.pk, user.email, user.verification_code, code)
    )


@transaction.atomic
def verify_code(email, code):
    user = _locked_user(email)
    if not user or not user.verification_sent_at or not user.verification_code:
        return False

    if timezone.now() - user.verification_sent_at >= CODE_TTL:
        user.verification_code = None
        user.save(update_fields=["verification_code"])
        return False

    if user.verification_attempts >= MAX_ATTEMPTS:
        return False
    if not constant_time_compare(user.verification_code, _digest(user, code)):
        user.verification_attempts += 1
        if user.verification_attempts >= MAX_ATTEMPTS:
            user.verification_code = None
        user.save(update_fields=["verification_attempts", "verification_code"])
        return False

    user.is_verified = True
    user.verification_code = None
    user.verification_sent_at = None
    user.verification_attempts = 0
    user.save(update_fields=["is_verified", *CODE_FIELDS])
    return True
