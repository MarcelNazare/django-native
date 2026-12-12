"""Structured diagnostics, error codes and report rendering."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Severity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass(slots=True)
class Diagnostic:
    severity: Severity
    code: str
    message: str
    context: dict[str, Any] = field(default_factory=dict)

    def render(self) -> str:
        prefix = {
            Severity.INFO: "[INFO] ",
            Severity.WARNING: "[WARN] ",
            Severity.ERROR: "[ERROR]",
        }[self.severity]
        return f"{prefix} {self.code}: {self.message}"


@dataclass
class DiagnosticReport:
    diagnostics: list[Diagnostic] = field(default_factory=list)

    def add(self, severity: Severity, code: str, message: str, **context: Any) -> None:
        self.diagnostics.append(Diagnostic(severity, code, message, context))

    def info(self, code: str, message: str, **context: Any) -> None:
        self.add(Severity.INFO, code, message, **context)

    def warn(self, code: str, message: str, **context: Any) -> None:
        self.add(Severity.WARNING, code, message, **context)

    def error(self, code: str, message: str, **context: Any) -> None:
        self.add(Severity.ERROR, code, message, **context)

    @property
    def has_errors(self) -> bool:
        return any(d.severity == Severity.ERROR for d in self.diagnostics)

    @property
    def has_warnings(self) -> bool:
        return any(d.severity == Severity.WARNING for d in self.diagnostics)

    def render(self) -> str:
        if not self.diagnostics:
            return "No diagnostics."
        return "\n".join(d.render() for d in self.diagnostics)


class DjangoNativeError(Exception):
    """Base exception for all recoverable Django Native failures."""

    def __init__(self, message: str, code: str = "DN0000") -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def __str__(self) -> str:  # pragma: no cover
        return f"{self.code}: {self.message}"
