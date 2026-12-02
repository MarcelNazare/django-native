"""Packaging pipeline: assemble compiled output + resources into artifacts."""

from __future__ import annotations

import hashlib
import json
import shutil
import zipfile
from dataclasses import dataclass
from pathlib import Path

from django_native.analysis.resources import ResourceReport
from django_native.planning import BuildManifest


@dataclass
class PackageResult:
    root: Path
    manifest_path: Path
    checksums_path: Path
    file_count: int
    archive: Path | None


def assemble_package(
    manifest: BuildManifest,
    project_root: Path,
    resources: ResourceReport,
    output_dir: Path,
    *,
    make_zip: bool = True,
) -> PackageResult:
    data = manifest.to_dict()
    name = data.get("project", {}).get("name", "app")
    pkg_root = output_dir / name
    if pkg_root.exists():
        shutil.rmtree(pkg_root)
    pkg_root.mkdir(parents=True)

    # Resources
    resource_root = pkg_root / "resources"
    resource_root.mkdir()
    for kind, items in (
        ("templates", resources.templates),
        ("static", resources.static),
        ("migrations", resources.migrations),
        ("translations", resources.translations),
    ):
        dest = resource_root / kind
        for item in items:
            if not item.exists:
                continue
            try:
                rel = item.path.relative_to(project_root)
            except ValueError:
                rel = Path(item.path.name)
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                shutil.copy2(item.path, target)
            except (FileNotFoundError, shutil.SameFileError):
                pass

    # Launcher (if generated in dist/)
    launcher = project_root / "dist" / "launcher.py"
    if launcher.exists():
        shutil.copy2(launcher, pkg_root / "launcher.py")

    # Package manifest
    manifest_path = pkg_root / "package-manifest.json"
    manifest_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    # Checksums
    lines = []
    for f in sorted(pkg_root.rglob("*")):
        if f.is_file() and f.name != "checksums.txt":
            lines.append(f"{_sha256(f)}  {f.relative_to(pkg_root)}")
    checksums_path = pkg_root / "checksums.txt"
    checksums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    archive = None
    if make_zip:
        archive = output_dir / f"{name}.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in pkg_root.rglob("*"):
                if f.is_file():
                    zf.write(f, f.relative_to(output_dir))

    return PackageResult(
        root=pkg_root,
        manifest_path=manifest_path,
        checksums_path=checksums_path,
        file_count=len(lines),
        archive=archive,
    )


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()