"""Tell customers when their order moves along (in-account notification + email)."""
from django.conf import settings
from django.core.mail import send_mail
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.template.loader import render_to_string
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from .access import make_token
from .models import Order

STATUS_MESSAGES = {
    Order.Status.CONFIRMED: gettext_lazy("Your order is confirmed and queued for our atelier."),
    Order.Status.PROCESSING: gettext_lazy("Your fragrances are being hand-packed with care."),
    Order.Status.SHIPPED: gettext_lazy("Your order is on its way."),
    Order.Status.DELIVERED: gettext_lazy("Delivered — we hope you love it. Tell us what you think with a review."),
    Order.Status.CANCELLED: gettext_lazy("Your order has been cancelled. Contact us if this is unexpected."),
}


@receiver(pre_save, sender=Order, dispatch_uid="orders.remember_status")
def remember_previous_status(sender, instance, **kwargs):
    instance._previous_status = None
    if instance.pk:
        instance._previous_status = sender.objects.filter(pk=instance.pk).values_list("status", flat=True).first()


@receiver(post_save, sender=Order, dispatch_uid="orders.status_changed")
def announce_status_change(sender, instance, created, **kwargs):
    previous = getattr(instance, "_previous_status", None)
    if created or previous is None or previous == instance.status:
        return
    from notifications.models import Notification
    from notifications.services import notify

    status_label = instance.get_status_display()
    message = str(STATUS_MESSAGES.get(instance.status, ""))
    title = _("Order %(number)s: %(status)s") % {"number": instance.number, "status": status_label}
    notify(instance.user, title, message, url=instance.get_absolute_url(), kind=Notification.Kind.ORDER)

    from django.urls import reverse

    path = instance.get_absolute_url() if instance.user_id else reverse(
        "orders:access", args=[instance.number, make_token(instance)])
    body = render_to_string("orders/emails/status_update.txt", {
        "order": instance, "status_label": status_label, "message": str(message),
        "link": f"{settings.SITE_URL}{path}", "STORE": settings.STORE,
    })
    send_mail(title, body, None, [instance.email], fail_silently=True)
