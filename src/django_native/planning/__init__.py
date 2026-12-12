"""Build planning and versioned manifest generation."""

from __future__ import annotations

import hashlib
import json
import platform
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from django_native.analysis import AnalysisReport
from django_native.analysis.resources import ResourceReport
from django_native.configuration import Config
from django_native.diagnostics import DiagnosticReport
from django_native.project import DiscoveredProject

SCHEMA_VERSION = "1.0"


@dataclass
class BuildManifest:
    project: dict[str, Any]
    environment: dict[str, Any]
    compiler: dict[str, Any]
    resources: dict[str, Any]
    runtime: dict[str, Any]
    analysis: dict[str, Any]
    created_at: str
    plan_hash: str = ""
    schema_version: str = SCHEMA_VERSION
    status: str = "planned"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def canonical_json(self) -> str:
        payload = self.to_dict()
        payload.pop("created_at", None)
        payload.pop("plan_hash", None)
        return json.dumps(payload, sort_keys=True, separators=(",", ":"))

    def compute_hash(self) -> str:
        return hashlib.sha256(self.canonical_json().encode("utf-8")).hexdigest()


def build_manifest(
    project: DiscoveredProject,
    config: Config,
    analysis: AnalysisReport,
    resources: ResourceReport,
    diagnostics: DiagnosticReport,
) -> BuildManifest:
    manifest = BuildManifest(
        project={
            "name": config.project.name or project.root.name,
            "settings": config.project.settings or project.settings_module,
            "package": project.project_package,
        },
        environment={
            "python": ".".join(map(str, sys.version_info[:3])),
            "platform": sys.platform,
            "platform_name": platform.system().lower(),
            "architecture": platform.machine(),
        },
        compiler={
            "backend": config.compiler.backend,
            "mode": config.compiler.mode,
        },
        resources={
            "templates": config.resources.include_templates,
            "static": config.resources.collect_static,
            "migrations": config.resources.include_migrations,
            "translations": config.resources.include_translations,
            "counts": resources.counts(),
        },
        runtime={
            "profile": config.runtime.profile,
            "host": config.runtime.host,
            "port": config.runtime.port,
            "database": config.database.strategy,
        },
        analysis={
            "distributions": len(analysis.distributions),
            "dynamic_imports": [r.module for r in analysis.dynamic_imports],
            "missing": analysis.missing,
            "installed_apps": analysis.installed_apps or project.apps,
        },
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    manifest.plan_hash = manifest.compute_hash()
    if diagnostics.has_errors:
        manifest.status = "invalid"
    return manifest


def write_manifest(manifest: BuildManifest, path: Path) -> Path:
    path.write_text(json.dumps(manifest.to_dict(), indent=2) + "\n", encoding="utf-8")
    return path
