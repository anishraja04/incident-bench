"""Putting the checks together into one verdict per case."""

from __future__ import annotations

from pathlib import Path

from validator import leak
from validator.case import Case, CaseError, load
from validator.runner import DockerUnavailable, Verdict, run_both_ways


def validate(case_dir: Path, *, run_containers: bool = True, timeout: int = 600) -> Verdict:
    """Check one case. Static checks always run; the two container runs are optional.

    ``run_containers=False`` is what a contributor wants while iterating, and
    what the validator's own test suite uses. CI runs with it on.
    """
    case_dir = Path(case_dir)
    try:
        case: Case = load(case_dir)
    except CaseError as exc:
        return Verdict(case_dir.name, False, (str(exc),))

    problems: list[str] = []
    warnings: list[str] = list(case.warnings)

    leaks = leak.scan(case.repo, case.tests)
    problems += [
        f"answer leak: {found}" for found in leaks[:10]
    ]
    if len(leaks) > 10:
        problems.append(f"answer leak: and {len(leaks) - 10} more")

    if not case.patch.read_text(encoding="utf-8").strip():
        problems.append("solution.patch is empty, so the case has no reference fix")

    if run_containers:
        try:
            broken, fixed = run_both_ways(case, timeout=timeout)
        except DockerUnavailable as exc:
            warnings.append(f"container runs skipped: {exc}")
        except RuntimeError as exc:
            problems.append(str(exc))
        else:
            if broken.passed:
                problems.append(
                    "the hidden tests pass against the untouched repo, so they are not "
                    "measuring the bug"
                )
            if not fixed.passed:
                problems.append(
                    "the hidden tests fail with solution.patch applied, so the case is "
                    f"not solvable as written (exit {fixed.exit_code})\n"
                    + _indent(fixed.output)
                )

    return Verdict(case.id, not problems, tuple(problems), tuple(warnings))


def _indent(text: str, limit: int = 2000) -> str:
    body = text.strip()[:limit]
    return "\n".join("         " + line for line in body.splitlines())
