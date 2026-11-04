"""Tests for the answer-leak scanner.

The scanner is the single most valuable check in the project, because it catches
the mistake a human reviewer reliably misses: an expected value sitting in both
the hidden test and the visible repo.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from validator import leak

EXAMPLE = Path(__file__).resolve().parents[1] / "cases" / "locale-date-parsing"


@pytest.fixture
def case(tmp_path: Path):
    """An empty repo/ and tests/ pair a test can fill in."""
    (tmp_path / "repo").mkdir()
    (tmp_path / "tests").mkdir()

    def write(where: str, name: str, body: str) -> None:
        (tmp_path / where / name).write_text(body, encoding="utf-8")

    return tmp_path, write


def test_a_shared_expected_number_is_a_leak(case):
    root, write = case
    write("tests", "test_totals.py", "def test_x(): assert total() == 48250.00\n")
    write("repo", "fixtures.py", "SAMPLE_TOTAL = 48250.00\n")

    leaks = leak.scan(root / "repo", root / "tests")

    assert len(leaks) == 1
    assert leaks[0].value == "48250.00"
    assert leaks[0].repo_file == "fixtures.py"
    assert leaks[0].line == 1


def test_a_shared_expected_string_is_a_leak(case):
    root, write = case
    write("tests", "test_msg.py", 'assert render() == "Quarterly settlement complete"\n')
    write("repo", "templates.py", 'BANNER = "Quarterly settlement complete"\n')

    assert [found.value for found in leak.scan(root / "repo", root / "tests")] == [
        "Quarterly settlement complete"
    ]


def test_small_numbers_are_not_reported(case):
    """0, 1, 200 and the like are everywhere and mean nothing."""
    root, write = case
    write("tests", "test_x.py", "assert status == 200\nassert len(rows) == 3\n")
    write("repo", "server.py", "STATUS_OK = 200\nRETRIES = 3\n")

    assert leak.scan(root / "repo", root / "tests") == []


def test_short_strings_are_not_reported(case):
    root, write = case
    write("tests", "test_x.py", 'assert mode == "fast"\n')
    write("repo", "config.py", 'MODE = "fast"\n')

    assert leak.scan(root / "repo", root / "tests") == []


def test_paths_and_encodings_are_ignored(case):
    root, write = case
    write("tests", "test_x.py", 'open(p, encoding="utf-8")\nPath("data/input.csv")\n')
    write("repo", "io.py", 'open(p, encoding="utf-8")\nPath("data/input.csv")\n')

    assert leak.scan(root / "repo", root / "tests") == []


def test_the_same_value_in_two_places_is_reported_twice(case):
    root, write = case
    write("tests", "test_x.py", "assert total == 123456\n")
    write("repo", "a.py", "X = 123456\n")
    write("repo", "b.py", "Y = 123456\n")

    assert {found.repo_file for found in leak.scan(root / "repo", root / "tests")} == {
        "a.py",
        "b.py",
    }


def test_binary_files_do_not_crash_the_scan(case):
    root, write = case
    write("tests", "test_x.py", "assert total == 987654\n")
    (root / "repo" / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe")

    assert leak.scan(root / "repo", root / "tests") == []


def test_no_tests_means_nothing_to_leak(case):
    root, write = case
    write("repo", "a.py", "X = 48250.00\n")

    assert leak.scan(root / "repo", root / "tests") == []


def test_the_shipped_example_has_no_leak():
    """If this ever fails, the example case is teaching the wrong lesson."""
    assert leak.scan(EXAMPLE / "repo", EXAMPLE / "tests") == []


def test_a_leak_reads_as_a_sentence(case):
    root, write = case
    write("tests", "test_totals.py", "assert total == 48250.00\n")
    write("repo", "seed.py", "TOTAL = 48250.00\n")

    message = str(leak.scan(root / "repo", root / "tests")[0])

    assert "seed.py:1" in message
    assert "test_totals.py" in message
