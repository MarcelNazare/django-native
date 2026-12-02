from pathlib import Path

from django_native.analysis import scan_imports, inventory_distributions, resolve_missing
from django_native.analysis.resources import analyze_resources


def test_scan_imports_finds_static_imports(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "import os\nfrom pathlib import Path\n"
    )
    report = scan_imports(tmp_path)
    mods = {r.module for r in report.imports}
    assert "os" in mods
    assert "pathlib" in mods


def test_scan_imports_detects_dynamic(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "import importlib\nimportlib.import_module('json')\n"
    )
    report = scan_imports(tmp_path)
    assert any(r.module == "json" and r.dynamic for r in report.dynamic_imports)


def test_scan_imports_warns_on_nonliteral_dynamic(tmp_path: Path):
    (tmp_path / "app.py").write_text(
        "import importlib\nname = get_name()\nimportlib.import_module(name)\n"
    )
    report = scan_imports(tmp_path)
    assert report.diagnostics.has_warnings


def test_inventory_distributions_non_empty():
    dists = inventory_distributions()
    assert len(dists) > 0
    assert all(d.name and d.version for d in dists)


def test_resolve_missing():
    report = scan_imports_from_text("import not_a_real_module_xyz\n")
    resolve_missing(report)
    assert "not_a_real_module_xyz" in report.missing


def scan_imports_from_text(text: str):
    from django_native.analysis import AnalysisReport, ImportRecord
    report = AnalysisReport()
    for line in text.splitlines():
        if line.startswith("import "):
            report.imports.append(ImportRecord(line[7:].strip(), Path("<test>"), 1))
    return report


def test_analyze_resources(tmp_path: Path):
    (tmp_path / "app" / "templates").mkdir(parents=True)
    (tmp_path / "app" / "templates" / "index.html").write_text("<h1>hi</h1>")
    (tmp_path / "app" / "static").mkdir()
    (tmp_path / "app" / "static" / "style.css").write_text("body{}")
    (tmp_path / "app" / "migrations").mkdir()
    (tmp_path / "app" / "migrations" / "0001_initial.py").write_text("")

    report = analyze_resources(tmp_path)
    counts = report.counts()
    assert counts["templates"] == 1
    assert counts["static"] == 1
    assert counts["migrations"] == 1