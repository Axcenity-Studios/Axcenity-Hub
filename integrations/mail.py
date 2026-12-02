"""The Hub's mailer (settings.MAILERS["default"]): the provider saved on the Integrations
page when there is one, else the environment's mailer (its "fallback" option).

It reads the saved settings when it's made, so each email (or batch) uses what's saved at
that moment. Messages From the default address are sent From the saved one instead.
"""

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.backends.smtp import EmailBackend as SmtpBackend
from django.utils.module_loading import import_string

from . import config

_UNSET = object()


class EmailBackend(BaseEmailBackend):
    """Hands every call to the backend in effect (`inner`)."""

    def __init__(
        self,
        *,
        fallback: dict | None = None,
        alias=None,
        fail_silently=_UNSET,
        _ignore_unknown_kwargs=None,
        **kwargs,
    ):
        super().__init__(alias=alias, _ignore_unknown_kwargs=_ignore_unknown_kwargs, **kwargs)
        # Django's deprecated get_connection(fail_silently=...) still passes it through.
        extra = {}
        if fail_silently is not _UNSET:
            self.fail_silently = fail_silently
            extra = {"fail_silently": fail_silently, "_ignore_unknown_kwargs": {"fail_silently"}}
        smtp = config.smtp()
        self.source = config.SITE if smtp else config.ENVIRONMENT
        if smtp:
            self.inner = SmtpBackend(alias=alias, **smtp.options(), **extra)
        else:
            fallback = fallback or {"BACKEND": "django.core.mail.backends.smtp.EmailBackend"}
            backend = import_string(fallback["BACKEND"])
            self.inner = backend(alias=alias, **fallback.get("OPTIONS", {}), **extra)
        self.from_email = config.from_email()

    def open(self):
        return self.inner.open()

    def close(self):
        return self.inner.close()

    def send_messages(self, email_messages):
        if self.from_email != settings.DEFAULT_FROM_EMAIL:
            for message in email_messages:
                if message.from_email == settings.DEFAULT_FROM_EMAIL:
                    message.from_email = self.from_email
        return self.inner.send_messages(email_messages)
