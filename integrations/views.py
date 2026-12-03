"""The Integrations page (/integrations/): superusers manage the external services' keys.

Superusers only: a signed-out visitor is sent to sign in, anyone else gets a 404. Every
page, GET included, needs a recent re-authentication (`api.reauth.recent_reauthentication`:
the password, or two-factor when it's on; signing in doesn't count). An expired one sends
the superuser to re-authenticate and back to the page, without replaying the POST, so a
secret is never parked in the session. Nothing is cached, and no saved secret is ever
rendered.
"""

import logging
import smtplib
from urllib.parse import urlencode

from allauth.mfa.utils import is_mfa_enabled
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.mail import send_mail
from django.http import Http404, HttpResponseRedirect
from django.urls import reverse
from django.utils import dateformat
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView

from api import reauth

from . import config, forms, strings
from . import mail_providers as providers
from .access import can_manage
from .models import EmailSettings, PterodactylSettings, TurnstileSettings

logger = logging.getLogger(__name__)


def page_url(anchor: str = "") -> str:
    return reverse("integrations:index") + (f"#{anchor}" if anchor else "")


def ask_to_reauthenticate(request) -> HttpResponseRedirect:
    """To allauth's re-authentication (two-factor's when it's on), then back to the page."""
    page = "mfa_reauthenticate" if is_mfa_enabled(request.user) else "account_reauthenticate"
    return HttpResponseRedirect(f"{reverse(page)}?{urlencode({'next': page_url()})}")


@method_decorator(never_cache, name="dispatch")
class SuperuserRequiredMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not can_manage(request.user):
            raise Http404
        if reauth.recent_reauthentication(request) is None:
            if request.method == "POST":
                messages.warning(request, strings.REAUTH_AGAIN)
            return ask_to_reauthenticate(request)
        return super().dispatch(request, *args, **kwargs)


def changed(row) -> str:
    """Who changed `row` last and when, in words."""
    if row.updated_at is None:
        return strings.NEVER_CHANGED
    when = dateformat.format(row.updated_at, "j M Y, H:i")
    who = f"@{row.updated_by.get_username()}" if row.updated_by else "—"
    return strings.LAST_CHANGED_BY.format(when=when, who=who)


def mail_route(smtp: config.Smtp | None) -> str:
    """How email is sent now, in words: the saved provider and host, or the server's."""
    if smtp:
        return f"{smtp.provider.label} ({smtp.host}:{smtp.port})"
    backend = settings.ENVIRONMENT_MAILER["BACKEND"].rsplit(".", 2)[-2]
    return strings.EMAIL_ENVIRONMENT_MAILER.format(backend=backend)


class IntegrationsView(SuperuserRequiredMixin, TemplateView):
    template_name = "integrations/index.html"

    def get_context_data(self, *, turnstile_form=None, email_form=None, panel_form=None, **kwargs):
        context = super().get_context_data(**kwargs)
        turnstile_row, email_row = TurnstileSettings.load(), EmailSettings.load()
        panel_row = PterodactylSettings.load()
        smtp = config.smtp()
        context.update(
            text=strings,
            keys_ready=forms.keys_ready(),
            turnstile=config.turnstile(),
            turnstile_row=turnstile_row,
            turnstile_changed=changed(turnstile_row),
            turnstile_form=turnstile_form or forms.TurnstileForm(instance=turnstile_row),
            email_row=email_row,
            email_changed=changed(email_row),
            email_form=email_form or forms.EmailForm(instance=email_row),
            email_source=config.SITE if smtp else config.ENVIRONMENT,
            email_route=mail_route(smtp),
            email_from=config.from_email(),
            providers=providers.PROVIDERS.values(),
            smtp_key=providers.SMTP,
            test_text=strings.TEST_TEXT.format(address=self.request.user.email or "—"),
            panel=config.pterodactyl(),
            panel_row=panel_row,
            panel_changed=changed(panel_row),
            panel_form=panel_form or forms.PterodactylForm(instance=panel_row),
        )
        return context


class TurnstileView(IntegrationsView):
    """POST: save or remove the Turnstile keys."""

    http_method_names = ["post"]

    def post(self, request):
        form = forms.TurnstileForm(request.POST, instance=TurnstileSettings.load())
        if not form.is_valid():
            return self.render_to_response(self.get_context_data(turnstile_form=form), status=400)
        form.save(request.user)
        removed = form.cleaned_data["remove"]
        logger.info(
            "Turnstile keys %s by user %s", "removed" if removed else "saved", request.user.pk
        )
        messages.success(request, strings.TURNSTILE_REMOVED if removed else strings.TURNSTILE_SAVED)
        return HttpResponseRedirect(page_url("turnstile"))


class PterodactylView(IntegrationsView):
    """POST: save or remove the game-server panel's address and keys."""

    http_method_names = ["post"]

    def post(self, request):
        form = forms.PterodactylForm(request.POST, instance=PterodactylSettings.load())
        if not form.is_valid():
            return self.render_to_response(self.get_context_data(panel_form=form), status=400)
        form.save(request.user)
        removed = form.cleaned_data["remove"]
        logger.info(
            "Pterodactyl settings %s by user %s", "removed" if removed else "saved", request.user.pk
        )
        messages.success(
            request, strings.PTERODACTYL_REMOVED if removed else strings.PTERODACTYL_SAVED
        )
        return HttpResponseRedirect(page_url("pterodactyl"))


class EmailView(IntegrationsView):
    """POST: save the email provider."""

    http_method_names = ["post"]

    def post(self, request):
        form = forms.EmailForm(request.POST, instance=EmailSettings.load())
        if not form.is_valid():
            return self.render_to_response(self.get_context_data(email_form=form), status=400)
        row = form.save(request.user)
        logger.info("Email settings saved (%s) by user %s", row.provider, request.user.pk)
        messages.success(request, strings.EMAIL_SAVED)
        return HttpResponseRedirect(page_url("email"))


class EmailTestView(SuperuserRequiredMixin, View):
    """POST: send one email to the superuser through the mailer in effect, and say how it
    went. A failure names the error's kind (and SMTP code), never a secret."""

    http_method_names = ["post"]

    def post(self, request):
        address = request.user.email
        if not address:
            messages.error(request, strings.TEST_NO_ADDRESS)
            return HttpResponseRedirect(page_url("email"))
        route = mail_route(config.smtp())
        body = strings.TEST_BODY.format(route=route, who=f"@{request.user.get_username()}")
        try:
            send_mail(strings.TEST_SUBJECT, body, None, [address])
        except (smtplib.SMTPException, OSError) as error:
            code = getattr(error, "smtp_code", None)
            kind = type(error).__name__ + (f" ({code})" if code else "")
            logger.warning("Integrations test email failed: %s", kind)
            messages.error(request, strings.TEST_FAILED.format(error=kind))
        else:
            messages.success(request, strings.TEST_SENT.format(address=address, route=route))
        return HttpResponseRedirect(page_url("email"))
