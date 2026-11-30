"""Undoing an applied import: `rollback(run_id)`.

A rollback deletes exactly the rows its run created, and only when it can prove nothing else
goes with them. Inside one transaction it:

1. checks every created row is still there and unchanged since the run committed (its
   fingerprint): a member who has signed in, edited a pack or verified an address has
   started using the Hub, and their account is no longer the run's to delete;
2. works out the full cascade of deleting them, by deleting them in a savepoint that's
   always rolled back (importer.cascade): every row it reaches must be one the run created,
   it may change no other row (SET_NULL), and nothing may PROTECT or RESTRICT it;
3. deletes them the same way for real, then checks none is left.

Any problem refuses the whole rollback, the transaction rolls back and the database is
exactly as it was. Rows the run matched (an existing asset, a merged account) are never
touched.
"""

from django.apps import apps
from django.db import transaction
from django.utils import timezone

from .importer import cascade, fingerprint, label, staged_delete
from .models import ImportedRow, ImportRun


class RollbackRefused(Exception):
    """The rollback can't prove it's safe. `problems` says why, one line each."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


def rollback(run_id: int) -> int:
    """Delete every row run `run_id` created and mark it rolled back; returns how many rows
    were deleted. Raises RollbackRefused, changing nothing, when that isn't provably safe."""
    with transaction.atomic():
        run = ImportRun.objects.select_for_update().filter(pk=run_id).first()
        if run is None:
            raise RollbackRefused([f"There's no import run {run_id}."])
        if run.status != ImportRun.Status.APPLIED:
            raise RollbackRefused(
                [f"Run {run_id} is {run.get_status_display().lower()}, not applied."]
            )
        records = list(run.rows.filter(action=ImportedRow.Action.CREATED))
        targets, problems = [], []
        for record in records:
            model = apps.get_model(record.model)
            current = fingerprint(model, record.hub_pk)
            if current != record.fingerprint:
                exists = model._base_manager.filter(pk=record.hub_pk).exists()
                problems.append(
                    f"{record.model} {record.hub_pk} has "
                    f"{'changed' if exists else 'been deleted'} since the import."
                )
            targets.append((model, record.hub_pk))

        made = {(record.model, record.hub_pk) for record in records}
        reach = cascade(targets)
        problems += [
            f"Deleting would also delete {label(model)} {pk}, which the import didn't create."
            for model, pk in reach.rows
            if (label(model), pk) not in made
        ]
        problems += [
            f"Deleting would change {label(model)} {pk}, which the import didn't create."
            for model, pk in reach.updated
            if (label(model), pk) not in made
        ]
        problems += [
            f"{label(model)} {pk} protects a row the import created." for model, pk in reach.blocked
        ]
        if problems:
            raise RollbackRefused(problems)

        done = staged_delete(targets)
        strays = [(m, pk) for m, pk in done.rows + done.updated if (label(m), pk) not in made]
        if strays or done.blocked:  # can't differ from the check above; refuse if it does
            raise RollbackRefused([f"The delete reached {label(m)} {pk}." for m, pk in strays])

        left = [f"{label(m)} {pk}" for m, pk in targets if m._base_manager.filter(pk=pk).exists()]
        if left:
            raise RollbackRefused([f"{row} is still there after the delete." for row in left])
        run.status = ImportRun.Status.ROLLED_BACK
        run.rolled_back_at = timezone.now()
        run.save(update_fields=["status", "rolled_back_at"])
    return len(targets)
