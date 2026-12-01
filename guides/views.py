"""Guide pages, in the app shell's Community area.

Anyone may browse the list and open a guide. Writing needs a verified, unrestricted member;
editing and deleting are its author's alone. For anyone else (another member, an admin who
isn't the author, a signed-out visitor) the edit and delete URLs are a 404, never a 403,
found before anything else runs, so they reveal nothing.

The list works in place through HTMX (its part) and as a plain page without JavaScript.
Writing, editing and deleting are full pages.
"""

from django.contrib import messages
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views import View
from django.views.generic import DetailView, TemplateView

from accounts.access import EmailNotVerified, VerifiedEmailRequiredMixin, verify_email_url
from accounts.limits import LimitReached
from config.listing import ListingMixin
from forums.views import HtmxAwareMixin, count_words, mark_invalid, person
from reports.moderation import is_published
from reports.services import has_reported

from . import services, strings
from .forms import GuideForm
from .listing import GUIDES
from .models import Guide


class AuthorGuideMixin:
    """The guide named by the URL, if the caller wrote it; a 404 otherwise, for a signed-out
    visitor too, before any other check (sign-in, verification) can run."""

    def dispatch(self, request, *args, **kwargs):
        self.guide = get_object_or_404(
            Guide.objects.visible_to(request.user).authored_by(request.user), slug=kwargs["slug"]
        )
        return super().dispatch(request, *args, **kwargs)


class GuideListView(ListingMixin, TemplateView):
    """The guides the visitor may see, 20 a page: searched, filtered (kind, topic) and
    ordered by the query string (guides.listing), newest first without one. An HTMX request
    gets the list's part."""

    template_name = "guides/list.html"
    partial_template_name = "guides/partials/guide_list.html"
    listing = GUIDES
    list_id = "guide-list"

    def get_listing_queryset(self):
        return Guide.objects.visible_to(self.request.user).select_related("author__profile")

    def get_list_url(self) -> str:
        return reverse("guides:list")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        count = context["count"]
        context.update(
            text=strings,
            count_words=count_words(count, strings.GUIDES_COUNT, strings.GUIDES_COUNT_PLURAL),
            empty=not count and not context["selection"].narrowed,
            rows=[{"guide": guide, "author": person(guide.author)} for guide in context["page"]],
        )
        return context


class GuideDetailView(DetailView):
    """A guide, for anyone (hidden ones for staff only), its body rendered safely."""

    template_name = "guides/detail.html"
    context_object_name = "guide"

    def get_queryset(self):
        return Guide.objects.visible_to(self.request.user).select_related("author__profile")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        guide, user = self.object, self.request.user
        is_author = guide.is_author(user)
        can_report = user.is_authenticated and not is_author and is_published(guide)
        context.update(
            text=strings,
            author=person(guide.author),
            body=guide.rendered_body(),
            is_author=is_author,
            can_report=can_report,
            reported=can_report and has_reported(user, guide),
        )
        return context


class GuideFormMixin:
    """The write and edit pages: the form and the words around it."""

    template_name = "guides/form.html"

    def make_form(self, *args, **kwargs) -> GuideForm:
        return GuideForm(
            *args, may_mark_official=services.may_mark_official(self.request.user), **kwargs
        )

    def form_page(self, form: GuideForm, **extra):
        mark_invalid(form)
        return render(self.request, self.template_name, {"text": strings, "form": form, **extra})


class GuideCreateView(HtmxAwareMixin, VerifiedEmailRequiredMixin, GuideFormMixin, View):
    """Write a guide (verified members, three a day). The page says so before the member
    writes when they've reached the limit; the service decides."""

    def page(self, form: GuideForm):
        return self.form_page(
            form,
            title=strings.CREATE_TITLE,
            lede=strings.CREATE_LEDE,
            submit=strings.PUBLISH,
            cancel_url=reverse("guides:list"),
            limit=services.limit_message(self.request.user),
        )

    def get(self, request):
        return self.page(self.make_form())

    def post(self, request):
        form = self.make_form(request.POST)
        if not form.is_valid():
            return self.page(form)
        try:
            guide = services.create_guide(request.user, **form.cleaned_data)
        except EmailNotVerified:
            return HttpResponseRedirect(verify_email_url())
        except LimitReached as error:
            form.add_error(None, str(error))
            return self.page(form)
        messages.success(request, strings.CREATED)
        return HttpResponseRedirect(guide.get_absolute_url())


class GuideEditView(
    HtmxAwareMixin, AuthorGuideMixin, VerifiedEmailRequiredMixin, GuideFormMixin, View
):
    """Edit a guide (its verified author only). Its address stays the same."""

    def page(self, form: GuideForm):
        return self.form_page(
            form,
            guide=self.guide,
            title=strings.EDIT_TITLE,
            lede="",
            submit=strings.SAVE,
            cancel_url=self.guide.get_absolute_url(),
            limit="",
        )

    def get(self, request, slug):
        return self.page(self.make_form(initial=GuideForm.initial_for(self.guide)))

    def post(self, request, slug):
        form = self.make_form(request.POST)
        if not form.is_valid():
            return self.page(form)
        try:
            services.edit_guide(request.user, self.guide, **form.cleaned_data)
        except EmailNotVerified:
            return HttpResponseRedirect(verify_email_url())
        messages.success(request, strings.SAVED)
        return HttpResponseRedirect(self.guide.get_absolute_url())


class GuideDeleteView(HtmxAwareMixin, AuthorGuideMixin, View):
    """Delete a guide (its author only) after confirming, then back to the list."""

    def get(self, request, slug):
        return render(request, "guides/confirm_delete.html", {"text": strings, "guide": self.guide})

    def post(self, request, slug):
        services.delete_guide(request.user, self.guide)
        messages.success(request, strings.DELETED)
        return HttpResponseRedirect(reverse("guides:list"))
