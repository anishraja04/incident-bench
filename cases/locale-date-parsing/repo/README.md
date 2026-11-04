# ledger-import

Reads customer ledger exports and reports monthly totals.

```python
from importer import monthly_totals

monthly_totals("march.csv", month=3, year=2026)
```

Two upstream systems send us exports and they write dates differently, so each
file declares its own format in a header comment.
