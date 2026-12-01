"""Moderation's pages: the queue, reviewing content, a member's standing for moderators, the
log, and a member's own standing.

Every page but the member's own standing is for moderators (`services.can_moderate`): a
signed-out visitor is sent to sign in, and any other member gets a 404, before anything is
looked up, so the URLs reveal nothing. The actions are plain forms that post and come back
with a message; a refused or invalid one renders the page again with its errors.
"""

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import dateformat, timezone
from django.views import View
from django.views.generic import TemplateView

from config.listing import ListingMixin, clean_page
from forums import strings as forum_strings
from forums.views import attachments_context, count_words, mark_invalid, person
from reports.moderation import Visibility

from . import services, strings
from .forms import ContentActionForm, LiftForm, RestrictForm, WarnForm
from .listing import LOG
from .models import ModerationAction

User = get_user_model()
Kind = ModerationAction.Kind
PER_PAGE = 20


class ModeratorRequiredMixin(LoginRequiredMixin):
    """Moderators only: a signed-out visitor goes to sign in, anyone else gets a 404 before
    the page looks anything up (`find`)."""

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not services.can_moderate(request.user):
            raise Http404
        self.find(**kwargs)
        return super().dispatch(request, *args, **kwargs)

    def find(self, **kwargs) -> None:
        """Look up what the URL names (a 404 if it doesn't exist)."""


def kind_of(action: ModerationAction) -> str:
    """The kind of content an action was on (`post`, `comment`, `showcase`), or "" for an
    action on an account alone. Content types are cached: no query."""
    if not action.content_type_id:
        return ""
    return services.kind_of_model(
        ContentType.objects.get_for_id(action.content_type_id).model_class()
    )


def kind_label(kind: str) -> str:
    return strings.KIND_LABELS.get(kind, "").lower()


def target_words(action: ModerationAction) -> str:
    """What an action was on, as the log says it: `the post “Free robux”`, or `@spammer`."""
    if kind := kind_of(action):
        return f"the {kind_label(kind)} “{action.target_label}”"
    return f"@{action.target_label}"


def until_words(action: ModerationAction) -> str:
    if action.kind != Kind.RESTRICT:
        return ""
    if action.until is None:
        return strings.UNTIL_LIFTED
    return strings.LOG_UNTIL.format(until=services.when(action.until))


def log_row(action: ModerationAction, *, links: bool = True) -> dict:
    """One log entry as the moderators' pages show it."""
    kind = kind_of(action)
    return {
        "action": action,
        "line": strings.LOG_ENTRY.format(
            actor=action.actor_name, verb=strings.VERBS[action.kind], target=target_words(action)
        ),
        "until": until_words(action),
        "content_url": (
            reverse("moderation:content", args=[kind, action.object_id]) if links and kind else ""
        ),
        "member_url": (
            reverse("moderation:member", args=[action.member_name])
            if links and action.member_name
            else ""
        ),
    }


def history(actions) -> list[dict]:
    """Log rows, linking only to content and members that still exist (a query for the
    members, and one per kind of content)."""
    actions = list(actions)
    members = set(
        User.objects.filter(pk__in={a.member_id for a in actions if a.member_id}).values_list(
            "pk", flat=True
        )
    )
    existing: set[tuple[int, int]] = set()
    for type_id in {a.content_type_id for a in actions if a.content_type_id}:
        model = ContentType.objects.get_for_id(type_id).model_class()
        ids = {a.object_id for a in actions if a.content_type_id == type_id}
        existing |= {
            (type_id, pk) for pk in model.objects.filter(pk__in=ids).values_list("pk", flat=True)
        }
    rows = []
    for action in actions:
        row = log_row(action)
        if (action.content_type_id, action.object_id) not in existing:
            row["content_url"] = ""
            if action.content_type_id:
                row["deleted"] = True
        if action.member_id not in members:
            row["member_url"] = ""
        rows.append(row)
    return rows


