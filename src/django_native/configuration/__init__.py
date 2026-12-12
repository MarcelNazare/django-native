"""Configuration: TOML loading, schema validation, precedence."""

from __future__ import annotations

import os
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

try:
    import tomllib  # Python >= 3.11
except ImportError:  # pragma: no cover
    import tomli as tomllib  # type: ignore[no-redef]

from django_native.diagnostics import DjangoNativeError

CONFIG_FILENAME = "django-native.toml"


@dataclass
class ProjectConfig:
    name: str = ""
    settings: str = ""


@dataclass
class CompilerConfig:
    backend: str = "nuitka"
    mode: str = "standalone"


@dataclass
class BuildConfig:
    output: str = "dist"
    clean: bool = True
    jobs: int = 0


@dataclass
class TargetConfig:
    platform: str = "native"
    architecture: str = "native"


@dataclass
class ResourcesConfig:
    collect_static: bool = True
    include_templates: bool = True
    include_migrations: bool = True
    include_translations: bool = True


@dataclass
class RuntimeConfig:
    profile: str = "local"
    host: str = "127.0.0.1"
    port: int = 8000
    open_browser: bool = True
    migrations_on_startup: bool = False


@dataclass
class DatabaseConfig:
    strategy: str = "persistent"


@dataclass
class AnalysisConfig:
    strict: bool = False
    include_modules: list[str] = field(default_factory=list)
    include_packages: list[str] = field(default_factory=list)
    exclude_modules: list[str] = field(default_factory=list)
    exclude_packages: list[str] = field(default_factory=list)


@dataclass
class Config:
    project: ProjectConfig = field(default_factory=ProjectConfig)
    compiler: CompilerConfig = field(default_factory=CompilerConfig)
    build: BuildConfig = field(default_factory=BuildConfig)
    target: TargetConfig = field(default_factory=TargetConfig)
    resources: ResourcesConfig = field(default_factory=ResourcesConfig)
    runtime: RuntimeConfig = field(default_factory=RuntimeConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    analysis: AnalysisConfig = field(default_factory=AnalysisConfig)
    _source: Path | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for f in fields(self):
            if f.name.startswith("_"):
                continue
            value = getattr(self, f.name)
            if hasattr(value, "__dataclass_fields__"):
                out[f.name] = {k: v for k, v in vars(value).items()}
            else:
                out[f.name] = value
        return out


_SECTION_MAP = {
    "project": ProjectConfig,
    "compiler": CompilerConfig,
    "build": BuildConfig,
    "target": TargetConfig,
    "resources": ResourcesConfig,
    "runtime": RuntimeConfig,
    "database": DatabaseConfig,
    "analysis": AnalysisConfig,
}


def _apply_section(target: Any, data: dict[str, Any]) -> None:
    for key, value in data.items():
        if hasattr(target, key):
            setattr(target, key, value)


def find_config() -> Path | None:
    for parent in [Path.cwd(), *Path.cwd().parents]:
        candidate = parent / CONFIG_FILENAME
        if candidate.exists():
            return candidate
    return None


def load_config(path: Path | None = None) -> Config:
    """Load config from TOML, apply env overrides, then validate."""
    cfg = Config()
    path = path if path is not None else find_config()
    if path is not None and path.exists():
        try:
            with path.open("rb") as fh:
                data = tomllib.load(fh)
        except tomllib.TOMLDecodeError as exc:
            raise DjangoNativeError(f"Invalid TOML in {path}: {exc}", code="DN1001") from exc
        for name, _cls in _SECTION_MAP.items():
            if name == "analysis":
                continue
            _apply_section(getattr(cfg, name), data.get(name, {}))
        analysis = data.get("analysis", {})
        _apply_section(cfg.analysis, {k: v for k, v in analysis.items() if not isinstance(v, dict)})
        if "include" in analysis:
            cfg.analysis.include_modules = analysis["include"].get("modules", [])
            cfg.analysis.include_packages = analysis["include"].get("packages", [])
        if "exclude" in analysis:
            cfg.analysis.exclude_modules = analysis["exclude"].get("modules", [])
            cfg.analysis.exclude_packages = analysis["exclude"].get("packages", [])
        cfg._source = path

    _apply_env_overrides(cfg)
    validate_config(cfg)
    return cfg


def _apply_env_overrides(cfg: Config) -> None:
    """Environment override precedence: DJANGO_NATIVE_<SECTION>_<FIELD>=value."""
    for env_key, env_value in os.environ.items():
        if not env_key.startswith("DJANGO_NATIVE_"):
            continue
        parts = env_key[len("DJANGO_NATIVE_") :].lower().split("_", 1)
        if len(parts) != 2:
            continue
        section_name, field_name = parts
        if not hasattr(cfg, section_name):
            continue
        section = getattr(cfg, section_name)
        if hasattr(section, field_name):
            current = getattr(section, field_name)
            try:
                if isinstance(current, bool):
                    coerced: Any = env_value.lower() in ("1", "true", "yes", "on")
                elif isinstance(current, int):
                    coerced = int(env_value)
                else:
                    coerced = env_value
                setattr(section, field_name, coerced)
            except ValueError:
                raise DjangoNativeError(
                    f"Invalid environment override {env_key}={env_value!r}",
                    code="DN1002",
                ) from None


def validate_config(cfg: Config) -> None:
    if cfg.compiler.backend not in ("nuitka",):
        raise DjangoNativeError(f"Unsupported backend: {cfg.compiler.backend}", code="DN1003")
    if cfg.compiler.mode not in ("standalone", "onefile"):
        raise DjangoNativeError(f"Unsupported compiler mode: {cfg.compiler.mode}", code="DN1004")
    if cfg.runtime.profile not in ("local", "server", "portable"):
        raise DjangoNativeError(
            f"Unsupported runtime profile: {cfg.runtime.profile}", code="DN1005"
        )
    if not (1 <= cfg.runtime.port <= 65535):
        raise DjangoNativeError(f"Invalid port: {cfg.runtime.port}", code="DN1006")
