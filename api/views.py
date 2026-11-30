"""The API's views (`/api/v1/`): read-only, by token (api.authentication).

Every view reads through the same querysets as the web pages, so the API shows a member
exactly what the web app shows them; anything else is a 404, never a 403.
"""

from django.db.models import OuterRef, Prefetch, Subquery
from rest_framework import exceptions, generics
from rest_framework.throttling import AnonRateThrottle

from projects.models import Project, ProjectMembership

from .serializers import ProjectDetailSerializer, ProjectSerializer


def projects_for(user):
    """The projects `user` may see, each with their role as `caller_role`, in a stable order
    (by name, then id)."""
    role = ProjectMembership.objects.filter(project=OuterRef("pk"), user=user).values("role")[:1]
    return (
        Project.objects.visible_to(user).annotate(caller_role=Subquery(role)).order_by("name", "pk")
    )


class RefusalThrottleMixin:
    """Count refused sign-ins against the caller's address.

    DRF checks sign-in and permissions before its throttles, so a request with no token, or
    a wrong one, would never reach the signed-out throttle. Here each refusal is counted
    against the address's `anon` rate, and past it the answer is a 429 instead of a 401.
    """

    def initial(self, request, *args, **kwargs):
        try:
            super().initial(request, *args, **kwargs)
        except (exceptions.NotAuthenticated, exceptions.AuthenticationFailed):
            throttle = AnonRateThrottle()
            if not throttle.allow_request(request, self):
                self.throttled(request, throttle.wait())
            raise


class ProjectListAPI(RefusalThrottleMixin, generics.ListAPIView):
    """The projects you're a member of, by name, 20 a page (`page`, `page_size` up to 100)."""

    serializer_class = ProjectSerializer

    def get_queryset(self):
        return projects_for(self.request.user)


class ProjectDetailAPI(RefusalThrottleMixin, generics.RetrieveAPIView):
    """One of your projects by its slug: its repository and its team. Anyone else's is a 404."""

    serializer_class = ProjectDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        team = ProjectMembership.objects.select_related("user").order_by("created", "pk")
        return (
            projects_for(self.request.user)
            .select_related("repository")
            .prefetch_related(Prefetch("memberships", queryset=team))
        )
