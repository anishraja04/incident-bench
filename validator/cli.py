"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from validator.case import discover
from validator.validate import validate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="incident-bench")
    sub = parser.add_subparsers(dest="command", required=True)

    check = sub.add_parser("validate", help="check one case, or every case")
    check.add_argument("case", nargs="?", help="path to a case directory")
    check.add_argument("--all", action="store_true", help="check every case under cases/")
    check.add_argument(
        "--no-containers",
        action="store_true",
        help="skip the two Docker runs and do the static checks only",
    )
    check.add_argument("--timeout", type=int, default=600, help="seconds per container run")
    check.add_argument("--cases-root", default="cases", help="where the cases live")

    args = parser.parse_args(argv)

    if args.all:
        targets = discover(Path(args.cases_root))
    elif args.case:
        targets = [Path(args.case)]
    else:
        check.error("give a case directory or --all")

    if not targets:
        print(f"no cases found under {args.cases_root}/")
        return 1

    failed = 0
    for target in targets:
        verdict = validate(
            target, run_containers=not args.no_containers, timeout=args.timeout
        )
        print(verdict.report())
        failed += not verdict.ok

    print(f"\n{len(targets) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
