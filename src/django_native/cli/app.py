"""Command-line interface for Django Native."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import click

from django_native import __version__
from django_native.application import (
    build_project,
    init_project,
    inspect_project,
    package_project,
    plan_project,
    test_project,
)
from django_native.backends import list_backends
from django_native.diagnostics import DjangoNativeError
from django_native.plugins import list_plugins


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, "-V", "--version", prog_name="django-native")
def main() -> None:
    """Build Django. Compile. Package. Distribute."""


@main.command()
@click.argument("name")
@click.option("--directory", type=click.Path(path_type=Path), default=None)
@click.option("--force", is_flag=True, help="Overwrite a non-empty target directory.")
def init(name: str, directory: Path | None, force: bool) -> None:
    """Create a new Django project."""
    try:
        result = init_project(name, directory=directory, force=force)
    except DjangoNativeError as exc:
        click.echo(f"error: {exc}", err=True)
        sys.exit(1)
    click.echo(f"Created {result.name} at {result.root}")
    click.echo(f"Configuration: {result.config_path}")
    click.echo(f"\nNext:\n  cd {result.root}\n  python manage.py runserver")


@main.command()
@click.option("--json", "as_json", is_flag=True)
def inspect(as_json: bool) -> None:
    """Inspect the current Django project."""
    try:
        result = inspect_project()
    except DjangoNativeError as exc:
        click.echo(f"error: {exc}", err=True)
        sys.exit(1)
    if as_json:
        click.echo(
            json.dumps(
                {
                    "project": result.project,
                    "analysis": result.analysis,
                    "resources": result.resources,
                },
                indent=2,
            )
        )
        return
    click.echo("Django Native — Project Inspection\n")
    click.echo(f"Project: {result.project['name']}")
    click.echo(f"Settings: {result.project['settings']}")
    click.echo(f"Python: {result.project['python']}")
    if result.project.get("django"):
        click.echo(f"Django: {result.project['django']}")
    click.echo("\nApplications:")
    for app in result.project["apps"]:
        click.echo(f"  {app}")
    click.echo(f"\nResources: {result.resources}")
    click.echo(
        f"\nAnalysis: {result.analysis['distributions']} distributions, "
        f"{result.analysis['imports']} imports"
    )
    if result.analysis["dynamic_imports"]:
        click.echo(f"\nDynamic imports ({len(result.analysis['dynamic_imports'])}):")
        for di in result.analysis["dynamic_imports"]:
            click.echo(f"  - {di}")
    if result.diagnostics:
        click.echo("\nDiagnostics:")
        for d in result.diagnostics:
            click.echo(f"  {d}")


@main.command()
@click.option("--output", type=click.Path(path_type=Path), default=None)
@click.option("--json", "as_json", is_flag=True)
def plan(output: Path | None, as_json: bool) -> None:
    """Produce a build manifest without compiling."""
    try:
        result = plan_project(output=output)
    except DjangoNativeError as exc:
        click.echo(f"error: {exc}", err=True)
        sys.exit(1)
    if as_json:
        click.echo(json.dumps(result.manifest, indent=2))
        return
    m = result.manifest
    click.echo("Django Native — Build Plan\n")
    click.echo(f"Project: {m['project']['name']}")
    click.echo(f"Compiler: {m['compiler']['backend']} ({m['compiler']['mode']})")
    click.echo(f"Platform: {m['environment']['platform']} / {m['environment']['architecture']}")
    click.echo(f"Resources: {m['resources']['counts']}")
    click.echo(f"Status: {m['status']}")
    click.echo(f"Plan hash: {m['plan_hash']}")
    if result.path:
        click.echo(f"\nWrote manifest to {result.path}")


@main.command()
def build() -> None:
    """Compile the current project."""
    result = build_project()
    if result.ok:
        click.echo(f"Build succeeded in {result.duration_seconds:.1f}s -> {result.output_dir}")
    else:
        click.echo(f"Build failed: {result.stderr}", err=True)
        sys.exit(1)


@main.command()
def test() -> None:
    """Validate the packaged application."""
    result = test_project()
    click.echo(result.output)
    if not result.ok:
        sys.exit(1)


@main.command()
def package() -> None:
    """Package compiled output into a distributable artifact."""
    result = package_project()
    click.echo(result.validation["output"])
    if result.ok:
        click.echo(f"\nPackage: {result.root}")
        if result.archive:
            click.echo(f"Archive: {result.archive}")
    else:
        sys.exit(1)


@main.command()
def doctor() -> None:
    """Check the local environment."""
    from django_native.environments import detect_environment

    env = detect_environment()
    click.echo("Django Native — Doctor\n")
    click.echo(f"Python: {env.python_version} ({env.python_executable})")
    click.echo(f"OS: {env.os_name} / {env.architecture}")
    click.echo(f"C compiler: {env.c_compiler or 'not found'}")
    click.echo(f"Nuitka: {env.nuitka_version or 'not installed'}")
    click.echo(f"Django: {env.django_version or 'not installed'}")
    if env.diagnostics:
        click.echo("\nDiagnostics:")
        for d in env.diagnostics:
            click.echo(f"  - {d}")


@main.command()
def config() -> None:
    """Show the effective configuration."""
    from django_native.configuration import load_config

    cfg = load_config()
    click.echo(json.dumps(cfg.to_dict(), indent=2))


@main.group(name="backend")
def backend_group() -> None:
    """Compiler backend commands."""


@backend_group.command("list")
def backend_list() -> None:
    for name in list_backends():
        click.echo(name)


@main.group(name="plugin")
def plugin_group() -> None:
    """Plugin commands."""


@plugin_group.command("list")
def plugin_list() -> None:
    for p in list_plugins():
        click.echo(f"{p.group}:{p.name} -> {p.value}")


@main.command()
def clean() -> None:
    """Remove build artifacts."""
    from django_native.configuration import load_config

    cfg = load_config()
    dist = Path.cwd() / cfg.build.output
    if dist.exists():
        shutil.rmtree(dist)
        click.echo(f"Removed {dist}")
    else:
        click.echo("Nothing to clean.")
