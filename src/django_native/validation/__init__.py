"""Artifact validation."""

from __future__ import annotations

from dataclasses import dataclass, field

from django_native.packaging import PackageResult


@dataclass
class Check:
    name: str
    passed: bool
    detail: str = ""


@dataclass
class ValidationReport:
    checks: list[Check] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks)

    def render(self) -> str:
        lines = []
        for c in self.checks:
            marker = "[PASS]" if c.passed else "[FAIL]"
            line = f"  {marker} {c.name}"
            if c.detail:
                line += f" — {c.detail}"
            lines.append(line)
        status = "PASS" if self.passed else "FAIL"
        return "\n".join(lines) + f"\n\nOverall: {status}"


def validate_package(result: PackageResult) -> ValidationReport:
    report = ValidationReport()
    report.checks.append(Check("Package root exists", result.root.is_dir()))
    report.checks.append(Check("Package manifest present", result.manifest_path.is_file()))
    report.checks.append(Check("Checksums present", result.checksums_path.is_file()))
    report.checks.append(Check("Resources collected", (result.root / "resources").is_dir()))
    report.checks.append(
        Check("Files enumerated", result.file_count > 0, f"{result.file_count} files")
    )
    return report
