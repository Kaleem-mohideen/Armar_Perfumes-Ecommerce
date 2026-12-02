from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from core.utils import is_ajax, safe_next_url

from .models import Notification


@login_required
def panel(request):
    """Latest notifications — fetched (GET) when the bell drawer opens."""
    items = list(request.user.notifications.all()[:20])
    return render(request, "notifications/partials/_panel.html", {"items": items})


@login_required
def notification_list(request):
    return render(request, "notifications/notification_list.html", {"items": request.user.notifications.all()[:100]})


@login_required
def open_notification(request, pk):
    item = get_object_or_404(Notification, pk=pk, user=request.user)
    if not item.is_read:
        item.is_read = True
        item.save(update_fields=["is_read"])
    target = item.url if item.url and url_has_allowed_host_and_scheme(item.url, {request.get_host()}) else "notifications:list"
    return redirect(target)


@login_required
@require_POST
def mark_all_read(request):
    updated = request.user.notifications.filter(is_read=False).update(is_read=True)
    if is_ajax(request):
        return JsonResponse({"ok": True, "updated": updated, "unread": 0})
    messages.success(request, _("All notifications marked as read."))
    return redirect(safe_next_url(request, "notifications:list"))
