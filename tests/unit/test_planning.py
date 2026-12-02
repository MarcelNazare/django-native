from pathlib import Path

from django_native.analysis import AnalysisReport
from django_native.analysis.resources import ResourceReport
from django_native.configuration import load_config
from django_native.diagnostics import DiagnosticReport
from django_native.planning import build_manifest, write_manifest
from django_native.project import DiscoveredProject


def _fake_project(tmp_path: Path) -> DiscoveredProject:
    return DiscoveredProject(
        root=tmp_path,
        manage_py=tmp_path / "manage.py",
        settings_module="demo.settings",
        project_package="demo",
        apps=["demo"],
    )


def test_manifest_has_required_fields(tmp_path: Path):
    manifest = build_manifest(
        project=_fake_project(tmp_path),
        config=load_config(Path("/nonexistent")),
        analysis=AnalysisReport(),
        resources=ResourceReport(),
        diagnostics=DiagnosticReport(),
    )
    data = manifest.to_dict()
    assert data["schema_version"] == "1.0"
    assert data["project"]["settings"] == "demo.settings"
    assert data["compiler"]["backend"] == "nuitka"
    assert data["status"] == "planned"


def test_manifest_hash_is_stable(tmp_path: Path):
    args = dict(
        project=_fake_project(tmp_path),
        config=load_config(Path("/nonexistent")),
        analysis=AnalysisReport(),
        resources=ResourceReport(),
        diagnostics=DiagnosticReport(),
    )
    m1 = build_manifest(**args)
    # Reset created_at for determinism
    m2 = build_manifest(**args)
    m2.created_at = m1.created_at
    assert m1.compute_hash() == m2.compute_hash()


def test_manifest_write(tmp_path: Path):
    manifest = build_manifest(
        project=_fake_project(tmp_path),
        config=load_config(Path("/nonexistent")),
        analysis=AnalysisReport(),
        resources=ResourceReport(),
        diagnostics=DiagnosticReport(),
    )
    out = write_manifest(manifest, tmp_path / "plan.json")
    assert out.exists()
    assert '"schema_version"' in out.read_text()