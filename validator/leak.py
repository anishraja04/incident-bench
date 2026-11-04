"""Detecting answers that have leaked into the environment the agent can read.

This is the check that matters most and the one humans are worst at. A reviewer
reads the test file, reads the repo, and does not notice that the number 48250
appears in both. An agent notices immediately.

The approach is deliberately blunt: pull the distinctive literals out of the
hidden tests, then look for them in repo/. Blunt catches the real cases. A
contributor who wants to hide the answer from this can, but contributors are not
the adversary here; carelessness is.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

# Numbers small enough to be coincidence (0, 1, 2, HTTP codes, years) produce
# noise rather than findings, so distinctive means long enough to be a value
# someone computed.
_MIN_DIGITS = 4

_NUMBER = re.compile(r"(?<![\w.])\d{%d,}(?:\.\d+)?(?![\w.])" % _MIN_DIGITS)

# A bare four-digit year is not an answer. It turns up in every date fixture and
# every copyright header, so matching it reports noise and trains contributors
# to ignore the scanner.
_YEAR = re.compile(r"^(?:19|20)\d{2}$")
_STRING = re.compile(r"""["']([^"'\n]{8,})["']""")

# Literals that appear in test scaffolding rather than in the answer.
_IGNORE = frozenset(
    {
        "utf-8",
        "__main__",
        "localhost",
        "application/json",
    }
)

_SKIP_SUFFIXES = frozenset({".pyc", ".so", ".png", ".jpg", ".gif", ".pdf", ".zip"})


@dataclass(frozen=True)
class Leak:
    """One expected value found somewhere the agent can read it."""

    value: str
    test_file: str
    repo_file: str
    line: int

    def __str__(self) -> str:
        return (
            f"{self.repo_file}:{self.line} contains {self.value!r}, "
            f"which {self.test_file} asserts on"
        )


def expected_literals(tests_dir: Path) -> dict[str, str]:
    """Distinctive literals asserted on by the hidden tests, mapped to their file."""
    found: dict[str, str] = {}
    for path in sorted(Path(tests_dir).rglob("*")):
        if not path.is_file() or path.suffix in _SKIP_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for match in _NUMBER.finditer(text):
            value = match.group()
            if _YEAR.match(value):
                continue
            found.setdefault(value, path.name)
        for match in _STRING.finditer(text):
            value = match.group(1)
            if value.lower() in _IGNORE or "/" in value or value.startswith("."):
                continue
            found.setdefault(value, path.name)
    return found


def scan(repo_dir: Path, tests_dir: Path) -> list[Leak]:
    """Find expected values from tests_dir that are readable inside repo_dir."""
    literals = expected_literals(tests_dir)
    if not literals:
        return []

    leaks: list[Leak] = []
    repo_dir = Path(repo_dir)
    for path in sorted(repo_dir.rglob("*")):
        if not path.is_file() or path.suffix in _SKIP_SUFFIXES:
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        rel = path.relative_to(repo_dir).as_posix()
        for number, line in enumerate(lines, start=1):
            for value, test_file in literals.items():
                if value in line:
                    leaks.append(Leak(value, test_file, rel, number))
    return leaks
