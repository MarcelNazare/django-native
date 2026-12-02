from pathlib import Path

import pytest

from django_native.configuration import load_config, validate_config, Config
from django_native.diagnostics import DjangoNativeError


def test_defaults(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    cfg = load_config()
    assert cfg.compiler.backend == "nuitka"
    assert cfg.compiler.mode == "standalone"
    assert cfg.runtime.port == 8000
    assert cfg.build.output == "dist"


def test_load_toml(tmp_path: Path):
    p = tmp_path / "django-native.toml"
    p.write_text(
        '[project]\nname = "demo"\nsettings = "demo.settings"\n\n'
        '[runtime]\nport = 9000\nprofile = "server"\n'
    )
    cfg = load_config(p)
    assert cfg.project.name == "demo"
    assert cfg.project.settings == "demo.settings"
    assert cfg.runtime.port == 9000
    assert cfg.runtime.profile == "server"


def test_env_override(tmp_path: Path, monkeypatch):
    p = tmp_path / "django-native.toml"
    p.write_text("[runtime]\nport = 8000\n")
    monkeypatch.setenv("DJANGO_NATIVE_RUNTIME_PORT", "9100")
    cfg = load_config(p)
    assert cfg.runtime.port == 9100


def test_env_override_bool(tmp_path: Path, monkeypatch):
    p = tmp_path / "django-native.toml"
    p.write_text("[runtime]\nopen_browser = false\n")
    monkeypatch.setenv("DJANGO_NATIVE_RUNTIME_OPEN_BROWSER", "true")
    cfg = load_config(p)
    assert cfg.runtime.open_browser is True


def test_invalid_backend(tmp_path: Path):
    p = tmp_path / "django-native.toml"
    p.write_text('[compiler]\nbackend = "gcc"\n')
    with pytest.raises(DjangoNativeError, match="Unsupported backend"):
        load_config(p)


def test_invalid_port(tmp_path: Path):
    p = tmp_path / "django-native.toml"
    p.write_text("[runtime]\nport = 99999\n")
    with pytest.raises(DjangoNativeError, match="Invalid port"):
        load_config(p)


def test_invalid_toml(tmp_path: Path):
    p = tmp_path / "django-native.toml"
    p.write_text("[broken\n")
    with pytest.raises(DjangoNativeError, match="Invalid TOML"):
        load_config(p)