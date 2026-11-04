"""Import a customer ledger CSV and report monthly totals.

Input files start with a header comment declaring how their dates are written,
because the two exports we ingest disagree:

    # date-format: DD/MM/YYYY
    customer,date,amount
    ACME,03/04/2026,1250.00
"""

from __future__ import annotations

import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

DEFAULT_FORMAT = "%m/%d/%Y"


def read_declared_format(path: Path) -> str | None:
    """Return the date format the file declares, if it declares one."""
    with open(path, encoding="utf-8") as handle:
        first = handle.readline().strip()
    if not first.startswith("#"):
        return None
    _, _, value = first.partition("date-format:")
    value = value.strip()
    if not value:
        return None
    return value.replace("DD", "%d").replace("MM", "%m").replace("YYYY", "%Y")


def parse_date(text: str) -> datetime:
    """Parse a date, trying the formats our exports are known to use."""
    text = text.strip()
    for fmt in (DEFAULT_FORMAT, "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError(f"unrecognised date: {text!r}")


def monthly_totals(path: str | Path, month: int, year: int) -> dict[str, float]:
    """Total amount per customer for one month."""
    path = Path(path)
    totals: dict[str, float] = defaultdict(float)
    with open(path, encoding="utf-8") as handle:
        rows = csv.DictReader(line for line in handle if not line.startswith("#"))
        for row in rows:
            when = parse_date(row["date"])
            if when.month == month and when.year == year:
                totals[row["customer"]] += float(row["amount"])
    return dict(totals)
