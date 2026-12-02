from .models import Notification


def notify(user, title, body="", url="", kind=Notification.Kind.ACCOUNT):
    """Create an in-account notification (silently ignored for guests)."""
    if not user or not getattr(user, "is_authenticated", False) or not user.pk:
        return None
    return Notification.objects.create(user=user, title=title[:140], body=body[:300], url=url[:300], kind=kind)
