"""End to end over the static checks, with the two container runs switched off.

Docker is not available in every contributor's environment and is far too slow
for a unit suite, so these tests exercise everything up to the point where a
container would start. The container runs themselves are covered by CI running
the real thing against the shipped case.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from validator.cli import main
from validator.validate import validate

EXAMPLE = Path(__file__).resolve().parents[1] / "cases" / "locale-date-parsing"


@pytest.fixture
def cases_root(tmp_path: Path) -> Path:
    root = tmp_path / "cases"
    root.mkdir()
    shutil.copytree(EXAMPLE, root / "locale-date-parsing")
    return root


def test_the_shipped_case_passes_the_static_checks(cases_root: Path):
    verdict = validate(cases_root / "locale-date-parsing", run_containers=False)

    assert verdict.ok, verdict.report()
    assert verdict.problems == ()


def test_a_leaked_answer_fails_the_case(cases_root: Path):
    case = cases_root / "locale-date-parsing"
    (case / "repo" / "expected.py").write_text("MARCH_TOTAL = 48250.00\n", encoding="utf-8")

    verdict = validate(case, run_containers=False)

    assert not verdict.ok
    assert any("answer leak" in p for p in verdict.problems)
    assert any("expected.py" in p for p in verdict.problems)


def test_an_empty_patch_fails_the_case(cases_root: Path):
    case = cases_root / "locale-date-parsing"
    (case / "solution.patch").write_text("\n", encoding="utf-8")

    verdict = validate(case, run_containers=False)

    assert not verdict.ok
    assert any("no reference fix" in p for p in verdict.problems)


def test_a_broken_case_yaml_fails_without_crashing(cases_root: Path):
    case = cases_root / "locale-date-parsing"
    (case / "case.yaml").write_text("not: [a, valid, case\n", encoding="utf-8")

    verdict = validate(case, run_containers=False)

    assert not verdict.ok
    assert len(verdict.problems) == 1


def test_a_missing_directory_fails_without_crashing(tmp_path: Path):
    verdict = validate(tmp_path / "nope", run_containers=False)

    assert not verdict.ok


def test_the_report_names_the_case_and_every_problem(cases_root: Path):
    case = cases_root / "locale-date-parsing"
    (case / "repo" / "oops.py").write_text("TOTAL = 48250.00\n", encoding="utf-8")

    report = validate(case, run_containers=False).report()

    assert report.startswith("[FAIL] locale-date-parsing")
    assert "oops.py" in report


class TestCli:
    def test_validating_one_case_exits_zero(self, cases_root: Path, capsys):
        code = main(["validate", str(cases_root / "locale-date-parsing"), "--no-containers"])

        assert code == 0
        assert "1 passed, 0 failed" in capsys.readouterr().out

    def test_validating_all_cases_exits_zero(self, cases_root: Path, capsys):
        code = main(["validate", "--all", "--no-containers", "--cases-root", str(cases_root)])

        assert code == 0
        assert "[PASS] locale-date-parsing" in capsys.readouterr().out

    def test_a_failing_case_exits_nonzero(self, cases_root: Path, capsys):
        (cases_root / "locale-date-parsing" / "repo" / "leak.py").write_text(
            "TOTAL = 48250.00\n", encoding="utf-8"
        )

        code = main(["validate", "--all", "--no-containers", "--cases-root", str(cases_root)])

        assert code == 1
        assert "0 passed, 1 failed" in capsys.readouterr().out

    def test_an_empty_cases_directory_exits_nonzero(self, tmp_path: Path, capsys):
        (tmp_path / "cases").mkdir()

        code = main(["validate", "--all", "--cases-root", str(tmp_path / "cases")])

        assert code == 1
        assert "no cases found" in capsys.readouterr().out
