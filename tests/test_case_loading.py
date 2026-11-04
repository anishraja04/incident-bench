"""Tests for the schema checks a contributor hits first.

These run without Docker on purpose. A contributor should find out that their
case.yaml is wrong in a second, not after a three-minute image build.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from validator.case import CaseError, check_dockerfile, discover, load

EXAMPLE = Path(__file__).resolve().parents[1] / "cases" / "locale-date-parsing"


@pytest.fixture
def case_dir(tmp_path: Path) -> Path:
    """A working copy of the example case that a test can break."""
    target = tmp_path / "locale-date-parsing"
    shutil.copytree(EXAMPLE, target)
    return target


def _edit_yaml(case_dir: Path, old: str, new: str) -> None:
    path = case_dir / "case.yaml"
    text = path.read_text(encoding="utf-8")
    assert old in text, f"fixture drifted: {old!r} not in case.yaml"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_the_shipped_example_loads(case_dir: Path):
    case = load(case_dir)
    assert case.id == "locale-date-parsing"
    assert case.category == "data-correctness"
    assert case.languages == ("python",)
    assert case.warnings == ()


def test_id_must_match_the_directory_name(case_dir: Path):
    _edit_yaml(case_dir, "id: locale-date-parsing", "id: something-else")
    with pytest.raises(CaseError, match="directory"):
        load(case_dir)


def test_unknown_category_is_rejected(case_dir: Path):
    _edit_yaml(case_dir, "category: data-correctness", "category: misc")
    with pytest.raises(CaseError, match="category"):
        load(case_dir)


def test_unknown_difficulty_is_rejected(case_dir: Path):
    _edit_yaml(case_dir, "difficulty: medium", "difficulty: brutal")
    with pytest.raises(CaseError, match="difficulty"):
        load(case_dir)


def test_missing_author_is_rejected(case_dir: Path):
    _edit_yaml(case_dir, "  github: anishraja04", "  name: anonymous")
    with pytest.raises(CaseError, match="author.github"):
        load(case_dir)


@pytest.mark.parametrize("missing", ["case.yaml", "Dockerfile", "solution.patch"])
def test_missing_required_file_is_rejected(case_dir: Path, missing: str):
    (case_dir / missing).unlink()
    with pytest.raises(CaseError, match=missing):
        load(case_dir)


@pytest.mark.parametrize("missing", ["repo", "tests"])
def test_missing_required_directory_is_rejected(case_dir: Path, missing: str):
    shutil.rmtree(case_dir / missing)
    with pytest.raises(CaseError, match=missing):
        load(case_dir)


def test_empty_tests_directory_is_rejected(case_dir: Path):
    for child in (case_dir / "tests").iterdir():
        child.unlink()
    with pytest.raises(CaseError, match="empty"):
        load(case_dir)


def test_malformed_yaml_names_the_file(case_dir: Path):
    (case_dir / "case.yaml").write_text("id: [unclosed\n", encoding="utf-8")
    with pytest.raises(CaseError, match="case.yaml"):
        load(case_dir)


def test_a_short_symptom_warns_but_does_not_block(case_dir: Path):
    path = case_dir / "case.yaml"
    text = path.read_text(encoding="utf-8")
    start = text.index("symptom: |")
    end = text.index("verify:")
    path.write_text(text[:start] + "symptom: totals are wrong\n\n" + text[end:], encoding="utf-8")

    case = load(case_dir)
    assert any("symptom" in w for w in case.warnings)


class TestDockerfilePinning:
    """A floating tag makes a case reproducible today and flaky in six months."""

    def test_patch_version_counts_as_pinned(self):
        assert check_dockerfile("FROM python:3.12.7-slim") == []

    def test_digest_counts_as_pinned(self):
        digest = "a" * 64
        assert check_dockerfile(f"FROM python@sha256:{digest}") == []

    def test_minor_tag_is_not_pinned(self):
        assert check_dockerfile("FROM python:3.12-slim") == ["python:3.12-slim"]

    def test_bare_image_is_not_pinned(self):
        assert check_dockerfile("FROM ubuntu") == ["ubuntu"]

    def test_scratch_is_allowed(self):
        assert check_dockerfile("FROM scratch") == []

    def test_every_stage_is_checked(self):
        text = "FROM python:3.12.7-slim AS build\nFROM node:20-slim AS web\n"
        assert check_dockerfile(text) == ["node:20-slim"]

    def test_the_example_case_is_pinned(self):
        text = (EXAMPLE / "Dockerfile").read_text(encoding="utf-8")
        assert check_dockerfile(text) == []


def test_unpinned_dockerfile_blocks_the_case(case_dir: Path):
    path = case_dir / "Dockerfile"
    path.write_text(
        path.read_text(encoding="utf-8").replace("python:3.12.7-slim", "python:3-slim"),
        encoding="utf-8",
    )
    with pytest.raises(CaseError, match="not pinned"):
        load(case_dir)


def test_discover_skips_templates_and_dotfiles(tmp_path: Path):
    for name in ("real-case", "_template", ".github"):
        (tmp_path / name).mkdir()
    (tmp_path / "notes.txt").write_text("", encoding="utf-8")

    assert [p.name for p in discover(tmp_path)] == ["real-case"]
