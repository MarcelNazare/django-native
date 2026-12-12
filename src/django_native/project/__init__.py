"""Project scaffolding (init) and discovery (inspect)."""

from __future__ import annotations

import ast
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

from django_native.diagnostics import DjangoNativeError

PROJECT_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

CONFIG_TEMPLATE = """\
[project]
name = "{name}"
settings = "{name}.settings"

[compiler]
backend = "nuitka"
mode = "standalone"

[build]
output = "dist"
clean = true
jobs = 4

[target]
platform = "native"
architecture = "native"

[resources]
collect_static = true
include_templates = true
include_migrations = true
include_translations = true

[runtime]
profile = "local"
host = "127.0.0.1"
port = 8000
open_browser = true
migrations_on_startup = false

[database]
strategy = "persistent"

[analysis]
strict = false
"""


@dataclass
class CreatedProject:
    name: str
    root: Path
    config_path: Path


@dataclass
class DiscoveredProject:
    root: Path
    manage_py: Path
    settings_module: str
    project_package: str
    apps: list[str] = field(default_factory=list)
    wsgi_entry: str | None = None
    asgi_entry: str | None = None
    python_version: str | None = None
    django_version: str | None = None
    dependency_files: list[Path] = field(default_factory=list)


def validate_project_name(name: str) -> None:
    if not PROJECT_NAME_RE.match(name):
        raise DjangoNativeError(
            f"Invalid project name {name!r}: must match [A-Za-z_][A-Za-z0-9_]*",
            code="DN2001",
        )


def create_project(
    name: str,
    directory: Path | None = None,
    *,
    force: bool = False,
) -> CreatedProject:
    """Scaffold a new Django project using Django's startproject."""
    validate_project_name(name)
    base = (directory or Path.cwd()).resolve()
    target = base / name

    if target.exists() and any(target.iterdir()):
        if not force:
            raise DjangoNativeError(
                f"Directory {target} is not empty; refusing to overwrite.",
                code="DN2002",
            )
        # `force=True`: clear the directory so startproject can create it cleanly.
        shutil.rmtree(target)

    try:
        import django
        from django.core.management import call_command
    except ImportError as exc:  # pragma: no cover
        raise DjangoNativeError(
            "Django is required for project creation. Install: pip install django",
            code="DN2003",
        ) from exc

    base.mkdir(parents=True, exist_ok=True)
    try:
        # startproject creates the directory itself and requires it to not exist.
        # Passing `target` (not `base`) puts manage.py at `<base>/<name>/manage.py`
        # and the settings package at `<base>/<name>/<name>/`.
        call_command("startproject", name, str(target))

        config_path = target / "django-native.toml"
        config_path.write_text(CONFIG_TEMPLATE.format(name=name), encoding="utf-8")

        (target / "requirements.txt").write_text(
            f"Django>={django.get_version()}\n", encoding="utf-8"
        )

        (target / "README.md").write_text(
            f"# {name}\n\nGenerated with Django Native "
            f"{_version()}.\n\n## Run\n\n```\npython manage.py runserver\n```\n\n"
            "## Inspect and plan\n\n```\ndjango-native inspect\n"
            "django-native plan --output build-plan.json\n```\n",
            encoding="utf-8",
        )
        return CreatedProject(name=name, root=target, config_path=config_path)
    except Exception:
        if target.exists():
            shutil.rmtree(target, ignore_errors=True)
        raise


def _version() -> str:
    from django_native import __version__

    return __version__


def discover_project(start: Path | None = None) -> DiscoveredProject:
    root = (start or Path.cwd()).resolve()
    manage_py = root / "manage.py"
    if not manage_py.exists():
        raise DjangoNativeError(
            f"No manage.py found in {root}. Run from a Django project root.",
            code="DN2004",
        )
    settings_module = _detect_settings_module(manage_py, root)
    project_package = settings_module.split(".")[0]

    # Respect explicit config if present.
    cfg_file = root / "django-native.toml"
    if cfg_file.exists():
        try:
            from django_native.configuration import load_config

            cfg = load_config(cfg_file)
            if cfg.project.settings:
                settings_module = cfg.project.settings
                project_package = settings_module.split(".")[0]
        except DjangoNativeError:
            pass

    apps = _parse_installed_apps(root, settings_module)

    wsgi = f"{project_package}.wsgi" if (root / project_package / "wsgi.py").exists() else None
    asgi = f"{project_package}.asgi" if (root / project_package / "asgi.py").exists() else None

    dep_files = [
        p
        for p in (root / "requirements.txt", root / "pyproject.toml", root / "setup.py")
        if p.exists()
    ]

    django_ver = None
    try:
        import django  # noqa: F401

        django_ver = django.get_version()
    except ImportError:
        pass

    return DiscoveredProject(
        root=root,
        manage_py=manage_py,
        settings_module=settings_module,
        project_package=project_package,
        apps=apps,
        wsgi_entry=wsgi,
        asgi_entry=asgi,
        python_version=f"{sys.version_info.major}.{sys.version_info.minor}",
        django_version=django_ver,
        dependency_files=dep_files,
    )


def _detect_settings_module(manage_py: Path, root: Path) -> str:
    text = manage_py.read_text(encoding="utf-8")
    match = re.search(r"DJANGO_SETTINGS_MODULE[\"'\s,=]+([\w\.]+)", text)
    if match:
        return match.group(1)
    for child in root.iterdir():
        if child.is_dir() and (child / "settings.py").exists():
            return f"{child.name}.settings"
    return "settings"


def _parse_installed_apps(root: Path, settings_module: str) -> list[str]:
    settings_path = root / (settings_module.replace(".", "/") + ".py")
    if not settings_path.exists():
        return []
    try:
        tree = ast.parse(settings_path.read_text(encoding="utf-8"))
    except SyntaxError:
        return []
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "INSTALLED_APPS" for t in node.targets)
            and isinstance(node.value, (ast.List, ast.Tuple))
        ):
            return [
                elt.value
                for elt in node.value.elts
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
            ]
    return []