def simple_pager(page, url: str) -> dict:
    """Previous and next links for a list paged by `?page=` alone."""
    return {
        "total": page.paginator.num_pages,
        "label": strings.PAGE.format(number=page.number, total=page.paginator.num_pages),
        "previous": f"{url}?page={page.number - 1}" if page.has_previous() else "",
        "next": f"{url}?page={page.number + 1}" if page.has_next() else "",
    }


# ---------- The queue ----------


class QueueView(ModeratorRequiredMixin, TemplateView):
    """The items with reports waiting, longest waiting first, 20 a page."""

    template_name = "moderation/queue.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        values = self.request.GET.getlist("page")
        number = clean_page(values[0]) if len(values) == 1 else 1
        page = Paginator(services.queue(), PER_PAGE).get_page(number)
        rows = []
        for item in page:
            content = item.content
            rows.append(
                {
                    "item": item,
                    "kind_label": strings.KIND_LABELS[item.kind],
                    "title": services.label_of(content),
                    "author": person(content.author),
                    "author_name": content.author.get_username(),
                    "on": (
                        strings.QUEUE_ON.format(title=content.post.title)
                        if item.kind == "comment"
                        else ""
                    ),
                    "count": count_words(
                        item.count, strings.QUEUE_REPORTS, strings.QUEUE_REPORTS_PLURAL
                    ),
                    "url": reverse("moderation:content", args=[item.kind, content.pk]),
                }
            )
        context.update(
            text=strings,
            page=page,
            rows=rows,
            count=page.paginator.count,
            pager=simple_pager(page, reverse("moderation:queue")),
        )
        return context


# ---------- Reviewing content ----------


class ContentMixin(ModeratorRequiredMixin):
    """The content named by the URL, whatever its state; a 404 for an unknown kind or a
    missing item."""

    def find(self, **kwargs) -> None:
        self.kind = kwargs["kind"]
        model = services.content_model(self.kind)
        if model is None:
            raise Http404
        try:
            self.content = services.find_content(self.kind, kwargs["pk"])
        except model.DoesNotExist:
            raise Http404 from None

    def can_warn(self) -> bool:
        """Whether the moderator may warn this content's author (not an admin, not them)."""
        author = self.content.author
        return not (author.is_staff or author.is_superuser or author.pk == self.request.user.pk)

    def page(self, *, act_form=None, status: int = 200):
        content, kind = self.content, self.kind
        label = kind_label(kind)
        actions = services.available_actions(content)
        waiting = set(services.pending_reports(content).values_list("pk", flat=True))
        reports = [
            {
                "report": report,
                "reporter": person(report.reporter) if report.reporter else None,
                "waiting": report.pk in waiting,
            }
            for report in content.reports.filter(kind="abuse")
            .select_related("reporter__profile")
            .order_by("-created", "-pk")
        ]
        restriction = services.active_restriction(content.author)
        context = {
            "text": strings,
            "kind": kind,
            "kind_label": strings.KIND_LABELS[kind],
            "label": label,
            "content": content,
            "title": services.label_of(content),
            "author": person(content.author),
            "author_name": content.author.get_username(),
            "author_url": reverse("moderation:member", args=[content.author.get_username()]),
            "author_restricted": restriction is not None,
            "author_actable": self.can_warn(),
            "public_url": content.get_absolute_url(),
            "reports": reports,
            "actions": actions,
            "act_form": act_form or ContentActionForm(actions=actions, can_warn=self.can_warn()),
            "history": history(ModerationAction.objects.about_content(content)),
            "heading": strings.CONTENT_TITLE.format(label=label),
            "acting_title": strings.ACT_TITLE.format(label=label),
            "nothing": strings.ACT_NOTHING.format(label=label),
            "no_reports": strings.REPORTS_NONE.format(label=label),
            "view_public": strings.VIEW_PUBLIC.format(label=label),
            "warn_help": strings.WARN_AUTHOR_HELP.format(
                label=label, name=content.author.get_username()
            ),
            "visible": content.state == Visibility.VISIBLE,
        }
        if kind == "post":  # its photos and files, as its page shows them
            context.update(attachments=attachments_context(content), forum_text=forum_strings)
        form = context["act_form"]
        if act_form is not None:
            mark_invalid(act_form)
        chosen = form["action"].value() if form.is_bound else ""
        context["tiles"] = [
            {
                "value": action,
                "title": strings.ACTIONS[action][0],
                "text": strings.ACTIONS[action][1],
                "icon": strings.ACTIONS[action][2],
                "checked": action == chosen,
            }
            for action in actions
        ]
        context["tiles_invalid"] = form.is_bound and bool(
            form.errors.get("action") or form.non_field_errors()
        )
        context["warn_checked"] = (
            form.is_bound and form["warn"].value() if "warn" in form.fields else False
        )
        return render(self.request, "moderation/content.html", context, status=status)

    def back(self):
        return HttpResponseRedirect(
            reverse("moderation:content", args=[self.kind, self.content.pk])
        )


