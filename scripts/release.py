#!/usr/bin/env python
"""Release automation for Django Native using uv.

Steps:
  1. Verify clean git tree on main/master
  2. Verify version consistency (pyproject, __init__, CHANGELOG)
  3. Run tests (optional)
  4. Build with uv build
  5. Publish with uv publish
  6. Tag and push (production only)

Usage:
    python scripts/release.py --test                 # TestPyPI
    python scripts/release.py --confirm              # PyPI + tag
    python scripts/release.py --dry-run              # everything except publish/tag
    python scripts/release.py --no-tests --confirm   # skip tests
    python scripts/release.py --confirm --ci         # non-interactive (CI)
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:
    import tomli as tomllib  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = ROOT / "pyproject.toml"
INIT_PY = ROOT / "src" / "django_native" / "__init__.py"
CHANGELOG = ROOT / "CHANGELOG.md"
DIST = ROOT / "dist"

VERSION_RE = re.compile(r'^__version__\s*=\s*"([^"]+)"', re.MULTILINE)
TESTPYPI_URL = "https://test.pypi.org/legacy/"


class ReleaseError(RuntimeError):
    pass


def run(cmd: list[str], *, check: bool = True, capture: bool = True) -> subprocess.CompletedProcess:
    print(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=ROOT, check=check, capture_output=capture, text=True)


def git(*args: str, check: bool = True) -> str:
    result = run(["git", *args], check=check)
    return (result.stdout or "").strip()


def check_git_state() -> None:
    dirty = git("status", "--porcelain")
    if dirty:
        raise ReleaseError(f"Working tree is not clean:\n{dirty}")
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    if branch not in ("main", "master"):
        raise ReleaseError(f"Expected branch 'main' or 'master', got '{branch}'")
    print(f"  clean tree on '{branch}'")


def pyproject_version() -> str:
    with PYPROJECT.open("rb") as fh:
        return tomllib.load(fh)["project"]["version"]


def init_version() -> str:
    match = VERSION_RE.search(INIT_PY.read_text(encoding="utf-8"))
    if not match:
        raise ReleaseError(f"Could not find __version__ in {INIT_PY}")
    return match.group(1)


def changelog_has(version: str) -> bool:
    if not CHANGELOG.exists():
        return False
    text = CHANGELOG.read_text(encoding="utf-8")
    return f"## [{version}]" in text or f"## {version}" in text


def check_versions() -> str:
    py = pyproject_version()
    init = init_version()
    if py != init:
        raise ReleaseError(f"Version mismatch: pyproject={py} __init__={init}")
    if not changelog_has(py):
        raise ReleaseError(f"CHANGELOG.md has no entry for version {py}")
    print(f"  version {py} consistent")
    return py


def tag_exists(version: str) -> bool:
    result = run(["git", "rev-parse", "--verify", f"v{version}"], check=False)
    return result.returncode == 0


def tag_matches_head(version: str) -> bool:
    tag = f"v{version}"
    resolved = run(["git", "rev-parse", "--verify", f"{tag}^{{commit}}"], check=False)
    if resolved.returncode != 0:
        return False
    head = git("rev-parse", "HEAD")
    return (resolved.stdout or "").strip() == head


def run_tests() -> None:
    print("\nRunning tests…")
    run(["uv", "run", "pytest", "-q"], capture=False)


def build() -> list[Path]:
    print("\nBuilding with uv…")
    run(["python", str(ROOT / "scripts" / "build.py")], capture=False)
    artifacts = sorted(DIST.glob("django_native-*.whl")) + sorted(
        DIST.glob("django_native-*.tar.gz")
    )
    if not artifacts:
        raise ReleaseError("build produced no artifacts")
    return artifacts


def publish(artifacts: list[Path], *, test: bool) -> None:
    cmd = ["uv", "publish", *map(str, artifacts)]
    if test:
        cmd += ["--publish-url", TESTPYPI_URL]
        print("\nPublishing to TestPyPI…")
    else:
        print("\nPublishing to PyPI…")
    # Requires UV_PUBLISH_TOKEN (or --token) unless trusted publishing is used
    # via GitHub Actions OIDC. In CI, set id-token: write on the job.
    run(cmd, capture=False)


def create_tag(version: str) -> None:
    if tag_exists(version):
        raise ReleaseError(f"Tag v{version} already exists")
    print(f"\nTagging v{version}…")
    run(["git", "tag", "-a", f"v{version}", "-m", f"Release {version}"], capture=False)
    run(["git", "push", "origin", f"v{version}"], capture=False)


def prompt(question: str) -> bool:
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--test", action="store_true", help="Publish to TestPyPI (no tag)")
    parser.add_argument("--confirm", action="store_true", help="Publish to PyPI and tag")
    parser.add_argument("--dry-run", action="store_true", help="Do everything except publish/tag")
    parser.add_argument("--no-tests", action="store_true")
    parser.add_argument("--no-tag", action="store_true")
    parser.add_argument("--skip-git-check", action="store_true")
    parser.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")
    parser.add_argument(
        "--ci",
        action="store_true",
        help="CI mode: skip git checks, no tag, auto-yes",
    )
    args = parser.parse_args()

    if args.ci:
        args.skip_git_check = True
        args.no_tag = True
        args.yes = True

    if not (args.test or args.confirm or args.dry_run):
        parser.error("choose one of --test, --confirm, or --dry-run")

    try:
        if not args.skip_git_check:
            print("Checking git state…")
            check_git_state()

        print("\nChecking version consistency…")
        version = check_versions()

        if tag_exists(version) and not args.dry_run:
            if not (args.ci and tag_matches_head(version)):
                raise ReleaseError(f"Tag v{version} already exists — bump version first")

        if not args.no_tests:
            run_tests()

        artifacts = build()

        if args.dry_run:
            print(f"\n[dry-run] Would publish {len(artifacts)} artifact(s) and tag v{version}")
            return 0

        if args.test:
            publish(artifacts, test=True)
            print("\nVerify installation from TestPyPI:")
            print("  pip install --index-url https://test.pypi.org/simple/ \\")
            print(f"      --extra-index-url https://pypi.org/simple/ django-native=={version}")
            return 0

        if args.confirm:
            print(f"\nAbout to publish v{version} to PyPI and tag the release.")
            if not args.yes and not prompt("Continue?"):
                print("Aborted.")
                return 1
            publish(artifacts, test=False)
            if not args.no_tag:
                create_tag(version)
            print(f"\nReleased v{version}.")
            return 0

    except ReleaseError as exc:
        print(f"\nerror: {exc}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as exc:
        print(f"\nerror: command failed: {exc.cmd}", file=sys.stderr)
        return exc.returncode or 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
