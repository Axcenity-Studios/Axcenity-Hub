"""Adding an email address to an account that has none verified: `set_address()`.

Only for an account the Toolbox import made (`Profile.must_verify_email`): everyone else
signed up with their address. The Hub keeps every address on one account, and never says
whether an address is taken: for a taken one the answer is the same, and its owner gets
allauth's "account already exists" email instead.
"""

from allauth.account.adapter import get_adapter
from allauth.account.internal.flows.email_verification import (
    send_verification_email_to_address,
)
from allauth.account.models import EmailAddress
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.http import HttpRequest


def address_taken(user, email: str) -> bool:
    """True when another account holds `email`, whatever its case."""
    others = EmailAddress.objects.filter(email__iexact=email).exclude(user=user)
    return others.exists() or (
        get_user_model().objects.filter(email__iexact=email).exclude(pk=user.pk).exists()
    )


def set_address(request: HttpRequest, user, email: str) -> str:
    """Give `user` the unverified address `email`, in place of any unverified ones, and send
    the verification link; returns the address as stored (lower-cased).

    When another account holds it, nothing changes and that account's owner is told someone
    tried to use it; the caller answers exactly as when it worked.
    """
    email = get_adapter().clean_email(email.strip().lower())
    if address_taken(user, email):
        get_adapter().send_account_already_exists_mail(email)
        return email
    try:
        with transaction.atomic():
            EmailAddress.objects.filter(user=user, verified=False).delete()
            address = EmailAddress.objects.create(
                user=user, email=email, primary=True, verified=False
            )
            user.email = email
            user.save(update_fields=["email"])
    except IntegrityError:  # taken between the check and the write
        get_adapter().send_account_already_exists_mail(email)
        return email
    send_verification_email_to_address(request, address)
    return email
