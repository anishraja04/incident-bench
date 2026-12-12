# incident-bench

A community benchmark of **reproducible bug-fix incidents** for evaluating long-horizon and
frontier AI coding agents.

Every case is one real bug, frozen in a container, with a test that fails before the fix and
passes after it. An agent is given the broken repository and the symptom a user reported. It is
not given the failing test, the file to change, or the approach.

The benchmark exists because most agent evaluations grade the wrong thing. A test that greps the
diff for a function name passes a broken fix with the right shape and fails a correct fix with
different naming. Every case here is graded through the program's own public interface, on the
behaviour a user would observe.

## What a case looks like

```
cases/locale-date-parsing/
  case.yaml          metadata: the symptom, the category, who wrote it
  Dockerfile         pinned image, no network at run time
  repo/              the broken project, exactly as the agent receives it
  tests/             hidden from the agent, run by the grader
  solution.patch     the reference fix, proving the case is solvable
```

The agent sees `repo/` and the symptom in `case.yaml`. It never sees `tests/` or
`solution.patch`.

## Why cases are graded both ways

Every case is validated twice before it is accepted:

- **Broken state must fail.** Run the tests against untouched `repo/`. If they pass, the test is
  not measuring the bug.
- **Reference must pass.** Apply `solution.patch` and run again. If it fails, the case is not
  solvable and any agent scoring zero tells you nothing.

A case that does not satisfy both is rejected by CI, not by a reviewer's patience.

## Running it

```bash
pip install -e ".[dev]"

incident-bench validate cases/locale-date-parsing   # check one case
incident-bench validate --all                       # check every case
pytest -q                                           # the validator's own tests
```

## Contributing

**The whole point of this project is that other people add cases.** One good case is a complete,
welcome contribution. See [CONTRIBUTING.md](CONTRIBUTING.md) for the walkthrough, and
[cases/SPEC.md](cases/SPEC.md) for the exact format.

Bugs worth submitting are the ones where the obvious fix is wrong. A bug that any competent
developer fixes in thirty seconds measures nothing. The best cases in here are the ones where a
plausible fix passes review and still does not work.

## Licence

MIT.
