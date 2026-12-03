"""Game servers (/servers/): a member's servers on the panel, each one's page with its live
console, and power and command actions (docs/architecture/servers.md).

Members with a verified email address only: the panel account is made with that address.
A restricted member keeps their servers (a restriction is about posting, not hosting). A
server the member doesn't own, or that doesn't exist, is a 404 on every URL. Writes are
POSTs with CSRF; the console's token is never cached.
"""

import logging
import re

from allauth.account.internal.flows.email_verification import send_verification_email_for_user
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView

from accounts.access import has_verified_email, verify_email_url

from . import panel, services, strings

logger = logging.getLogger(__name__)
CONTROL = re.compile(r"[\x00-\x1f\x7f]")


class MemberRequiredMixin(LoginRequiredMixin):
    """Signed in with a verified email address; an unverified member is sent to verify
    (and the email is sent again), and the view never runs for them."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not has_verified_email(request.user):
            send_verification_email_for_user(request, request.user)
            next_path = request.get_full_path() if request.method == "GET" else ""
            return HttpResponseRedirect(verify_email_url(next_path))
        return super().dispatch(request, *args, **kwargs)


def problem(error: panel.PanelError) -> str:
    """Which notice a page shows for a panel failure."""
    if error.reason == "unconfigured":
        return "off"
    if error.reason == "refused":
        return "refused"
    if error.reason == "invalid":
        return "link_failed"
    return "down"


def detail_url(identifier: str) -> str:
    return reverse("servers:detail", args=[identifier])


@method_decorator(never_cache, name="dispatch")
class ServerListView(MemberRequiredMixin, TemplateView):
    """The member's servers as cards: state, address and usage. Links the member's panel
    account on first visit."""

    template_name = "servers/list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cards, notice = [], ""
        try:
            cards = [
                services.describe(server) for server in services.owned_servers(self.request.user)
            ]
        except panel.PanelError as error:
            notice = problem(error)
            logger.warning("Game servers list failed: %s (%s)", error.reason, error.status)
        count = strings.COUNT if len(cards) == 1 else strings.COUNT_PLURAL
        context.update(
            text=strings, cards=cards, notice=notice, count_text=count.format(count=len(cards))
        )
        return context


@method_decorator(never_cache, name="dispatch")
class ServerDetailView(MemberRequiredMixin, TemplateView):
    """One of the member's servers: its state and usage, power, the live console and the
    command line."""

    template_name = "servers/detail.html"

    def get(self, request, identifier):
        try:
            server = services.describe(services.owned(request.user, identifier))
        except services.NotOwned:
            raise Http404 from None
        except panel.PanelError as error:
            context = self.get_context_data(text=strings, notice=problem(error))
            return self.render_to_response(context, status=503)
        context = self.get_context_data(
            text=strings,
            server=server,
            signals=[(key, strings.POWER_LABELS[key]) for key in panel.POWER_SIGNALS],
            command_limit=services.COMMAND_LIMIT,
        )
        return self.render_to_response(context)


class ServerActionView(MemberRequiredMixin, View):
    """Shared: POST only, answered with a redirect to the server's page and a message."""

    http_method_names = ["post"]

    def done(self, request, identifier: str) -> HttpResponse:
        if request.htmx:
            response = HttpResponse(status=204)
            response["HX-Redirect"] = detail_url(identifier)
            return response
        return HttpResponseRedirect(detail_url(identifier))

    def failed(self, request, identifier: str, error: panel.PanelError) -> HttpResponse:
        logger.warning("Game server action failed: %s (%s)", error.reason, error.status)
        reason = strings.REASONS.get(error.reason, strings.REASONS["failed"])
        messages.error(request, strings.FAILED.format(reason=reason))
        return self.done(request, identifier)


class PowerView(ServerActionView):
    """POST `signal` (start, restart, stop or kill) to one of the member's servers."""

    def post(self, request, identifier):
        signal = request.POST.get("signal", "")
        try:
            if signal not in panel.POWER_SIGNALS:
                services.owned(request.user, identifier)  # still a 404 for others' servers
                messages.error(request, strings.POWER_REFUSED)
                return self.done(request, identifier)
            server = services.power(request.user, identifier, signal)
        except services.NotOwned:
            raise Http404 from None
        except panel.PanelError as error:
            return self.failed(request, identifier, error)
        messages.success(
            request,
            strings.POWER_SENT.format(signal=strings.POWER_LABELS[signal], name=server["name"]),
        )
        return self.done(request, identifier)


class CommandView(ServerActionView):
    """POST `command`: typed into the console of one of the member's servers. The page's
    script asks for JSON (`Accept: application/json`) and gets a 204 or a 400 with the
    message; without JavaScript the form redirects back with a message."""

    def post(self, request, identifier):
        text = request.POST.get("command", "").strip()
        wants_json = "application/json" in request.headers.get("Accept", "")
        refusal = ""
        if not text:
            refusal = strings.COMMAND_EMPTY
        elif len(text) > services.COMMAND_LIMIT or CONTROL.search(text):
            refusal = strings.COMMAND_TOO_LONG.format(limit=services.COMMAND_LIMIT)
        try:
            if refusal:
                services.owned(request.user, identifier)
            else:
                services.command(request.user, identifier, text)
        except services.NotOwned:
            raise Http404 from None
        except panel.PanelError as error:
            if error.reason == "invalid" and not refusal:
                refusal = strings.COMMAND_OFFLINE  # the panel refuses commands to a stopped server
            elif not refusal:
                if wants_json:
                    reason = strings.REASONS.get(error.reason, strings.REASONS["failed"])
                    return JsonResponse(
                        {"message": strings.FAILED.format(reason=reason)}, status=502
                    )
                return self.failed(request, identifier, error)
        if refusal:
            if wants_json:
                return JsonResponse({"message": refusal}, status=400)
            messages.error(request, refusal)
            return self.done(request, identifier)
        if wants_json:
            return HttpResponse(status=204)
        messages.success(request, strings.COMMAND_SENT.format(command=text))
        return self.done(request, identifier)


@method_decorator(never_cache, name="dispatch")
class ConsoleView(MemberRequiredMixin, View):
    """GET: the console's socket address and a fresh token (it lasts ten minutes; the page
    asks again when the panel says it's expiring), for one of the member's servers."""

    http_method_names = ["get"]

    def get(self, request, identifier):
        try:
            console = services.console(request.user, identifier)
        except services.NotOwned:
            raise Http404 from None
        except panel.PanelError as error:
            reason = strings.REASONS.get(error.reason, strings.REASONS["failed"])
            return JsonResponse({"message": strings.FAILED.format(reason=reason)}, status=502)
        return JsonResponse(console)
