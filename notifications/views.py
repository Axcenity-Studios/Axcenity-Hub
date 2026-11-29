"""The member's notifications: the list (20 a page, newest first) and marking them read."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.views import View
from django.views.generic import TemplateView

from config.listing import clean_page

from . import services, strings
from .models import Notification

PER_PAGE = 20


class NotificationListView(LoginRequiredMixin, TemplateView):
    """The member's own notifications; unread ones are marked New until Mark all as read."""

    template_name = "notifications/list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        values = self.request.GET.getlist("page")
        number = clean_page(values[0]) if len(values) == 1 else 1
        mine = Notification.objects.filter(recipient=self.request.user)
        page = Paginator(mine, PER_PAGE).get_page(number)
        url = reverse("notifications:list")
        context.update(
            text=strings,
            page=page,
            unread=services.unread_count(self.request.user),
            pager={
                "total": page.paginator.num_pages,
                "label": strings.PAGE.format(number=page.number, total=page.paginator.num_pages),
                "previous": f"{url}?page={page.number - 1}" if page.has_previous() else "",
                "next": f"{url}?page={page.number + 1}" if page.has_next() else "",
            },
        )
        return context


class MarkReadView(LoginRequiredMixin, View):
    """POST: mark every one of the member's notifications as read."""

    http_method_names = ["post"]

    def post(self, request):
        services.mark_all_read(request.user)
        messages.success(request, strings.MARKED)
        return HttpResponseRedirect(reverse("notifications:list"))
