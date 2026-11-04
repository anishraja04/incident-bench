# Case format

Every case is a directory under `cases/`. The directory name is the case id: lowercase, hyphens,
no spaces.

```
cases/<case-id>/
  case.yaml        required
  Dockerfile       required
  repo/            required, what the agent sees
  tests/           required, hidden from the agent
  solution.patch   required, the reference fix
  notes.md         optional, for the reviewer only
```

## case.yaml

```yaml
id: locale-date-parsing
title: Monthly totals differ between machines
category: data-correctness        # see the list below
difficulty: medium                # easy | medium | hard
languages: [python]

# What the agent is shown. Write it the way a user would report it.
symptom: |
  Our March figures do not match what the customer has in their own records.
  Every row imports without an error, so I am not sure where to start.

# Which command the grader runs. Must exercise the public interface.
verify: pytest -q /grader/tests

# The one thing that must be true after a correct fix, in plain words.
# Reviewers read this to judge whether the test measures the right thing.
expected_behaviour: |
  Totals are identical regardless of the machine's locale, and ambiguous
  dates are interpreted consistently.

author:
  github: your-username
licence: MIT
```

### Categories

| Category | Means |
| --- | --- |
| `data-correctness` | Wrong output, no crash. The hardest kind to catch. |
| `platform` | Works on one OS, filesystem or locale and not another. |
| `concurrency` | Races, deadlocks, ordering. |
| `resource` | Leaks, unbounded growth, exhaustion under load. |
| `integration` | Correct in isolation, wrong when two parts meet. |
| `error-handling` | The failure path is the broken one. |

## Dockerfile

Pin everything. The image must build without network access at run time.

```dockerfile
FROM python:3.12.7-slim

WORKDIR /app
COPY repo/ /app/
COPY requirements.lock /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.lock
```

Floating versions are rejected. `python:3.12-slim` drifts; `python:3.12.7-slim` does not.

## repo/

What the agent receives. Rules:

- No expected outputs, golden files or fixtures that contain the answer.
- No file named anything like `TODO`, `FIXME` or `known-issues` that points at the bug.
- No test that already covers the broken behaviour.
- It should look like a real small project: a README, a sensible layout, plausible history.

The validator greps `repo/` for the strings in `tests/` and fails the case if the expected
values appear in both. That catches the most common leak without anyone having to notice it.

## tests/

Mounted at `/grader/tests` and run by the `verify` command. Never visible to the agent.

Write tests that would pass on any correct implementation:

```python
# Good: drives the public interface, asserts on the result
def test_totals_are_locale_independent(run_import):
    for locale in ("en_US.UTF-8", "en_GB.UTF-8"):
        assert run_import("march.csv", locale=locale)["ACME"] == 48250
```

```python
# Bad: asserts on how the fix was written
def test_uses_iso_parser():
    assert "dateutil.parser.isoparse" in Path("importer.py").read_text()
```

Test names must not describe the cause. `test_locale_date_parsing` gives the answer away if the
agent can see the command line. Name it after the symptom instead.

## solution.patch

A unified diff against `repo/`, applied with `git apply`. The smallest change that makes the
tests pass. If your patch touches six files, the case is probably two cases.

## Validation

CI runs this on every pull request, and you can run it yourself:

```bash
incident-bench validate cases/<case-id>
```

It checks, in order:

1. `case.yaml` parses and has every required field.
2. The Docker image builds and pins its versions.
3. Tests fail against untouched `repo/`.
4. `solution.patch` applies cleanly.
5. Tests pass with the patch applied.
6. No expected value from `tests/` appears anywhere in `repo/`.

A case must pass all six. There are no warnings, only pass and fail.
