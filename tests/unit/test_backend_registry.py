import pytest

from django_native.backends import (
    BackendCheckResult,
    CompilerBackend,
    CompileResult,
    get_backend,
    list_backends,
    register_backend,
)


class FakeBackend(CompilerBackend):
    name = "test-fake"

    def check_environment(self):
        return BackendCheckResult(ok=True)

    def get_version(self):
        return "1.0"

    def compile(self, build_plan, project_root):
        return CompileResult(ok=True)


def test_register_backend():
    registered = register_backend(FakeBackend)

    assert registered is FakeBackend
    assert "test-fake" in list_backends()


def test_get_registered_backend():
    register_backend(FakeBackend)

    backend = get_backend("test-fake")

    assert isinstance(backend, FakeBackend)


def test_get_builtin_nuitka_backend():
    backend = get_backend("nuitka")

    assert backend.name == "nuitka"


def test_unknown_backend_raises_error():
    with pytest.raises(ValueError, match="Unknown compiler backend"):
        get_backend("nonexistent-backend")
