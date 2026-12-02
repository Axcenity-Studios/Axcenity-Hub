"""Who manages the site's integrations: active superusers, and no one else."""


def can_manage(user) -> bool:
    """Whether `user` may see and change the Integrations page."""
    return bool(getattr(user, "is_authenticated", False) and user.is_active and user.is_superuser)
