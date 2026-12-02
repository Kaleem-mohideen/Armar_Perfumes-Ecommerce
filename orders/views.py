from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.translation import gettext as _

from accounts.models import Address
from cart.cart import Cart
from notifications.models import Notification
from notifications.services import notify

from .access import access_url, token_is_valid
from .claims import SESSION_ORDERS_KEY, remember_order
from .forms import CheckoutForm, TrackOrderForm
from .models import Order
from .services import OutOfStockError, create_order_from_cart


def _initial_checkout_data(user):
    if not user.is_authenticated:
        return {}
    initial = {"email": user.email, "phone_number": user.phone_number, "full_name": user.get_full_name()}
    address = user.default_address
    if address:
        initial.update({
            "full_name": address.full_name, "phone_number": address.phone_number,
            "line1": address.line1, "line2": address.line2, "city": address.city,
            "state": address.state, "postal_code": address.postal_code, "country": address.country,
        })
    return initial


def checkout(request):
    cart = Cart(request)
    if not cart.lines:
        messages.info(request, _("Your bag is empty — discover something beautiful first."))
        return redirect("catalog:product_list")

    form = CheckoutForm(request.POST or None, user=request.user, initial=_initial_checkout_data(request.user))
    if request.method == "POST" and form.is_valid():
        try:
            order = create_order_from_cart(cart, form, user=request.user)
        except OutOfStockError as exc:
            messages.error(request, str(exc))
            return redirect("cart:detail")
        remember_order(request, order.number)
        if request.user.is_authenticated:
            _notify_order_placed(order)
        elif form.cleaned_data.get("create_account"):
            _create_account_at_checkout(request, order, form.cleaned_data["password"])
        else:
            _attach_to_verified_account(request, order)
        _send_confirmation(request, order)
        return redirect("orders:success", number=order.number)

    saved_addresses = request.user.addresses.all() if request.user.is_authenticated else []
    return render(request, "orders/checkout.html", {"form": form, "saved_addresses": saved_addresses})


def _notify_order_placed(order):
    notify(order.user, _("Order %(number)s placed") % {"number": order.number},
           _("We're preparing your fragrances with care."), url=order.get_absolute_url(), kind=Notification.Kind.ORDER)


def _create_account_at_checkout(request, order, password):
    """Guest ticked "create an account": open it, sign them in and keep the address."""
    User = get_user_model()
    first, _sep, last = order.full_name.partition(" ")
    user = User(email=order.email, first_name=first, last_name=last, phone_number=order.phone_number)
    user.set_password(password)
    try:
        with transaction.atomic():
            user.save()
    except IntegrityError:  # someone registered this email a moment ago
        messages.info(request, _("An account with this email already exists — sign in to see this order there."))
        return
    Address.objects.create(
        user=user, full_name=order.full_name, phone_number=order.phone_number, line1=order.line1,
        line2=order.line2, city=order.city, state=order.state, postal_code=order.postal_code, is_default=True,
    )
    Order.objects.filter(pk=order.pk, user__isnull=True).update(user=user)
    order.user = user
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    _notify_order_placed(order)

    from accounts.verification import send_verification_email

    send_verification_email(request, user)
    messages.success(request, _("Your account is ready — we've emailed you a link to confirm your address."))


def _attach_to_verified_account(request, order):
    """A guest used the email of an existing, verified account: file the order there too."""
    owner = get_user_model().objects.filter(email__iexact=order.email, email_verified=True, is_active=True).first()
    if not owner:
        return
    Order.objects.filter(pk=order.pk, user__isnull=True).update(user=owner)
    order.user = owner
    _notify_order_placed(order)
    messages.info(request, _("This order has been saved to the account for %(email)s — sign in to see it any time.")
                  % {"email": order.email})


def _send_confirmation(request, order):
    body = render_to_string("orders/emails/order_confirmation.txt",
                            {"order": order, "access_link": access_url(request, order)}, request=request)
    send_mail(_("Your order %(number)s is confirmed") % {"number": order.number}, body, None, [order.email],
              fail_silently=True)


def _get_visible_order(request, number):
    order = get_object_or_404(Order.objects.prefetch_related("items__product__media"), number=number)
    owns = request.user.is_authenticated and order.user_id == request.user.pk
    if not (owns or request.user.is_staff or number in request.session.get(SESSION_ORDERS_KEY, [])):
        raise Http404
    return order


def order_success(request, number):
    from catalog.related import similar_products

    order = _get_visible_order(request, number)
    bought = [item.product_id for item in order.items.all()]
    return render(request, "orders/order_success.html", {
        "order": order,
        "suggestions": similar_products(bought, limit=4),
        "access_link": None if order.user_id else access_url(request, order),
        "email_has_account": (not request.user.is_authenticated and not order.user_id
                              and get_user_model().objects.filter(email__iexact=order.email).exists()),
    })


@login_required
def order_history(request):
    orders = request.user.orders.prefetch_related("items")
    return render(request, "orders/order_history.html", {"orders": orders})


def order_detail(request, number):
    order = _get_visible_order(request, number)
    owner_view = request.user.is_authenticated and order.user_id == request.user.pk
    return render(request, "orders/order_detail.html", {
        "order": order,
        # Guests (and staff peeking at someone else's order) get a standalone page, not the account shell.
        "base_template": "accounts/account_base.html" if owner_view else "orders/guest_base.html",
        "is_guest_view": not owner_view,
        "access_link": access_url(request, order) if not order.user_id else None,
        "email_has_account": (not request.user.is_authenticated and (order.user_id is not None or get_user_model()
                              .objects.filter(email__iexact=order.email).exists())),
    })


def order_access(request, number, token):
    """Signed link from the confirmation email — works on any device, no account needed."""
    order = Order.objects.filter(number=number).only("number", "email").first()
    if not order or not token_is_valid(order, token):
        messages.error(request, _("That order link is invalid or has expired. Track your order with its number "
                                  "and email instead."))
        return redirect("orders:track")
    remember_order(request, number)
    return redirect("orders:detail", number=number)


def track_order(request):
    form = TrackOrderForm(request.GET or None)
    order = None
    if request.GET and form.is_valid():
        order = Order.objects.filter(
            number=form.cleaned_data["number"], email__iexact=form.cleaned_data["email"]
        ).prefetch_related("items").first()
        if not order:
            form.add_error(None, _("We couldn't find an order with those details. Please check and try again."))
        else:
            # Number + email are the guest's credentials — let this browser open the full order page too.
            remember_order(request, order.number)
    has_account = bool(order) and not request.user.is_authenticated and (
        order.user_id is not None or get_user_model().objects.filter(email__iexact=order.email).exists())
    return render(request, "orders/track_order.html", {
        "form": form, "order": order, "has_account": has_account,
        "signup_url": f"{reverse('accounts:signup')}?{urlencode({'email': order.email})}" if order else "",
    })
