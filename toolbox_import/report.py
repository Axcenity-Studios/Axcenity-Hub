"""What an import found and did, as the command prints it and `ImportRun.report` keeps it.

Nothing in a report is a token's key: `Report.as_dict()` and `Report.lines()` pass every
string through `redact()` with the source's keys, so even an error message that happened to
quote one shows `[token]` instead.
"""

from dataclasses import dataclass, field

REDACTED = "[token]"


def redact(value, secrets: frozenset[str]):
    """`value` (a string, or lists and dicts of them) with every secret replaced."""
    if isinstance(value, str):
        for secret in secrets:
            if secret:
                value = value.replace(secret, REDACTED)
        return value
    if isinstance(value, list):
        return [redact(item, secrets) for item in value]
    if isinstance(value, dict):
        return {key: redact(item, secrets) for key, item in value.items()}
    return value


@dataclass
class Count:
    """One table's rows: in the source, left behind with their account, and in the Hub."""

    table: str
    source: int
    left_behind: int
    imported: int

    @property
    def expected(self) -> int:
        return self.source - self.left_behind

    @property
    def matches(self) -> bool:
        return self.imported == self.expected


@dataclass
class Report:
    source: str
    source_sha256: str = ""
    dry_run: bool = True
    status: str = ""  # "dry run", "applied", "failed"
    run_id: int | None = None
    accounts: list[dict] = field(default_factory=list)
    collisions: list[str] = field(default_factory=list)
    mismatches: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    counts: list[Count] = field(default_factory=list)
    error: str = ""
    secrets: frozenset[str] = field(default=frozenset(), repr=False)

    @property
    def ok(self) -> bool:
        """True when nothing stands in the way of applying: no collision, no mismatch, no
        error."""
        return not (self.collisions or self.mismatches or self.error)

    def as_dict(self) -> dict:
        return redact(
            {
                "source": self.source,
                "source_sha256": self.source_sha256,
                "dry_run": self.dry_run,
                "status": self.status,
                "accounts": self.accounts,
                "collisions": self.collisions,
                "mismatches": self.mismatches,
                "notes": self.notes,
                "counts": [
                    {
                        "table": count.table,
                        "source": count.source,
                        "left_behind": count.left_behind,
                        "expected": count.expected,
                        "imported": count.imported,
                    }
                    for count in self.counts
                ],
                "error": self.error,
            },
            self.secrets,
        )

    def lines(self) -> list[str]:
        """The report as the command prints it."""
        out = [f"Toolbox import from {self.source}", f"Status: {self.status}"]
        if self.run_id:
            out.append(f"Run: {self.run_id}")
        if self.accounts:
            out.append("")
            out.append("Accounts:")
            for account in self.accounts:
                target = f" -> {account['hub']}" if account.get("hub") else ""
                reason = f" ({account['reason']})" if account.get("reason") else ""
                out.append(f"  {account['toolbox']}: {account['outcome']}{target}{reason}")
        if self.counts:
            out.append("")
            out.append("Rows (source, left behind, expected, in the Hub):")
            for count in self.counts:
                flag = "" if count.matches else "  MISMATCH"
                out.append(
                    f"  {count.table}: {count.source}, {count.left_behind}, "
                    f"{count.expected}, {count.imported}{flag}"
                )
        for title, items in (
            ("Collisions (resolve with --rename or --skip)", self.collisions),
            ("Mismatches", self.mismatches),
            ("Notes", self.notes),
        ):
            if items:
                out.append("")
                out.append(f"{title}:")
                out.extend(f"  - {item}" for item in items)
        if self.error:
            out.append("")
            out.append(f"Error: {self.error}")
        return redact(out, self.secrets)
