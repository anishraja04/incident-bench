"""Loading and schema-checking a case directory.

Kept separate from the Docker runner so the whole of this module can be tested
without a container. Most contributor mistakes are caught here, in milliseconds,
rather than after a three-minute image build.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

CATEGORIES = frozenset(
    {
        "data-correctness",
        "platform",
        "concurrency",
        "resource",
        "integration",
        "error-handling",
    }
)

DIFFICULTIES = frozenset({"easy", "medium", "hard"})

REQUIRED_FILES = ("case.yaml", "Dockerfile", "solution.patch")
REQUIRED_DIRS = ("repo", "tests")

# A FROM line that names a tag without a patch component: python:3.12-slim drifts
# under us, python:3.12.7-slim does not. Digests (@sha256:...) are always fine.
_FROM = re.compile(r"^\s*FROM\s+(?P<image>\S+)", re.MULTILINE | re.IGNORECASE)
_PINNED = re.compile(r"@sha256:[0-9a-f]{64}$|:\d+\.\d+\.\d+")


class CaseError(Exception):
    """A case is malformed. The message is shown to the contributor verbatim."""


@dataclass(frozen=True)
class Case:
    """One validated case directory."""

    path: Path
    id: str
    title: str
    category: str
    difficulty: str
    languages: tuple[str, ...]
    symptom: str
    verify: str
    expected_behaviour: str
    author: str
    licence: str = "MIT"
    warnings: tuple[str, ...] = field(default_factory=tuple)

    @property
    def repo(self) -> Path:
        return self.path / "repo"

    @property
    def tests(self) -> Path:
        return self.path / "tests"

    @property
    def patch(self) -> Path:
        return self.path / "solution.patch"


def _require(data: dict, key: str, where: str) -> object:
    if key not in data or data[key] in (None, "", [], {}):
        raise CaseError(f"{where}: missing required field '{key}'")
    return data[key]


def check_dockerfile(text: str) -> list[str]:
    """Return the unpinned base images in a Dockerfile.

    Reported rather than raised, because a contributor who pins by digest and a
    contributor who forgot entirely both need to see which line is the problem.
    """
    unpinned = []
    for match in _FROM.finditer(text):
        image = match.group("image")
        if image.lower() == "scratch" or _PINNED.search(image):
            continue
        unpinned.append(image)
    return unpinned


def load(case_dir: Path) -> Case:
    """Read and schema-check one case directory.

    Raises CaseError on anything that makes the case unusable. Problems that are
    worth telling the contributor about but do not block are returned on
    ``Case.warnings``.
    """
    case_dir = Path(case_dir)
    if not case_dir.is_dir():
        raise CaseError(f"{case_dir}: not a directory")

    for name in REQUIRED_FILES:
        if not (case_dir / name).is_file():
            raise CaseError(f"{case_dir.name}: missing required file '{name}'")
    for name in REQUIRED_DIRS:
        if not (case_dir / name).is_dir():
            raise CaseError(f"{case_dir.name}: missing required directory '{name}/'")

    raw = (case_dir / "case.yaml").read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        raise CaseError(f"{case_dir.name}/case.yaml: not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise CaseError(f"{case_dir.name}/case.yaml: expected a mapping at the top level")

    where = f"{case_dir.name}/case.yaml"
    case_id = str(_require(data, "id", where))
    if case_id != case_dir.name:
        raise CaseError(
            f"{where}: id is '{case_id}' but the directory is '{case_dir.name}'. "
            "They must match, because the id is how the case is referenced."
        )

    category = str(_require(data, "category", where))
    if category not in CATEGORIES:
        raise CaseError(
            f"{where}: category '{category}' is not one of {sorted(CATEGORIES)}"
        )

    difficulty = str(_require(data, "difficulty", where))
    if difficulty not in DIFFICULTIES:
        raise CaseError(
            f"{where}: difficulty '{difficulty}' is not one of {sorted(DIFFICULTIES)}"
        )

    author = data.get("author") or {}
    if not isinstance(author, dict) or not author.get("github"):
        raise CaseError(f"{where}: author.github is required")

    languages = _require(data, "languages", where)
    if isinstance(languages, str):
        languages = [languages]

    warnings: list[str] = []

    unpinned = check_dockerfile((case_dir / "Dockerfile").read_text(encoding="utf-8"))
    if unpinned:
        raise CaseError(
            f"{case_dir.name}/Dockerfile: base image(s) not pinned to an exact version: "
            + ", ".join(unpinned)
            + ". Use python:3.12.7-slim or a @sha256 digest, not python:3.12-slim."
        )

    if not any(case_dir.joinpath("tests").iterdir()):
        raise CaseError(f"{case_dir.name}/tests/: is empty")

    symptom = str(_require(data, "symptom", where)).strip()
    if len(symptom.split()) < 8:
        warnings.append(
            "symptom is very short. The agent sees only this, so it should read like "
            "a real report rather than a label."
        )

    return Case(
        path=case_dir,
        id=case_id,
        title=str(_require(data, "title", where)),
        category=category,
        difficulty=difficulty,
        languages=tuple(str(x) for x in languages),
        symptom=symptom,
        verify=str(_require(data, "verify", where)),
        expected_behaviour=str(_require(data, "expected_behaviour", where)).strip(),
        author=str(author["github"]),
        licence=str(data.get("licence", "MIT")),
        warnings=tuple(warnings),
    )


def discover(cases_root: Path) -> list[Path]:
    """Every case directory under cases_root, skipping _template and dotfiles."""
    return sorted(
        p
        for p in Path(cases_root).iterdir()
        if p.is_dir() and not p.name.startswith((".", "_"))
    )
