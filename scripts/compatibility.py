#!/usr/bin/env python
"""Compatibility matrix runner using uv isolated environments.

For each (Python × Django) pair:
    uv run --isolated --python X.Y --with "Django~=Z.0" --with . pytest -q

`uv` fetches the interpreter if missing and creates a disposable env,
so the developer's .venv is never touched.

Usage:
    python scripts/compatibility.py
    python scripts/compatibility.py --list
    python scripts/compatibility.py --python 3.12 --django 5.2
    python scripts/compatibility.py --json report.json
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PYTHONS = ["3.10", "3.11", "3.12", "3.13"]
DJANGOS = ["4.2", "5.0", "5.1", "5.2"]

DJANGO_PYTHON_EXCLUDE = {
    "5.0": {"3.10", "3.13"},
    "5.1": {"3.10", "3.13"},
    "5.2": {"3.10", "3.13"},
}


@dataclass
class Result:
    python: str
    django: str
    status: str  # "PASS" | "FAIL" | "SKIP"
    duration: float = 0.0
    message: str = ""


def pair_supported(py: str, dj: str) -> bool:
    return py not in DJANGO_PYTHON_EXCLUDE.get(dj, set())


def run_case(py: str, dj: str) -> Result:
    start = time.monotonic()
    result = Result(python=py, django=dj, status="FAIL")

    # uv will download the interpreter if not already installed.
    cmd = [
        "uv",
        "run",
        "--isolated",
        "--python",
        py,
        "--with",
        f"Django~={dj}.0",
        "--with",
        f"{ROOT}[dev]",
        "pytest",
        "-q",
        "tests/unit",
    ]

    print(f"  $ {' '.join(cmd)}")
    try:
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if proc.returncode == 0:
            result.status = "PASS"
        else:
            tail = (proc.stdout + proc.stderr).strip().splitlines()
            result.message = tail[-1] if tail else ""
    except FileNotFoundError:
        result.message = "uv not found on PATH"
    except Exception as exc:
        result.message = str(exc)
    finally:
        result.duration = time.monotonic() - start

    return result


def render_matrix(results: list[Result]) -> None:
    print("\nCompatibility matrix")
    print("=" * 60)
    versions = sorted({r.python for r in results})
    djangos = sorted({r.django for r in results})

    header = f"{'Django':<10}" + "".join(f"  py{v:<6}" for v in versions)
    print(header)
    print("-" * len(header))
    for dj in djangos:
        row = f"{dj:<10}"
        for py in versions:
            cell = next((r for r in results if r.python == py and r.django == dj), None)
            if cell is None:
                row += "  " + "-" + " " * 7
            else:
                symbol = {"PASS": "✓", "FAIL": "✗", "SKIP": "·"}.get(cell.status, "?")
                row += f"  {symbol:<8}"
        print(row)
    print("\nLegend: ✓ pass  ✗ fail  · skip  - not tested")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--python", action="append", help="Filter by Python version")
    parser.add_argument("--django", action="append", help="Filter by Django version")
    parser.add_argument("--list", action="store_true", help="List planned cases only")
    parser.add_argument("--json", type=Path, help="Write JSON report")
    args = parser.parse_args()

    pythons = args.python or PYTHONS
    djangos = args.django or DJANGOS

    results: list[Result] = []
    for py in pythons:
        for dj in djangos:
            if not pair_supported(py, dj):
                results.append(
                    Result(python=py, django=dj, status="SKIP", message="unsupported pair")
                )
            else:
                results.append(Result(python=py, django=dj, status="PENDING"))

    pending = [r for r in results if r.status == "PENDING"]

    if args.list:
        print("Planned cases:")
        for r in results:
            print(f"  py{r.python:<4} × Django {r.django:<4}  {r.status}")
        return 0

    print(f"Cases: {len(pending)} pending, {len(results) - len(pending)} skipped\n")

    final: list[Result] = []
    for r in results:
        if r.status != "PENDING":
            final.append(r)
            continue
        print(f"→ py{r.python} × Django {r.django}")
        outcome = run_case(r.python, r.django)
        extra = f" — {outcome.message}" if outcome.message else ""
        print(f"  {outcome.status} ({outcome.duration:.1f}s){extra}\n")
        final.append(outcome)

    results = final
    render_matrix(results)

    if args.json:
        args.json.write_text(
            json.dumps([asdict(r) for r in results], indent=2) + "\n", encoding="utf-8"
        )
        print(f"\nReport written to {args.json}")

    return 1 if any(r.status == "FAIL" for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
