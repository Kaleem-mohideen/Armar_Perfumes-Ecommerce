from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.utils.translation import ngettext
from django.views.decorators.http import require_POST
from django.views.generic import CreateView

from core.utils import safe_next_url

from .forms import (
    AddressForm,
    EmailAuthenticationForm,
    ProfileForm,
    SignUpForm,
    StyledPasswordChangeForm,
    StyledPasswordResetForm,
    StyledSetPasswordForm,
)
from .models import Address
from .verification import mark_verified, send_verification_email, user_from_token


class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = "accounts/signup.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("accounts:dashboard")
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        # "Create an account" links from order pages pre-fill the checkout email.
        return {"email": self.request.GET.get("email", "").strip()[:254]}

    def form_valid(self, form):
        user = form.save()
        login(self.request, user, backend="django.contrib.auth.backends.ModelBackend")
        send_verification_email(self.request, user)
        messages.success(self.request, _("Welcome, %(name)s. Your account is ready.") % {"name": user.display_name})
        messages.info(self.request, _("We've sent a confirmation link to %(email)s — confirm it to link any earlier "
                                      "guest orders.") % {"email": user.email})
        return redirect(safe_next_url(self.request, reverse_lazy("accounts:dashboard")))


class SignInView(auth_views.LoginView):
    form_class = EmailAuthenticationForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        if not form.cleaned_data.get("remember_me"):
            self.request.session.set_expiry(0)  # expire when the browser closes
        response = super().form_valid(form)
        messages.success(self.request, _("Welcome back, %(name)s.") % {"name": self.request.user.display_name})
        return response


class SignOutView(auth_views.LogoutView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, _("You have been signed out. See you soon."))
        return response


class PasswordChangeView(auth_views.PasswordChangeView):
    form_class = StyledPasswordChangeForm
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:dashboard")

    def form_valid(self, form):
        messages.success(self.request, _("Your password has been updated."))
        return super().form_valid(form)


class PasswordResetView(auth_views.PasswordResetView):
    form_class = StyledPasswordResetForm
    template_name = "accounts/password_reset.html"
    email_template_name = "accounts/emails/password_reset_email.txt"
    subject_template_name = "accounts/emails/password_reset_subject.txt"
    success_url = reverse_lazy("accounts:password_reset_done")


class PasswordResetDoneView(auth_views.PasswordResetDoneView):
    template_name = "accounts/password_reset_done.html"


class PasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    form_class = StyledSetPasswordForm
    template_name = "accounts/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")

    def form_valid(self, form):
        response = super().form_valid(form)
        # Following the reset link proves the customer owns the mailbox.
        mark_verified(form.user)
        return response


class PasswordResetCompleteView(auth_views.PasswordResetCompleteView):
    template_name = "accounts/password_reset_complete.html"


@login_required
def dashboard(request):
    user = request.user
    context = {
        "recent_orders": user.orders.prefetch_related("items")[:3],
        "order_count": user.orders.count(),
        "wishlist_count": user.wishlist_items.count(),
        "review_count": user.reviews.count(),
        "default_address": user.default_address,
    }
    return render(request, "accounts/dashboard.html", context)


def verify_email(request, token):
    user = user_from_token(token)
    if user is None:
        messages.error(request, _("That confirmation link is invalid or has expired. Request a new one below."))
        return redirect("accounts:dashboard" if request.user.is_authenticated else "accounts:login")
    already = user.email_verified
    linked = mark_verified(user)
    if already:
        messages.info(request, _("Your email address is already confirmed."))
    else:
        messages.success(request, _("Thank you — your email address is confirmed."))
        from notifications.services import notify
        notify(user, _("Email address confirmed"), _("Your account is fully set up."))
    if linked:
        messages.info(request, ngettext(
            "%(n)d earlier guest order is now in your order history.",
            "%(n)d earlier guest orders are now in your order history.", linked) % {"n": linked})
    if request.user.is_authenticated and request.user.pk == user.pk:
        return redirect("orders:history" if linked else "accounts:dashboard")
    return redirect("accounts:login")


@login_required
@require_POST
def resend_verification(request):
    if request.user.email_verified:
        messages.info(request, _("Your email address is already confirmed."))
    else:
        send_verification_email(request, request.user)
        messages.success(request, _("A new confirmation link is on its way to %(email)s.") % {"email": request.user.email})
    return redirect(safe_next_url(request, reverse_lazy("accounts:dashboard")))


@login_required
def profile(request):
    original_email = request.user.email
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        email_changed = user.email.lower() != original_email.lower()
        if email_changed:
            user.email_verified = False
            user.email_verified_at = None
        user.save()
        form.save_m2m()
        messages.success(request, _("Your profile has been saved."))
        if email_changed:
            send_verification_email(request, user)
            messages.info(request, _("Please confirm your new email address — we've sent a link to %(email)s.")
                          % {"email": user.email})
        return redirect("accounts:profile")
    return render(request, "accounts/profile.html", {"form": form})


@login_required
def address_list(request):
    return render(request, "accounts/address_list.html", {"addresses": request.user.addresses.all()})


class AddressCreateView(LoginRequiredMixin, CreateView):
    form_class = AddressForm
    template_name = "accounts/address_form.html"
    extra_context = {"title": gettext_lazy("Add a new address")}

    def get_initial(self):
        user = self.request.user
        return {"full_name": user.get_full_name(), "phone_number": user.phone_number}

    def form_valid(self, form):
        form.instance.user = self.request.user
        form.save()
        messages.success(self.request, _("Address saved."))
        return redirect(safe_next_url(self.request, reverse_lazy("accounts:address_list")))


@login_required
def address_update(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    form = AddressForm(request.POST or None, instance=address)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Address updated."))
        return redirect("accounts:address_list")
    return render(request, "accounts/address_form.html", {
        "form": form, "address": address, "title": _("Edit address"),
    })


@login_required
@require_POST
def address_delete(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    was_default = address.is_default
    address.delete()
    if was_default:
        replacement = request.user.addresses.first()
        if replacement:
            replacement.is_default = True
            replacement.save()
    messages.info(request, _("Address removed."))
    return redirect("accounts:address_list")


@login_required
@require_POST
def address_set_default(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.is_default = True
    address.save()
    messages.success(request, _("Default address updated."))
    return redirect("accounts:address_list")
