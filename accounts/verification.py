"""Email verification with signed, expiring links (no extra table needed)."""
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _

SALT = "accounts.email-verification"
MAX_AGE = 60 * 60 * 24 * 3  # 3 days


def _signer(email):
    # The email is part of the salt: the link stops working if the address changes,
    # and the token itself never reveals it.
    return signing.TimestampSigner(salt=f"{SALT}:{email.lower()}")


def make_token(user):
    return _signer(user.email).sign(str(user.pk))


def user_from_token(token):
    pk = (token or "").split(":", 1)[0]
    if not pk.isdigit():
        return None
    user = get_user_model().objects.filter(pk=int(pk)).first()
    if not user:
        return None
    try:
        _signer(user.email).unsign(token, max_age=MAX_AGE)
    except signing.BadSignature:
        return None
    return user


def send_verification_email(request, user):
    link = request.build_absolute_uri(reverse("accounts:verify_email", args=[make_token(user)]))
    body = render_to_string("accounts/emails/verify_email.txt", {"user": user, "link": link}, request=request)
    send_mail(_("Confirm your email address"), body, None, [user.email], fail_silently=True)


def mark_verified(user):
    """Mark the email as verified and link any guest orders placed with it. Returns the number linked."""
    from orders.claims import claim_orders_for

    if not user.email_verified:
        user.email_verified = True
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified", "email_verified_at"])
    return claim_orders_for(user)
