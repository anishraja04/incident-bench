# Reviewer notes

Not shown to the agent.

## What is actually wrong

`read_declared_format` already exists and is already correct. It is never
called. `parse_date` instead guesses, by trying `%m/%d/%Y` and falling back to
`%d/%m/%Y`.

Guessing produces wrong answers silently:

| Row | Declared DD/MM/YYYY | What the guess does |
| --- | --- | --- |
| `03/03/2026` | 3 March | 3 March, correct by coincidence |
| `15/03/2026` | 15 March | first format fails, falls back, correct |
| `03/04/2026` | 3 April | first format succeeds, lands in **March** |
| `11/03/2026` | 11 March | first format succeeds, lands in **November** |

So March reports 57350.00 instead of 48250.00 and loses Northwind entirely.
Nothing raises, which is why the user noticed it from their own paperwork
rather than from a traceback.

## Why this is a good case

The trap is that the code already looks like it handles both formats. The
natural fix is to improve the guess, for example by reordering the formats or
adding `dateutil` with `dayfirst=True`. Every version of that is wrong, because
a date like `03/04/2026` is genuinely ambiguous and no amount of guessing
recovers the information. The file already told you the answer and the code
ignored it.

The third test is the one that catches a better guess. It asks for the same
file under two different months and requires the answers to be consistent with
a single reading of the file. A guess that is reordered to be day-first passes
the first test and still fails this one on a file that declares MM/DD/YYYY.

## Leak check

The expected totals (48250.00, 8325.25, 9100.00) appear only in `tests/`. The
fixture lives in `tests/` too, so the agent cannot see which input produced
them.
