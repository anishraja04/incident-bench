"""The behaviour a user would observe, not how the fix is written."""

import sys
from pathlib import Path

sys.path.insert(0, "/app")

from importer import monthly_totals  # noqa: E402

DATA = Path(__file__).parent / "data_march.csv"


def test_march_totals_match_the_customer_records():
    totals = monthly_totals(DATA, month=3, year=2026)
    assert totals["ACME"] == 48250.00
    assert totals["Northwind"] == 8325.25


def test_a_row_outside_the_month_is_not_counted():
    totals = monthly_totals(DATA, month=4, year=2026)
    assert totals == {"ACME": 9100.00}


def test_totals_do_not_depend_on_which_file_declared_the_format():
    march = monthly_totals(DATA, month=3, year=2026)
    may = monthly_totals(DATA, month=5, year=2026)
    assert march["Northwind"] == 8325.25
    assert may == {"Northwind": 4000.00}
