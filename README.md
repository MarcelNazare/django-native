# Django Native

> **Build Django. Compile. Package. Distribute.**

[![PyPI version](https://img.shields.io/pypi/v/django-native.svg)](https://pypi.org/project/django-native/)
[![Python versions](https://img.shields.io/pypi/pyversions/django-native.svg)](https://pypi.org/project/django-native/)
[![Django versions](https://img.shields.io/badge/django-4.2%20%7C%205.0%20%7C%205.1%20%7C%205.2-092E20?logo=django)](https://www.djangoproject.com/)
[![Tests](https://github.com/django-native/django-native/actions/workflows/tests.yml/badge.svg)](https://github.com/django-native/django-native/actions/workflows/tests.yml)
[![Lint](https://github.com/django-native/django-native/actions/workflows/lint.yml/badge.svg)](https://github.com/django-native/django-native/actions/workflows/lint.yml)
[![Security](https://github.com/django-native/django-native/actions/workflows/security.yml/badge.svg)](https://github.com/django-native/django-native/actions/workflows/security.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Django Native** is an open-source, Python-first toolkit for building Django projects, analysing their dependencies and resources, generating versioned build plans, compiling applications to native binaries, and packaging the result as distributable, validatable artifacts.

It is designed for developers who want to **ship Django applications as standalone executables, portable bundles, or deployable artifacts** — without leaving the Python ecosystem.

---

## Table of contents

- [What Django Native is](#what-django-native-is)
- [What Django Native is not](#what-django-native-is-not)
- [Who it's for](#who-its-for)
- [Features](#features)
- [Installation](#installation)
- [Quick start](#quick-start)
- [The workflow](#the-workflow)
- [CLI reference](#cli-reference)
- [Django management command](#django-management-command)
- [Configuration](#configuration)
- [Build manifest](#build-manifest)
- [Runtime profiles](#runtime-profiles)
- [Compiler backends](#compiler-backends)
- [Plugin system](#plugin-system)
- [Compatibility](#compatibility)
- [Project status](#project-status)
- [Development](#development)
- [Architecture](#architecture)
- [Contributing](#contributing)
- [Security](#security)
- [License](#license)

---

## What Django Native is

Django Native is a **workflow layer** on top of Django and Nuitka. It provides:

- **Project scaffolding** — `django-native init` creates a standard Django project with a `django-native.toml` configuration file.
- **Project intelligence** — `django-native inspect` analyses your project: distributions, imports, dynamic imports, installed apps, templates, static files, migrations, translations.
- **Build planning** — `django-native plan` produces a versioned, hashable, inspectable **build manifest** describing exactly what will be compiled and packaged.
- **Native compilation** — `django-native build` invokes a compiler backend (Nuitka by default) to produce a native binary.
- **Runtime generation** — a launcher is generated that boots your Django app under a chosen runtime profile (`local`, `server`, `portable`).
- **Packaging** — `django-native package` assembles compiled output + resources into a distributable directory and `.zip` with checksums.
- **Validation** — `django-native test` verifies that the packaged artifact actually launches and responds, not just that compilation returned exit code 0.

Django Native never rewrites your Django settings, never monkey-patches Django internals, and never requires you to change how you develop locally. **A project that runs with `python manage.py runserver` today is a project Django Native can compile tomorrow** — subject to the compatibility scope documented below.

---

## What Django Native is not

To set accurate expectations:

| Not this | Reason |
|----------|--------|
| A replacement for Django | Django is a dependency; Django Native wraps it. |
| A replacement for Python | Compilation targets are Python applications. |
| A compiler written in Go or Rust | Compilation is delegated to Nuitka. |
| A replacement for Nuitka | Nuitka is the default backend; others are pluggable. |
| A hosting provider | Distribution is left to you. |
| A magic bullet for every app | Dynamic imports, native extensions, and some third-party packages require explicit configuration. |

**Django Native does not guarantee** that *every* Django application can be compiled without modification. It guarantees that **applications within the documented compatibility scope will compile, package, and validate** — and that anything outside it will be reported explicitly, not silently.

---

## Who it's for

- Django developers shipping internal tools as desktop-like apps.
- Agencies delivering portable client applications.
- Businesses distributing compiled Django backends to servers.
- Developers building specialised compiler or packaging integrations.
- Anyone who wants to test whether their Django project is compilable.

---

## Features

| Category | Command | Status |
|---|---|---|
| Project creation | `django-native init` | ✅ Stable |
| Project inspection | `django-native inspect` | ✅ Stable |
| Dependency analysis | (via `inspect`) | ✅ Stable |
| Resource analysis | (via `inspect`) | ✅ Stable |
| Build planning | `django-native plan` | ✅ Stable |
| Environment checks | `django-native doctor` | ✅ Stable |
| Native compilation | `django-native build` | ⚗️ Experimental |
| Runtime launcher generation | (via `package`) | ⚗️ Experimental |
| Packaging | `django-native package` | ⚗️ Experimental |
| Artifact validation | `django-native test` | ⚗️ Experimental |
| Plugin discovery | `django-native plugin list` | ✅ Stable |
| Backend discovery | `django-native backend list` | ✅ Stable |
| Configuration override | `django-native config` | ✅ Stable |
| Cleanup | `django-native clean` | ✅ Stable |

Additional capabilities — compiler plugins, CI/CD integrations, installer generation for Windows/Linux/macOS, container build adapters, remote build environments — are planned and tracked in the [roadmap](#project-status).

---

## Installation

Django Native requires **Python 3.10+**.

### Base install (project creation, inspection, planning)

```bash
pip install django-native
```

### With compilation support (adds Nuitka)

```bash
pip install "django-native[compile]"
```

Compilation additionally requires a **C/C++ toolchain** on your system:

- **Windows** — Visual Studio Build Tools (MSVC) or MinGW-w64.
- **Linux** — `gcc` / `clang` and `python3-dev`.
- **macOS** — Xcode Command Line Tools.

Run `django-native doctor` to verify all prerequisites.

### With uv (recommended for development)

```bash
uv add django-native
# or:
uv pip install django-native
```

---

## Quick start

```bash
# 1. Create a new Django project
django-native init inventory
cd inventory

# 2. Run it normally — nothing about your Django project has changed
python manage.py runserver

# 3. Inspect what Django Native sees
django-native inspect

# 4. Produce a build plan (JSON manifest, no compilation)
django-native plan --output build-plan.json

# 5. Compile to a native binary
django-native build

# 6. Package the compiled output with resources
django-native package

# 7. Validate the resulting artifact
django-native test
```

A successful run produces:

```
dist/
└── inventory/
    ├── inventory.exe           # or `inventory` on POSIX
    ├── launcher.py
    ├── resources/
    │   ├── templates/
    │   ├── static/
    │   ├── migrations/
    │   └── translations/
    ├── package-manifest.json
    ├── checksums.txt
    └── data/                   # persistent runtime data
```

---

## The workflow

```
┌─────────────────┐
│  Django project │  python manage.py runserver works today
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  inspect        │  → distributions, imports, apps, resources
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  plan           │  → build-plan.json (versioned, hashable)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  build          │  → native binary (via Nuitka backend)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  package        │  → dist/<app>/ + dist/<app>.zip + checksums
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  test           │  → PASS / FAIL on the *actual artifact*
└─────────────────┘
```

Every stage is **deterministic and inspectable**. The build manifest from `plan` is the contract that `build` and `package` both consume.

---

## CLI reference

```
django-native [OPTIONS] COMMAND [ARGS]...

Commands:
  init NAME           Create a new Django project
  inspect             Inspect the current Django project
  plan                Produce a build manifest without compiling
  build               Compile the current project
  package             Package compiled output into a distributable artifact
  test                Validate the packaged application
  doctor              Check the local environment
  config              Show the effective configuration
  clean               Remove build artifacts

  backend list        List available compiler backends
  plugin list         List installed plugins

Options:
  -V, --version       Show version and exit
  -h, --help          Show this message and exit
```

### Common options

| Flag | Applies to | Purpose |
|---|---|---|
| `--json` | `inspect`, `plan` | Emit machine-readable JSON |
| `--output PATH` | `plan` | Write the manifest to a file |
| `--directory PATH` | `init` | Create the project inside `PATH` |
| `--force` | `init` | Allow creating inside a non-empty directory |

---

## Django management command

The same underlying services are exposed as a Django management command, so you can run Django Native operations without leaving `manage.py`:

```bash
python manage.py native inspect
python manage.py native plan --output build-plan.json
python manage.py native build
python manage.py native package
python manage.py native test
```

Enable the command by adding `django_native.django_app` to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    # …
    "django_native.django_app",
]
```

Both interfaces call the same `django_native.application` services. There is no behavioural drift between the CLI and the management command.

---

## Configuration

Configuration lives in `django-native.toml` at the project root. It is generated by `django-native init` and validated on every command.

```toml
[project]
name = "inventory"
settings = "inventory.settings"

[compiler]
backend = "nuitka"
mode = "standalone"

[build]
output = "dist"
clean = true
jobs = 4

[target]
platform = "native"
architecture = "native"

[resources]
collect_static = true
include_templates = true
include_migrations = true
include_translations = true

[runtime]
profile = "local"
host = "127.0.0.1"
port = 8000
open_browser = true
migrations_on_startup = false

[database]
strategy = "persistent"

[analysis]
strict = false
```

### Precedence

When the same value is defined in multiple places, the highest wins:

1. **Explicit CLI arguments** — `--output dist2`, etc.
2. **Environment overrides** — `DJANGO_NATIVE_RUNTIME_PORT=9000`
3. **Project configuration** — `django-native.toml`
4. **Built-in defaults**

### Environment override format

```
DJANGO_NATIVE_<SECTION>_<FIELD>=value
```

Examples:

```bash
export DJANGO_NATIVE_RUNTIME_PORT=9000
export DJANGO_NATIVE_COMPILER_MODE=onefile
export DJANGO_NATIVE_BUILD_CLEAN=false
```

Booleans accept `1`, `0`, `true`, `false`, `yes`, `no`, `on`, `off`.

---

## Build manifest

`django-native plan` produces a **versioned, hashable JSON document** describing exactly what will be built. It is the contract between analysis and compilation.

```json
{
  "schema_version": "1.0",
  "project": {
    "name": "inventory",
    "settings": "inventory.settings",
    "package": "inventory"
  },
  "environment": {
    "python": "3.12.4",
    "platform": "linux",
    "platform_name": "linux",
    "architecture": "x86_64"
  },
  "compiler": {
    "backend": "nuitka",
    "mode": "standalone"
  },
  "resources": {
    "templates": true,
    "static": true,
    "migrations": true,
    "translations": true,
    "counts": { "templates": 12, "static": 45, "migrations": 8, "translations": 2 }
  },
  "runtime": {
    "profile": "local",
    "host": "127.0.0.1",
    "port": 8000,
    "database": "persistent"
  },
  "analysis": {
    "distributions": 18,
    "dynamic_imports": ["inventory.plugins.optional"],
    "missing": [],
    "installed_apps": ["inventory", "accounts", "products"]
  },
  "created_at": "2026-01-15T10:42:11+00:00",
  "plan_hash": "sha256:9f3a8e…",
  "status": "planned"
}
```

The `plan_hash` is computed over the canonical JSON serialisation. Two runs of `plan` on the same project produce the same hash — which means build caching, CI diffing, and reproducibility reports are all free.

---

## Runtime profiles

A profile is a **preset**, not hidden configuration. Every value can be overridden per project.

| Profile | Bind | Browser | Migrations | Typical use |
|---|---|---|---|---|
| `local` | `127.0.0.1` | opens | manual | Desktop-like apps |
| `server` | `0.0.0.0` | never | manual (recommended: pre-deploy) | VPS / cloud deployment |
| `portable` | `127.0.0.1` | optional | on first start | USB / offline / air-gapped |

Persistent data — SQLite databases, uploaded media, logs, runtime state — **always** lives outside any temporary extraction directory:

```
<package>/data/
```

This makes upgrades safe: replace the executable, keep the data.

---

## Compiler backends

Django Native ships with a **Nuitka backend** by default. Backends implement a documented interface:

```python
class CompilerBackend(ABC):
    name: str

    @abstractmethod
    def check_environment(self) -> BackendCheckResult: ...

    @abstractmethod
    def get_version(self) -> str | None: ...

    @abstractmethod
    def compile(self, build_plan: BuildManifest, project_root: Path) -> CompileResult: ...
```

Backends are discovered via Python entry points:

```toml
[project.entry-points."django_native.backends"]
nuitka = "django_native.backends.nuitka:NuitkaBackend"
```

This means third-party backends (alternative compilers, remote build services, containerised builds) can be installed like any Python package — no forking Django Native required.

---

## Plugin system

Django Native exposes four extension points:

| Entry point group | Extension type |
|---|---|
| `django_native.backends` | Compiler backends |
| `django_native.resources` | Specialised resource handlers |
| `django_native.runtimes` | Custom runtime profiles and launchers |
| `django_native.packagers` | Packaging adapters (installers, archives, containers) |

Plugins are **opt-in, version-checked, and isolated**. `django-native plugin list` reports all installed plugins and their entry points.

See the plugin development guide (in `docs/plugins.md`) for the full contract and a working example.

---

## Compatibility

### Supported Python versions

- 3.10
- 3.11
- 3.12
- 3.13

### Supported Django versions

- 4.2 LTS
- 5.0
- 5.1
- 5.2

### Supported platforms

| Platform | Status |
|---|---|
| Linux x86_64 | ✅ Tested |
| Linux arm64 | ✅ Tested |
| macOS x86_64 | ✅ Tested |
| macOS arm64 | ✅ Tested |
| Windows x86_64 | ✅ Tested |
| Windows arm64 | ⚗️ Experimental |

### Known limitations

These are **reported explicitly** by `inspect` and `plan`, never hidden:

- **Dynamic imports with non-literal arguments** cannot be statically resolved. They are listed in the build manifest under `analysis.dynamic_imports` and must be added to `analysis.include` in the configuration.
- **Native C extensions** from third-party packages may require additional packaging rules. The Nuitka backend reports these as it encounters them.
- **Cross-compilation** is not supported. Django Native builds for the host platform only. Cross-platform binaries must be built on each target.
- **Application migrations of production databases** are never run silently. `migrations_on_startup` defaults to `false` for a reason.
- **Media files** are treated as runtime data, not bundled resources.

If your application falls outside the scope, `django-native inspect` tells you *before* you spend 20 minutes waiting for a compiler.

---

## Project status

Django Native is currently at **0.2.0**, focused on **project creation, intelligence, and build planning**. The compilation pipeline is implemented and being hardened against real-world applications.

| Version | Focus | State |
|---|---|---|
| 0.1.0 | Installable package, CLI skeleton | ✅ Released |
| **0.2.0** | **Init, inspect, plan — first real milestone** | **🚧 Current** |
| 0.3.0 | Compilation pipeline hardening | ⏳ Planned |
| 0.4.0 | Runtime and packaging | ⏳ Planned |
| 0.5.0 | Validation and reporting | ⏳ Planned |
| 0.6.0 | Plugin and extension interfaces | ⏳ Planned |
| 0.8.0 | Expanded platform support | ⏳ Planned |
| **1.0.0** | **Stable public API** | ⏳ Planned |

The distinction between *designed* and *implemented* matters. A component is only marked complete when its acceptance tests pass in CI — not when the code exists.

---

## Development

Django Native uses **[uv](https://docs.astral.sh/uv/)** for environment management, building, and publishing.

### Set up a development environment

```bash
git clone https://github.com/django-native/django-native.git
cd django-native
uv sync --extra dev
```

This creates `.venv/` with all runtime and development dependencies.

### Run tests

```bash
uv run pytest -q                # all tests
uv run pytest -q tests/unit     # unit tests only
uv run pytest -q -k planning    # targeted
```

### Lint and type-check

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src/django_native
```

### Build distributions

```bash
uv run python scripts/build.py
```

Produces `dist/django_native-X.Y.Z-py3-none-any.whl`, `dist/django_native-X.Y.Z.tar.gz`, and a `BUILD-REPORT.txt` with checksums.

### Run the compatibility matrix

```bash
uv run python scripts/compatibility.py                    # full matrix
uv run python scripts/compatibility.py --list             # plan only
uv run python scripts/compatibility.py --python 3.12 --django 5.2
uv run python scripts/compatibility.py --json compat.json
```

Each cell runs in an **isolated `uv` environment** — your project `.venv` is never touched.

### Release

```bash
uv run python scripts/release.py --dry-run    # verify everything without publishing
uv run python scripts/release.py --test       # publish to TestPyPI
uv run python scripts/release.py --confirm    # publish to PyPI and tag
```

`--dry-run`, `--test`, and `--confirm` cover the three release modes. `--ci` runs non-interactively (used by the `release.yml` GitHub Actions workflow).

---

## Architecture

Django Native is organised as a set of **cooperating subsystems**, each with a single responsibility and a documented interface.

```
┌──────────────────────────────────────────────────────────┐
│                       CLI (click)                        │
│  ┌────────────────────────────────────────────────────┐  │
│  │      Django management command (manage.py native)  │  │
│  └────────────────────────────────────────────────────┘  │
└──────────────────────────┬───────────────────────────────┘
                           │ both call
                           ▼
┌──────────────────────────────────────────────────────────┐
│              Application services (orchestration)        │
└──────────────────────────┬───────────────────────────────┘
                           │
       ┌───────────────────┼───────────────────┬───────────┐
       ▼                   ▼                   ▼           ▼
  ┌─────────┐        ┌───────────┐        ┌────────┐   ┌────────┐
  │ project │        │ analysis  │        │planning│   │environ-│
  │ (disco- │        │ (imports, │        │(mani-  │   │ments   │
  │  very)  │        │ resources)│        │ fest)  │   │        │
  └─────────┘        └───────────┘        └────────┘   └────────┘
                           │                   │
                           ▼                   ▼
                     ┌───────────┐      ┌────────────┐
                     │ backends  │◄─────│  compiler  │
                     │  (Nuitka) │      │  registry  │
                     └─────┬─────┘      └────────────┘
                           │
                ┌──────────┼──────────┐
                ▼          ▼          ▼
          ┌─────────┐ ┌────────┐ ┌──────────┐
          │ runtime │ │package │ │validation│
          │launcher │ │assembly│ │  (report)│
          └─────────┘ └────────┘ └──────────┘
```

### Source layout

```
src/django_native/
├── cli/                # click-based CLI
├── application/        # shared orchestration services
├── configuration/      # TOML loading, validation, precedence
├── project/            # project scaffolding and discovery
├── analysis/           # imports, distributions, resources
├── planning/           # build manifest generation
├── environments/       # build environment detection
├── backends/           # compiler backend interface + Nuitka
├── resources/          # resource collection helpers
├── runtime/            # launcher generation
├── packaging/          # artifact assembly
├── validation/         # artifact validation
├── diagnostics/        # structured errors and reports
├── plugins/            # entry-point discovery
└── django_app/         # Django management command bridge
```

Every module has a test file under `tests/unit/` or `tests/integration/`. Coverage is enforced in CI.

---

## Contributing

Contributions are welcome. Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) before opening a pull request.

High-level expectations:

- **Commits** follow Conventional Commits (`feat:`, `fix:`, `docs:`…).
- **PRs** must pass `tests`, `lint`, and `security` workflows.
- **New features** require tests and a changelog entry.
- **Breaking changes** require a design discussion issue first.
- **Documentation** is part of the deliverable, not an afterthought.

By participating, you agree to abide by the [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

### Good first issues

Look for the [`good first issue`](https://github.com/django-native/django-native/labels/good%20first%20issue) label. Documentation improvements, additional example projects, and compatibility reports from real applications are especially valuable.

### Reporting a compatibility issue

If your Django project fails to compile, that's a bug in Django Native. Open an issue with:

1. The output of `django-native inspect --json`
2. The output of `django-native plan --json`
3. The failing `django-native build` log
4. The relevant parts of `django-native.toml`

This gives maintainers enough to reproduce the problem without asking twice.

---

## Security

Please **do not** open public issues for security problems. See [`SECURITY.md`](SECURITY.md) for the disclosure process.

Highlights of the security model:

- **Build inputs are validated** — paths, settings, and manifests are checked before they touch the filesystem or subprocess calls.
- **Subprocesses use argument lists** — never string-interpolated shell commands.
- **Project configuration is read, not executed** — `django-native.toml` is parsed as data.
- **Packages ship with checksums** — every artifact includes `checksums.txt` and `package-manifest.json`.
- **Secrets are never bundled** — `.env`, credentials, and development configs are excluded from packages by default.
- **Publishing uses trusted publishing** — PyPI releases go through GitHub Actions OIDC, not long-lived API tokens.

---

## License

Django Native is released under the [MIT License](LICENSE).

Django is licensed under the BSD 3-Clause License. Nuitka is licensed under the Apache License 2.0. Django Native preserves and redistributes nothing that would alter those terms; compiled applications remain subject to the licences of the packages they include. See `SECURITY.md` and the documentation site for the full licensing review.

---

<p align="center">
  <strong>Django Native</strong> — Build Django. Compile. Package. Distribute.
  <br>
  <sub>Made with care by the Django Native contributors.</sub>
</p>
```