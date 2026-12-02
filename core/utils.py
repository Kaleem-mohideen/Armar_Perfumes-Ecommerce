from django.utils.http import url_has_allowed_host_and_scheme


def is_ajax(request):
    """True when the request was sent by our fetch() helpers."""
    return request.headers.get("x-requested-with") == "XMLHttpRequest"


def safe_next_url(request, fallback="/"):
    """Return the ?next= / POST next value only if it points to this site."""
    candidate = request.POST.get("next") or request.GET.get("next")
    if candidate and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return candidate
    return fallback