class ContentView(ContentMixin, View):
    """A reported (or any) item: its reports, its history, and the actions open to it."""

    def get(self, request, kind, pk):
        return self.page()


class ContentActView(ContentMixin, View):
    """POST: hide, remove, restore or dismiss with a reason, and/or warn the author about it
    with a reason from the menu: one transaction, so both happen or neither does."""

    http_method_names = ["post"]

    def post(self, request, kind, pk):
        form = ContentActionForm(
            request.POST,
            actions=services.available_actions(self.content),
            can_warn=self.can_warn(),
        )
        if not form.is_valid():
            return self.page(act_form=form)
        action, warning = form.cleaned_data.get("action"), form.cleaned_data.get("warning")
        author, label = self.content.author, kind_label(self.kind)
        done = []
        try:
            with transaction.atomic():
                if action:
                    services.act_on_content(
                        request.user, self.content, action, form.cleaned_data["reason"]
                    )
                    done.append(strings.ACTED[action].format(label=label))
                if warning:
                    services.warn(request.user, author, warning, content=self.content)
                    done.append(strings.WARNED.format(name=author.get_username()))
        except services.ModerationRefused as error:
            form.add_error(None, str(error))
            return self.page(act_form=form)
        except ValidationError as error:
            form.add_error("reason", error.messages)
            return self.page(act_form=form)
        messages.success(request, " ".join(done))
        return self.back()


# ---------- A member ----------


class MemberMixin(ModeratorRequiredMixin):
    """The member named by the URL (any case); a 404 for nobody."""

    def find(self, **kwargs) -> None:
        self.member = get_object_or_404(
            User.objects.select_related("profile"), username__iexact=kwargs["username"]
        )

    def page(self, *, warn_form=None, restrict_form=None, lift_form=None):
        member, user = self.member, self.request.user
        restriction = services.active_restriction(member)
        actions = ModerationAction.objects.about_member(member)
        name = member.get_username()
        context = {
            "text": strings,
            "member": member,
            "person": person(member),
            "name": name,
            "since": dateformat.format(timezone.localtime(member.date_joined), "F Y"),
            "restriction": restriction,
            "restricted_words": (
                ""
                if restriction is None
                else strings.MEMBER_RESTRICTED_INDEFINITELY
                if restriction.until is None
                else strings.MEMBER_RESTRICTED.format(until=services.when(restriction.until))
            ),
            "warnings": actions.filter(kind=Kind.WARN).count(),
            "is_admin": member.is_staff or member.is_superuser,
            "is_self": member.pk == user.pk,
            "warn_form": warn_form or WarnForm(),
            "restrict_form": restrict_form or RestrictForm(),
            "lift_form": lift_form or LiftForm(),
            "history": history(actions),
            "warn_submit": strings.WARN_SUBMIT.format(name=name),
            "restrict_submit": strings.RESTRICT_SUBMIT.format(name=name),
        }
        for form in (warn_form, restrict_form, lift_form):
            if form is not None:
                mark_invalid(form)
        return render(self.request, "moderation/member.html", context)

    def back(self):
        return HttpResponseRedirect(reverse("moderation:member", args=[self.member.username]))

    def run(self, form_name: str, form, act, done: str):
        """Validate `form`, call `act(cleaned_data)`, and come back with `done` or the errors."""
        if not form.is_valid():
            return self.page(**{form_name: form})
        try:
            action = act(form.cleaned_data)
        except services.ModerationRefused as error:
            form.add_error(None, str(error))
            return self.page(**{form_name: form})
        except ValidationError as error:
            form.add_error("reason" if "reason" in form.fields else None, error.messages)
            return self.page(**{form_name: form})
        until = until_words(action)
        messages.success(
            self.request, done.format(name=self.member.get_username(), until=until).strip()
        )
        return self.back()


