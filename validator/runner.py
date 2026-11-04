"""Running a case both ways: broken, then patched.

The two runs are the whole validation. A case where the broken state already
passes is measuring something other than the bug. A case where the patched state
fails is not solvable, and an agent scoring zero on it tells you nothing about
the agent.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from validator.case import Case


@dataclass(frozen=True)
class RunResult:
    passed: bool
    exit_code: int
    output: str


@dataclass(frozen=True)
class Verdict:
    """What validating one case concluded."""

    case_id: str
    ok: bool
    problems: tuple[str, ...]
    warnings: tuple[str, ...] = ()

    def report(self) -> str:
        mark = "PASS" if self.ok else "FAIL"
        lines = [f"[{mark}] {self.case_id}"]
        lines += [f"       problem: {p}" for p in self.problems]
        lines += [f"       warning: {w}" for w in self.warnings]
        return "\n".join(lines)


class DockerUnavailable(RuntimeError):
    """Docker is not installed or not running."""


def docker_available() -> bool:
    if shutil.which("docker") is None:
        return False
    result = subprocess.run(
        ["docker", "info"], capture_output=True, text=True, timeout=30
    )
    return result.returncode == 0


def _build(case: Case, tag: str, workdir: Path) -> RunResult:
    result = subprocess.run(
        ["docker", "build", "-q", "-t", tag, "-f", str(case.path / "Dockerfile"), str(workdir)],
        capture_output=True,
        text=True,
        timeout=900,
    )
    return RunResult(result.returncode == 0, result.returncode, result.stdout + result.stderr)


def _run_tests(case: Case, tag: str, timeout: int) -> RunResult:
    result = subprocess.run(
        [
            "docker", "run", "--rm",
            # No network during grading. A case that needs the internet is not
            # reproducible, and an agent that can reach the internet is not
            # being measured on the task.
            "--network", "none",
            "-v", f"{case.tests.resolve()}:/grader/tests:ro",
            tag,
            "sh", "-c", case.verify,
        ],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return RunResult(result.returncode == 0, result.returncode, result.stdout + result.stderr)


def _stage(case: Case, apply_patch: bool) -> Path:
    """Copy repo/ to a temp dir, optionally with solution.patch applied."""
    staged = Path(tempfile.mkdtemp(prefix=f"incident-bench-{case.id}-"))
    shutil.copytree(case.repo, staged / "repo")
    for extra in ("requirements.lock",):
        source = case.path / extra
        if source.is_file():
            shutil.copy2(source, staged / extra)

    if apply_patch:
        result = subprocess.run(
            ["git", "apply", "--directory=repo", str(case.patch.resolve())],
            cwd=staged,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            shutil.rmtree(staged, ignore_errors=True)
            raise RuntimeError(f"solution.patch does not apply cleanly: {result.stderr.strip()}")
    return staged


def run_both_ways(case: Case, timeout: int = 600) -> tuple[RunResult, RunResult]:
    """Run the hidden tests against the broken repo, then against the patched one."""
    if not docker_available():
        raise DockerUnavailable("docker is not installed or the daemon is not running")

    results = []
    for apply_patch in (False, True):
        staged = _stage(case, apply_patch)
        try:
            tag = f"incident-bench/{case.id}:{'fixed' if apply_patch else 'broken'}"
            build = _build(case, tag, staged)
            if not build.passed:
                results.append(build)
                continue
            results.append(_run_tests(case, tag, timeout))
        finally:
            shutil.rmtree(staged, ignore_errors=True)
    return results[0], results[1]
