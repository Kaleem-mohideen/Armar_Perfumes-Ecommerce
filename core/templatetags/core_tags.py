import uuid
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django import template
from django.conf import settings
from django.utils.html import format_html

register = template.Library()


@register.filter
def currency(value, show_decimals=None):
    """Format a number as store currency: 1299 -> ₹1,299 ; 1299.5 -> ₹1,299.50"""
    if value in (None, ""):
        return ""
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return value
    symbol = settings.STORE.get("CURRENCY_SYMBOL", "₹")
    if amount == amount.to_integral_value() and show_decimals is None:
        text = f"{int(amount):,}"
    else:
        text = f"{amount:,.2f}"
    return f"{symbol}{text}"


@register.simple_tag
def unique_id(prefix="u"):
    """Unique id for inline SVG gradients, aria-controls, etc."""
    return f"{prefix}{uuid.uuid4().hex[:8]}"


@register.simple_tag(takes_context=True)
def query_transform(context, **kwargs):
    """
    Return the current querystring with the given keys replaced.
    ``{% query_transform page=3 %}`` keeps active filters while paginating.
    Passing ``None`` removes a key.
    """
    request = context.get("request")
    params = request.GET.copy() if request else {}
    for key, value in kwargs.items():
        if value is None or value == "":
            params.pop(key, None)
        else:
            params[key] = value
    encoded = params.urlencode()
    return f"?{encoded}" if encoded else "?"


@register.simple_tag(takes_context=True)
def active_link(context, *url_names, css="is-active"):
    """Return ``css`` when the current view matches one of the url names."""
    request = context.get("request")
    match = getattr(request, "resolver_match", None)
    if match and match.view_name in url_names:
        return css
    return ""


@register.filter
def get_item(mapping, key):
    try:
        return mapping.get(key)
    except AttributeError:
        return None


@register.filter
def multiply(value, arg):
    try:
        return Decimal(str(value)) * Decimal(str(arg))
    except (InvalidOperation, ValueError):
        return ""


@register.filter
def percent_of(value, total):
    try:
        total = Decimal(str(total))
        if not total:
            return 0
        return int((Decimal(str(value)) / total * 100).quantize(Decimal("1")))
    except (InvalidOperation, ValueError, ZeroDivisionError):
        return 0


@register.inclusion_tag("components/rating_stars.html")
def rating_stars(rating, count=None, size="sm", show_value=False):
    """Render 5 stars with partial fill support."""
    try:
        rating = float(rating or 0)
    except (TypeError, ValueError):
        rating = 0
    stars = []
    for i in range(1, 6):
        fill = max(0, min(1, rating - (i - 1)))
        stars.append(int(round(fill * 100)))
    return {"stars": stars, "rating": rating, "count": count, "size": size, "show_value": show_value}


@register.simple_tag
def icon(name, size=20, css=""):
    """Inline SVG icon from the sprite in partials/_icons.html."""
    return format_html(
        '<svg class="icon {}" width="{}" height="{}" aria-hidden="true" focusable="false">'
        '<use href="#i-{}"></use></svg>',
        css, size, size, name,
    )


@register.simple_tag
def bottle_props(palette=None, product=None, shape=None):
    """
    Resolve colours & silhouette for components/bottle_art.html.
    Explicit arguments win, then the product's own palette, then the brand palette.
    """
    from catalog.models import DEFAULT_PALETTE

    if not palette and product:
        palette = getattr(product, "palette", None)
    if shape in (None, "") and product:
        shape = getattr(product, "bottle_shape", 0)
    try:
        shape = int(shape or 0) % 3
    except (TypeError, ValueError):
        shape = 0
    return {"palette": palette or DEFAULT_PALETTE, "shape": shape}


@register.filter
def ago(value):
    """"Just now" / "5 minutes ago" / "2 days ago" — only the largest unit, for compact UI."""
    from django.utils import timezone
    from django.utils.timesince import timesince
    from django.utils.translation import gettext as _

    if not value:
        return ""
    if (timezone.now() - value).total_seconds() < 60:
        return _("Just now")
    return _("%(time)s ago") % {"time": timesince(value).split(",")[0]}