class MemberView(MemberMixin, View):
    """A member's standing for moderators: their restriction, warnings and history."""

    def get(self, request, username):
        return self.page()


class WarnView(MemberMixin, View):
    http_method_names = ["post"]

    def post(self, request, username):
        return self.run(
            "warn_form",
            WarnForm(request.POST),
            lambda data: services.warn(request.user, self.member, data["warning"]),
            strings.WARNED,
        )


class RestrictView(MemberMixin, View):
    http_method_names = ["post"]

    def post(self, request, username):
        return self.run(
            "restrict_form",
            RestrictForm(request.POST),
            lambda data: services.restrict(
                request.user, self.member, data["reason"], duration=data["duration"]
            ),
            strings.RESTRICTED,
        )


class LiftView(MemberMixin, View):
    http_method_names = ["post"]

    def post(self, request, username):
        return self.run(
            "lift_form",
            LiftForm(request.POST),
            lambda data: services.lift(request.user, self.member, data["reason"]),
            strings.LIFTED,
        )


# ---------- The log ----------


class LogView(ModeratorRequiredMixin, ListingMixin, TemplateView):
    """Every action, newest first, 20 a page: searched, filtered by action and ordered by the
    query string (moderation.listing). An HTMX request gets the list's part."""

    template_name = "moderation/log.html"
    partial_template_name = "moderation/partials/log.html"
    listing = LOG
    list_id = "mod-log"

    def get_listing_queryset(self):
        return ModerationAction.objects.all()

    def get_list_url(self) -> str:
        return reverse("moderation:log")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        count = context["count"]
        page = context["page"]
        context.update(
            text=strings,
            count_words=count_words(count, strings.LOG_COUNT, strings.LOG_COUNT_PLURAL),
            empty=not count and not context["selection"].narrowed,
            rows=history(page),
        )
        return context


# ---------- The member's own standing ----------


def standing_row(action: ModerationAction) -> dict:
    """One entry of a member's own standing, in their words: never who the moderator was,
    and never that someone reported them (dismissals aren't shown)."""
    kind = kind_of(action)
    key = "warn_about" if action.kind == Kind.WARN and kind else action.kind
    if action.automatic and f"{key}_automatic" in strings.STANDING_ENTRIES:
        key = f"{key}_automatic"
    return {
        "action": action,
        "line": strings.STANDING_ENTRIES[key].format(
            label=kind_label(kind), target=action.target_label, until=until_words(action)
        ),
    }


class StandingView(LoginRequiredMixin, TemplateView):
    """The member's own standing: any restriction, warnings, and content of theirs that
    moderators took down or restored, each with its reason."""

    template_name = "moderation/standing.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        actions = ModerationAction.objects.about_member(user).exclude(kind=Kind.DISMISS)
        restriction = services.active_restriction(user)
        context.update(
            text=strings,
            restriction=restriction,
            restriction_message=services.restriction_message(user),
            rows=[standing_row(action) for action in actions],
        )
        return context
