"""Shared services — used by both CLI and Django management command."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from django_native.analysis import inventory_distributions, resolve_missing, scan_imports
from django_native.analysis.resources import analyze_resources
from django_native.configuration import load_config
from django_native.diagnostics import DiagnosticReport
from django_native.diagnostics import DjangoNativeError as DjangoNativeError
from django_native.planning import build_manifest, write_manifest
from django_native.project import create_project, discover_project


@dataclass
class InitResult:
    name: str
    root: str
    config_path: str


def init_project(name: str, directory: Path | None = None, force: bool = False) -> InitResult:
    created = create_project(name, directory=directory, force=force)
    return InitResult(
        name=created.name, root=str(created.root), config_path=str(created.config_path)
    )


def _analyze(root: Path):
    analysis = scan_imports(root)
    analysis.distributions = inventory_distributions()
    resolve_missing(analysis)
    return analysis


@dataclass
class InspectResult:
    project: dict
    analysis: dict
    resources: dict
    diagnostics: list[str]


def inspect_project(root: Path | None = None) -> InspectResult:
    project = discover_project(root)
    cfg_path = project.root / "django-native.toml"
    config = load_config(cfg_path) if cfg_path.exists() else load_config(Path("/nonexistent"))
    analysis = _analyze(project.root)
    analysis.installed_apps = project.apps
    resources = analyze_resources(project.root)

    return InspectResult(
        project={
            "name": config.project.name or project.root.name,
            "root": str(project.root),
            "settings": config.project.settings or project.settings_module,
            "package": project.project_package,
            "apps": project.apps,
            "wsgi": project.wsgi_entry,
            "asgi": project.asgi_entry,
            "python": project.python_version,
            "django": project.django_version,
        },
        analysis={
            "distributions": len(analysis.distributions),
            "imports": len(analysis.imports),
            "dynamic_imports": [r.module for r in analysis.dynamic_imports],
            "missing": analysis.missing,
        },
        resources=resources.counts(),
        diagnostics=[d.render() for d in analysis.diagnostics.diagnostics],
    )


@dataclass
class PlanResult:
    manifest: dict
    path: str | None


def _prepare_manifest(root: Path | None = None):
    project = discover_project(root)
    cfg_path = project.root / "django-native.toml"
    config = load_config(cfg_path) if cfg_path.exists() else load_config(Path("/nonexistent"))
    analysis = _analyze(project.root)
    analysis.installed_apps = project.apps
    resources = analyze_resources(project.root)
    diag = DiagnosticReport()
    for m in analysis.missing:
        diag.warn("DN4001", f"Unresolved import: {m}")
    manifest = build_manifest(project, config, analysis, resources, diag)
    return project, config, analysis, resources, manifest, diag


def plan_project(root: Path | None = None, output: Path | None = None) -> PlanResult:
    _, _, _, _, manifest, _ = _prepare_manifest(root)
    path_str = None
    if output:
        write_manifest(manifest, output)
        path_str = str(output)
    return PlanResult(manifest=manifest.to_dict(), path=path_str)


@dataclass
class BuildResult:
    ok: bool
    output_dir: str | None
    stderr: str = ""
    duration_seconds: float = 0.0


def build_project(root: Path | None = None) -> BuildResult:
    from django_native.backends import get_backend

    project, config, _, _, manifest, _ = _prepare_manifest(root)
    backend = get_backend(config.compiler.backend)
    check = backend.check_environment()
    if not check.ok:
        return BuildResult(ok=False, output_dir=None, stderr="; ".join(check.messages))
    result = backend.compile(manifest, project.root)
    return BuildResult(
        ok=result.ok,
        output_dir=str(result.output_dir) if result.output_dir else None,
        stderr=result.stderr,
        duration_seconds=result.duration_seconds,
    )


@dataclass
class PackageServiceResult:
    ok: bool
    root: str | None
    archive: str | None
    validation: dict


def package_project(root: Path | None = None) -> PackageServiceResult:
    from django_native.packaging import assemble_package
    from django_native.runtime import generate_launcher
    from django_native.validation import validate_package

    project, config, _, resources, manifest, _ = _prepare_manifest(root)
    dist = project.root / config.build.output
    dist.mkdir(parents=True, exist_ok=True)
    generate_launcher(manifest, dist)
    pkg = assemble_package(manifest, project.root, resources, dist)
    report = validate_package(pkg)
    return PackageServiceResult(
        ok=report.passed,
        root=str(pkg.root),
        archive=str(pkg.archive) if pkg.archive else None,
        validation={"passed": report.passed, "output": report.render()},
    )


@dataclass
class TestResult:
    ok: bool
    output: str


def test_project(root: Path | None = None) -> TestResult:
    result = package_project(root)
    return TestResult(ok=result.ok, output=result.validation["output"])
