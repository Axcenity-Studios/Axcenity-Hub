"""What the API says about a project: the fields a member sees on its web pages, and none
of the Hub's own bookkeeping (no webhook id or secret, ETag, who linked it, or emails)."""

from rest_framework import serializers

from projects.models import Project, ProjectMembership, RepositoryLink


class RepositorySerializer(serializers.ModelSerializer):
    class Meta:
        model = RepositoryLink
        fields = [
            "full_name", "html_url", "description", "default_branch", "private", "archived",
            "pushed_at", "deleted_on_github", "fetched_at",
        ]  # fmt: skip


class MemberSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username")

    class Meta:
        model = ProjectMembership
        fields = ["username", "role", "created"]


class ProjectSerializer(serializers.ModelSerializer):
    """A project in a list: its name, address, description, dates and the caller's role."""

    role = serializers.CharField(source="caller_role")
    url = serializers.HyperlinkedIdentityField(view_name="api:project_detail", lookup_field="slug")
    web_url = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = ["name", "slug", "description", "role", "created", "updated", "url", "web_url"]

    def get_web_url(self, project: Project) -> str:
        return self.context["request"].build_absolute_uri(project.get_absolute_url())


class ProjectDetailSerializer(ProjectSerializer):
    """One project: the list's fields, its repository (or null) and its team."""

    repository = serializers.SerializerMethodField()
    members = MemberSerializer(source="memberships", many=True)

    class Meta(ProjectSerializer.Meta):
        fields = [*ProjectSerializer.Meta.fields, "repository", "members"]

    def get_repository(self, project: Project) -> dict | None:
        link = getattr(project, "repository", None)  # the reverse one-to-one, or None
        return RepositorySerializer(link).data if link is not None else None
