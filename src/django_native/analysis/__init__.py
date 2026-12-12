"""Dependency and import analysis."""

from __future__ import annotations

import ast
import importlib.metadata as md
import importlib.util
from dataclasses import dataclass, field
from pathlib import Path

from django_native.diagnostics import DiagnosticReport

_IGNORE_PARTS = {
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "node_modules",
    ".git",
    ".tox",
    ".mypy_cache",
}


@dataclass
class Distribution:
    name: str
    version: str


@dataclass
class ImportRecord:
    module: str
    source: Path
    line: int
    dynamic: bool = False


@dataclass
class AnalysisReport:
    distributions: list[Distribution] = field(default_factory=list)
    imports: list[ImportRecord] = field(default_factory=list)
    dynamic_imports: list[ImportRecord] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    installed_apps: list[str] = field(default_factory=list)
    diagnostics: DiagnosticReport = field(default_factory=DiagnosticReport)


def inventory_distributions() -> list[Distribution]:
    out: list[Distribution] = []
    for dist in md.distributions():
        try:
            raw_name = dist.metadata["Name"]
            name = raw_name if isinstance(raw_name, str) and raw_name else "unknown"
        except (KeyError, TypeError):
            name = "unknown"
        out.append(Distribution(name=name, version=dist.version))
    return sorted(out, key=lambda d: d.name.lower())


def scan_imports(root: Path) -> AnalysisReport:
    report = AnalysisReport()

    for py_file in _iter_python(root):
        try:
            tree = ast.parse(py_file.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            report.diagnostics.warn("DN3001", f"Could not parse {py_file}")
            continue

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    report.imports.append(ImportRecord(alias.name, py_file, node.lineno))
            elif isinstance(node, ast.ImportFrom) and node.module:
                report.imports.append(ImportRecord(node.module, py_file, node.lineno))
            elif isinstance(node, ast.Call):
                fname = _call_name(node.func)
                if fname in {"import_module", "__import__", "import_string"}:
                    arg = node.args[0] if node.args else None
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        report.dynamic_imports.append(
                            ImportRecord(
                                arg.value,
                                py_file,
                                node.lineno,
                                dynamic=True,
                            )
                        )
                    else:
                        report.diagnostics.warn(
                            "DN3002",
                            f"Dynamic import with non-literal argument in {py_file}:{node.lineno}",
                        )

    return report


def _call_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _iter_python(root: Path):
    for path in root.rglob("*.py"):
        if any(part in _IGNORE_PARTS for part in path.parts):
            continue
        yield path


def resolve_missing(report: AnalysisReport) -> None:
    """Flag imports not resolvable in the current environment."""
    seen: set[str] = set()

    for record in report.imports:
        top = record.module.split(".")[0]
        if not top or top == "__future__" or top in seen:
            continue

        seen.add(top)

        try:
            spec = importlib.util.find_spec(top)
        except (ImportError, ValueError):
            spec = None

        if spec is None:
            report.missing.append(top)
