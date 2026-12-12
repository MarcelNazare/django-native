from types import SimpleNamespace

from django_native.backends import CompileResult
from django_native.backends import nuitka as nuitka_module
from django_native.backends.nuitka import NuitkaBackend
from django_native.planning import BuildManifest


def _build_manifest() -> BuildManifest:
    return BuildManifest(
        project={
            "name": "demo",
            "settings": "demo.settings",
            "package": "demo",
        },
        environment={},
        compiler={"backend": "nuitka", "mode": "standalone"},
        resources={},
        runtime={},
        analysis={},
        created_at="2026-12-13T00:00:00+00:00",
    )


def test_nuitka_uses_python_module_invocation(tmp_path, monkeypatch):
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs

        return SimpleNamespace(
            returncode=0,
            stdout="Compilation successful",
            stderr="",
        )

    monkeypatch.setattr(nuitka_module.subprocess, "run", fake_run)

    result = NuitkaBackend().compile(_build_manifest(), tmp_path)

    assert result.ok is True
    assert isinstance(result, CompileResult)

    command = captured["command"]

    assert command[0] == nuitka_module.sys.executable
    assert command[1:3] == ["-m", "nuitka"]
    assert "--standalone" in command
    assert "--follow-imports" in command
    assert str(tmp_path / "manage.py") == command[-1]

    assert captured["kwargs"]["cwd"] == tmp_path
    assert captured["kwargs"]["capture_output"] is True
    assert captured["kwargs"]["text"] is True
    assert captured["kwargs"]["timeout"] == 1800

    assert result.output_dir == tmp_path / "demo" / "build"
    assert result.stdout == "Compilation successful"


def test_nuitka_returns_failure_on_nonzero_exit(tmp_path, monkeypatch):
    def fake_run(command, **kwargs):
        return SimpleNamespace(
            returncode=1,
            stdout="",
            stderr="Compilation failed",
        )

    monkeypatch.setattr(nuitka_module.subprocess, "run", fake_run)

    result = NuitkaBackend().compile(_build_manifest(), tmp_path)

    assert result.ok is False
    assert result.stderr == "Compilation failed"


def test_nuitka_handles_compilation_timeout(tmp_path, monkeypatch):
    def fake_run(command, **kwargs):
        raise nuitka_module.subprocess.TimeoutExpired(
            cmd=command,
            timeout=1800,
        )

    monkeypatch.setattr(nuitka_module.subprocess, "run", fake_run)

    result = NuitkaBackend().compile(_build_manifest(), tmp_path)

    assert result.ok is False
    assert "Compilation timed out" in result.stderr


def test_nuitka_handles_missing_python_executable(tmp_path, monkeypatch):
    def fake_run(command, **kwargs):
        raise FileNotFoundError("Python executable not found")

    monkeypatch.setattr(nuitka_module.subprocess, "run", fake_run)

    result = NuitkaBackend().compile(_build_manifest(), tmp_path)

    assert result.ok is False
    assert "Python executable not found" in result.stderr
