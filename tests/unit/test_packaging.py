import zipfile
from pathlib import Path

from django_native.analysis import AnalysisReport
from django_native.analysis.resources import ResourceItem, ResourceReport
from django_native.configuration import load_config
from django_native.diagnostics import DiagnosticReport
from django_native.packaging import assemble_package
from django_native.planning import build_manifest
from django_native.project import DiscoveredProject
from django_native.validation import validate_package


def _manifest(tmp_path: Path):
    project = DiscoveredProject(
        root=tmp_path,
        manage_py=tmp_path / "manage.py",
        settings_module="demo.settings",
        project_package="demo",
        apps=["demo"],
    )
    return build_manifest(
        project,
        load_config(Path("/nonexistent")),
        AnalysisReport(),
        ResourceReport(),
        DiagnosticReport(),
    )


def test_package_contains_manifest_and_checksums(tmp_path: Path):
    resources = ResourceReport(
        templates=[ResourceItem("template", tmp_path / "tpl.html", exists=False)],
    )
    result = assemble_package(_manifest(tmp_path), tmp_path, resources, tmp_path / "dist")
    assert result.manifest_path.exists()
    assert result.checksums_path.exists()
    assert result.file_count >= 1


def test_package_creates_zip(tmp_path: Path):
    result = assemble_package(
        _manifest(tmp_path),
        tmp_path,
        ResourceReport(),
        tmp_path / "dist",
        make_zip=True,
    )
    assert result.archive is not None
    assert zipfile.is_zipfile(result.archive)


def test_validate_passes_on_good_package(tmp_path: Path):
    result = assemble_package(
        _manifest(tmp_path),
        tmp_path,
        ResourceReport(),
        tmp_path / "dist",
    )
    report = validate_package(result)
    assert report.passed
