"""The record of each Toolbox import (`manage.py import_toolbox`).

An `ImportRun` is one apply of a standalone Toolbox database: its report and how it ended.
Its `ImportedRow`s name every Hub row the run created or matched, so a rollback deletes
exactly what the run made and can prove nothing else goes with it (toolbox_import.rollback).
Dry runs leave no record; a failed apply leaves its run (status "failed", its report) and
no rows.
"""

from django.db import models
from django.utils import timezone


class ImportRun(models.Model):
    """One apply of a Toolbox database into the Hub."""

    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        FAILED = "failed", "Failed"
        ROLLED_BACK = "rolled_back", "Rolled back"

    source = models.CharField(max_length=500, help_text="The Toolbox database's path.")
    source_sha256 = models.CharField(max_length=64, help_text="The file's SHA-256 when read.")
    status = models.CharField(max_length=12, choices=Status.choices)
    started = models.DateTimeField(default=timezone.now)
    finished = models.DateTimeField(null=True, blank=True)
    rolled_back_at = models.DateTimeField(null=True, blank=True)
    # The report as printed (toolbox_import.report.Report.as_dict): never a token's key.
    report = models.JSONField(default=dict)

    class Meta:
        ordering = ["-started", "-pk"]

    def __str__(self) -> str:
        return f"Toolbox import {self.pk} ({self.get_status_display()})"


class ImportedRow(models.Model):
    """One Hub row a run created or matched.

    `model` is the row's model label, many-to-many link tables included
    (`catalog.Asset_tags`). `source_key` is the Toolbox row it came from: its primary key,
    `user:<id>` for an API token (whose Toolbox key is never stored), or blank for a row the
    import made alongside another (a member's profile). A created row's `fingerprint` is
    the hash of its stored values when the run committed: a rollback refuses a row that has
    changed since.
    """

    class Action(models.TextChoices):
        CREATED = "created", "Created"
        MATCHED = "matched", "Matched an existing row"

    run = models.ForeignKey(ImportRun, on_delete=models.CASCADE, related_name="rows")
    model = models.CharField(max_length=100)
    source_key = models.CharField(max_length=100, blank=True)
    hub_pk = models.BigIntegerField()
    action = models.CharField(max_length=8, choices=Action.choices)
    fingerprint = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ["pk"]

    def __str__(self) -> str:
        return f"{self.model} {self.hub_pk} ({self.action})"
