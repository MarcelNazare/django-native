"""Django management command wrapping shared services."""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from django_native.application import (
    build_project,
    inspect_project,
    package_project,
    plan_project,
    test_project,
)
from django_native.diagnostics import DjangoNativeError


class Command(BaseCommand):
    help = "Run Django Native operations from within a Django project."

    def add_arguments(self, parser):
        parser.add_argument(
            "action", choices=["inspect", "plan", "build", "test", "package"]
        )
        parser.add_argument("--output", type=Path, default=None)

    def handle(self, *args, **options):
        action = options["action"]
        try:
            if action == "inspect":
                result = inspect_project()
                self.stdout.write(json.dumps(
                    {"project": result.project, "analysis": result.analysis}, indent=2
                ))
            elif action == "plan":
                result = plan_project(output=options.get("output"))
                self.stdout.write(json.dumps(result.manifest, indent=2))
            elif action == "build":
                result = build_project()
                if not result.ok:
                    raise CommandError(result.stderr)
                self.stdout.write(f"Build succeeded: {result.output_dir}")
            elif action == "test":
                result = test_project()
                self.stdout.write(result.output)
                if not result.ok:
                    raise CommandError("Validation failed")
            elif action == "package":
                result = package_project()
                self.stdout.write(result.validation["output"])
                if not result.ok:
                    raise CommandError("Packaging failed")
        except DjangoNativeError as exc:
            raise CommandError(f"{exc.code}: {exc.message}") from exc