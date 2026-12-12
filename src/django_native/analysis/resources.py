"""Django resource analysis — templates, static, migrations, translations."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

_IGNORE = {"__pycache__", ".venv", "venv", "node_modules", ".git", "dist", "build"}


@dataclass
class ResourceItem:
    kind: str
    path: Path
    exists: bool = True


@dataclass
class ResourceReport:
    templates: list[ResourceItem] = field(default_factory=list)
    static: list[ResourceItem] = field(default_factory=list)
    migrations: list[ResourceItem] = field(default_factory=list)
    translations: list[ResourceItem] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        return {
            "templates": len(self.templates),
            "static": len(self.static),
            "migrations": len(self.migrations),
            "translations": len(self.translations),
        }


def analyze_resources(project_root: Path) -> ResourceReport:
    report = ResourceReport()
    for templates_dir in _walk_dirs(project_root, "templates"):
        for f in _files(templates_dir):
            report.templates.append(ResourceItem("template", f))
    for static_dir in _walk_dirs(project_root, "static"):
        for f in _files(static_dir):
            report.static.append(ResourceItem("static", f))
    for mig_dir in _walk_dirs(project_root, "migrations"):
        for f in _files(mig_dir, suffix=".py"):
            report.migrations.append(ResourceItem("migration", f))
    for loc_dir in _walk_dirs(project_root, "locale"):
        for f in _files(loc_dir, suffixes={".po", ".mo"}):
            report.translations.append(ResourceItem("translation", f))
    return report


def _walk_dirs(root: Path, name: str):
    for p in root.rglob(name):
        if p.is_dir() and not any(part in _IGNORE for part in p.parts):
            yield p


def _files(path: Path, suffix: str | None = None, suffixes: set[str] | None = None):
    for f in path.rglob("*"):
        if not f.is_file():
            continue
        if suffix and f.suffix != suffix:
            continue
        if suffixes and f.suffix not in suffixes:
            continue
        yield f
