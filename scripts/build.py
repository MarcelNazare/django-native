#!/usr/bin/env python
"""Build wheel + sdist using uv, verify contents, write checksums and a report.

Usage:
    python scripts/build.py
    python scripts/build.py --no-clean
    python scripts/build.py --no-verify
    python scripts/build.py --outdir dist2
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tarfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTDIR = ROOT / "dist"

REQUIRED_WHEEL = [
    "django_native/__init__.py",
    "django_native/cli/app.py",
    "django_native/django_app/management/commands/native.py",
]
REQUIRED_SDIST = ["pyproject.toml", "README.md", "LICENSE", "CHANGELOG.md"]


def run(
    cmd: list[str], *, check: bool = True, capture: bool = False
) -> subprocess.CompletedProcess:
    print(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=ROOT, check=check, capture_output=capture, text=True)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clean(outdir: Path) -> None:
    for path in [ROOT / "build", *ROOT.glob("src/*.egg-info"), *ROOT.glob("*.egg-info")]:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
            print(f"  removed {path.relative_to(ROOT)}")
    if outdir.exists():
        shutil.rmtree(outdir)
        print(f"  removed {outdir.relative_to(ROOT)}")
    for cache in ROOT.rglob("__pycache__"):
        shutil.rmtree(cache, ignore_errors=True)


def build(outdir: Path) -> list[Path]:
    outdir.mkdir(parents=True, exist_ok=True)
    # uv build honours [build-system] in pyproject.toml (hatchling here).
    # It does not require build or hatchling to be pre-installed in the venv.
    run(["uv", "build", "--out-dir", str(outdir)])
    artifacts = sorted(outdir.glob("django_native-*.whl")) + sorted(
        outdir.glob("django_native-*.tar.gz")
    )
    if not artifacts:
        raise SystemExit("error: uv build produced no artifacts")
    return artifacts


def verify_wheel(wheel: Path) -> list[str]:
    problems: list[str] = []
    with zipfile.ZipFile(wheel) as zf:
        names = zf.namelist()
        for required in REQUIRED_WHEEL:
            if not any(n.endswith(required) for n in names):
                problems.append(f"wheel missing {required}")
        if not any(n.endswith("entry_points.txt") for n in names):
            problems.append("wheel missing entry_points.txt")
    return problems


def verify_sdist(sdist: Path) -> list[str]:
    problems: list[str] = []
    with tarfile.open(sdist) as tf:
        names = [m.name.split("/", 1)[-1] for m in tf.getmembers() if m.isfile()]
        for required in REQUIRED_SDIST:
            if not any(n.endswith(required) for n in names):
                problems.append(f"sdist missing {required}")
    return problems


def report(outdir: Path, artifacts: list[Path]) -> Path:
    lines = [
        "Django Native — Build Report",
        "=" * 40,
        f"Timestamp (UTC): {datetime.now(timezone.utc).isoformat()}",
        f"Python:          {sys.version.split()[0]}",
        f"Python exe:      {sys.executable}",
        "",
        "Artifacts:",
    ]
    for art in artifacts:
        lines += [
            f"  {art.name}",
            f"    sha256: {sha256(art)}",
            f"    size:   {art.stat().st_size:,} bytes",
        ]
    report_path = outdir / "BUILD-REPORT.txt"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--outdir", type=Path, default=DEFAULT_OUTDIR)
    parser.add_argument("--no-clean", action="store_true")
    parser.add_argument("--no-verify", action="store_true")
    args = parser.parse_args()

    outdir = args.outdir.resolve()
    print(f"Working dir: {ROOT}\nOutput dir:  {outdir}\n")

    if not args.no_clean:
        print("Cleaning…")
        clean(outdir)

    print("\nBuilding with uv…")
    artifacts = build(outdir)

    if not args.no_verify:
        print("\nVerifying artifact contents…")
        problems: list[str] = []
        for art in artifacts:
            if art.suffix == ".whl":
                problems.extend(verify_wheel(art))
            elif art.name.endswith(".tar.gz"):
                problems.extend(verify_sdist(art))
        if problems:
            print("\nVerification failed:", file=sys.stderr)
            for p in problems:
                print(f"  - {p}", file=sys.stderr)
            return 1
        print("  contents OK")

    print("\nWriting build report…")
    report_path = report(outdir, artifacts)

    print("\nDone.")
    for art in artifacts:
        print(f"  {art.name}")
    print(f"  report: {report_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
