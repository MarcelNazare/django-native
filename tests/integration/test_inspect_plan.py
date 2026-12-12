from pathlib import Path

import pytest

from django_native.application import init_project, inspect_project, plan_project


@pytest.mark.integration
def test_inspect_and_plan(tmp_path: Path, monkeypatch):
    result = init_project("demoapp", directory=tmp_path)
    monkeypatch.chdir(Path(result.root))

    inspection = inspect_project()
    assert inspection.project["name"] == "demoapp"
    assert inspection.project["settings"] == "demoapp.settings"
    assert inspection.project["wsgi"] == "demoapp.wsgi"

    plan = plan_project()
    assert plan.manifest["schema_version"] == "1.0"
    assert plan.manifest["project"]["name"] == "demoapp"
    assert plan.manifest["compiler"]["backend"] == "nuitka"
