from django.utils.functional import SimpleLazyObject


def notifications(request):
    """Unread count for the header bell — one small indexed COUNT, only for signed-in customers."""
    user = getattr(request, "user", None)
    if not user or not user.is_authenticated:
        return {"unread_notifications": 0}
    return {"unread_notifications": SimpleLazyObject(lambda: user.notifications.filter(is_read=False).count())}
