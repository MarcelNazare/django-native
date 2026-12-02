# Security Policy

Django Native is a build and packaging toolkit. It compiles Django applications, assembles distributable artifacts, and publishes the toolkit itself to PyPI. This creates three distinct security surfaces:

1. **The toolkit** — the `django-native` package you install.
2. **The build pipeline** — the code that runs on your machine when you execute `django-native build` and `django-native package`.
3. **The artifacts** — the compiled applications you produce and distribute.

This document defines the disclosure process for all three, describes the security model, and sets expectations for what constitutes a vulnerability versus intended behaviour.

---

## Table of contents

- [Supported versions](#supported-versions)
- [Reporting a vulnerability](#reporting-a-vulnerability)
- [What to expect](#what-to-expect)
- [Scope](#scope)
- [Security model](#security-model)
- [Build pipeline security](#build-pipeline-security)
- [Packaging and artifact security](#packaging-and-artifact-security)
- [Supply-chain security](#supply-chain-security)
- [Publishing security](#publishing-security)
- [Licensing and compliance](#licensing-and-compliance)
- [Hardening recommendations](#hardening-recommendations)
- [Known limitations](#known-limitations)
- [Security hall of fame](#security-hall-of-fame)

---

## Supported versions

Only the latest minor release of each supported major line receives security updates.

| Version | Supported | Notes |
|---------|-----------|-------|
| `0.2.x` | ✅ | Current development line |
| `0.1.x` | ⚠️ Critical fixes only | Superseded by 0.2.0 |
| `< 0.1` | ❌ | Pre-release, unsupported |

Once Django Native reaches `1.0.0`, the policy will extend to support the **current major** and **previous major** for a minimum of 12 months. Patch releases for security fixes are issued as `X.Y.Z+1` and are **always** accompanied by a changelog entry referencing the CVE or advisory identifier.

If you are running an unsupported version, the recommended action is always to upgrade to the latest release.

---

## Reporting a vulnerability

**Please do not open a public GitHub issue for security problems.**

Public issues are visible to everyone — including people who may want to exploit the vulnerability — before a fix is available. Use one of the private channels below.

### Preferred: GitHub Security Advisories

Report via the [**Security → Advisories**](https://github.com/django-native/django-native/security/advisories/new) tab on the repository. This gives you:

- End-to-end encrypted communication with maintainers.
- A private fork you can collaborate in if you want to contribute a fix.
- Automatic CVE request at the right time.
- A public advisory page published once a fix ships.

### Alternative: Email

If you cannot use GitHub Advisories, email **security@django-native.dev**. Encrypt with our PGP key (fingerprint published in the repository under `.well-known/security.txt`) if the report contains proof-of-concept code or other sensitive material.

### What to include

A good report lets a maintainer reproduce the issue without asking follow-up questions. Please include:

1. **Django Native version** — `django-native --version`
2. **Python version and operating system** — `django-native doctor` output is ideal
3. **Minimal reproduction** — a `django-native.toml` plus the smallest possible Django project that triggers the issue
4. **Steps to reproduce** — exact commands, in order
5. **Observed behaviour** — what happens
6. **Expected behaviour** — what should happen instead
7. **Impact assessment** — your view of the severity and who is affected
8. **Suggested fix** — optional, but deeply appreciated

If you have found a vulnerability in a **compiled artifact** rather than in the toolkit, please also state:

- The compiler backend and version used (`django-native backend list`)
- The build manifest (`django-native plan --json`)
- Whether the issue reproduces when built from a different machine

### What *not* to include

- Don't attach production credentials, API keys, or real user data. Redact anything sensitive.
- Don't publicly discuss the vulnerability on social media, forums, or in Django issues before a fix ships.
- Don't test the vulnerability against systems you do not own.

---

## What to expect

| Step | Timeline |
|------|----------|
| Acknowledgement of receipt | Within **72 hours** |
| Initial severity assessment | Within **7 days** |
| Fix developed and tested | Depends on severity — see below |
| Coordinated disclosure | **90 days** after the initial report, or sooner if a fix is ready |

### Severity tiers

We use the [CVSS v3.1](https://www.first.org/cvss/v3.1/specification-document) framework to classify findings. Response targets are aligned with severity:

| Severity | Target fix window | Examples |
|----------|------------------|----------|
| **Critical** | 7 days | Remote code execution via malicious manifest; supply-chain compromise of the PyPI package |
| **High** | 30 days | Path traversal in packaging that overwrites arbitrary files; secret leakage into artifacts |
| **Medium** | 60 days | Denial of service in the build pipeline; validation bypass that reports PASS on a broken artifact |
| **Low** | Next minor | Minor information disclosure in error messages; hardening improvements |

We may adjust the timeline for particularly complex issues. If so, we will tell you *why* and *when* to expect a fix — not leave you guessing.

### Communication

We will keep you informed at each stage:

- **Acknowledgement** — you know the report has been received.
- **Triage** — you know the assessed severity and expected timeline.
- **Fix ready for review** — you get a chance to verify the fix addresses your concern.
- **Release** — you know when the fix is published and can plan your own disclosure.

You will be **credited in the advisory** unless you explicitly ask to remain anonymous.

---

## Scope

### In scope

The following are treated as security vulnerabilities in Django Native:

**Toolkit-level issues**
- Code execution triggered by reading `django-native.toml` or any manifest.
- Code execution triggered by a plugin or backend name supplied in configuration.
- Path traversal that allows `django-native package` to write outside the output directory.
- Unvalidated subprocess invocation allowing command injection.
- Symlink attacks during packaging or resource collection.
- Crash-triggering inputs that leave partial state on disk.

**Build pipeline issues**
- Compilation that silently omits a declared resource (leading to a broken artifact that reports as healthy).
- Validation that reports `PASS` on an artifact that cannot actually start.
- Environmental leakage — reading `.env`, `.git`, or `~/.netrc` during a build when the user has not opted in.

**Packaging and artifact issues**
- Inclusion of secrets (`.env`, `credentials.json`, private keys) in packaged artifacts without explicit opt-in.
- Incorrect checksums that allow tampered artifacts to pass validation.
- Extraction that allows a malicious `.zip` to write outside the target directory.

**Supply-chain issues**
- Compromised dependencies in the published `django-native` package.
- Vulnerabilities in the PyPI publication workflow that could allow an attacker to publish a malicious release.
- Tampering with GitHub Actions workflows that affects release integrity.

### Out of scope

The following are **not** treated as vulnerabilities in Django Native — but we still want to hear about them, because they may be excellent documentation improvements or feature requests:

- Vulnerabilities in **Django itself** — report those to the [Django Security Team](https://www.djangoproject.com/security/).
- Vulnerabilities in **Nuitka** or in any **third-party package** used by a compiled application — report those upstream; we will incorporate their fixes.
- Vulnerabilities in **your application's own code** — Django Native cannot protect an application from its own logic bugs.
- The fact that a **compiled binary can be reverse-engineered** — this is inherent to the technology. Compilation raises the cost of reverse engineering; it does not prevent it.
- **Lack of code signing by default** — signing requires infrastructure and trust anchors that the user must supply. See [Hardening recommendations](#hardening-recommendations).
- **Cross-compilation producing native binaries** — Django Native does not cross-compile. Building for another platform requires running the build on that platform.
- **Django's security settings** — Django Native does not modify `DEBUG`, `ALLOWED_HOSTS`, `SECRET_KEY`, or any other Django setting. If your compiled application has `DEBUG=True`, that's your project's settings, not Django Native's behaviour.
- **Reports that require an attacker to already control the build machine** — if an adversary can execute arbitrary code as your user, they don't need Django Native to compromise your build.
- **Social engineering** — reports like "an attacker could convince you to install a malicious plugin" are noted, but plugins are opt-in and clearly named.
- **Automated scanner output** with no reproduction steps and no impact analysis.

### Coordinating with upstream

If your report concerns a vulnerability in a dependency, we will:

1. Confirm whether the issue can be triggered through Django Native's usage of that dependency.
2. Coordinate with the upstream maintainers if a fix is needed there.
3. Publish our own advisory noting the dependency version range and the required upgrade.

We ask that you *also* report to the upstream project directly if the vulnerability exists independently of Django Native.

---

## Security model

Django Native is designed around three principles:

### 1. Configuration is data, not code

`django-native.toml` is parsed with a strict TOML parser. It is **never** executed as Python. Values are validated against a schema before being used. This means:

- A malicious `django-native.toml` cannot execute arbitrary code during `inspect`, `plan`, `build`, or `package`.
- Unknown keys are preserved but never handed to an `eval`, `exec`, or `__import__` path.
- Environment overrides (`DJANGO_NATIVE_*`) are parsed with type coercion against the known field type — an invalid value raises a diagnostic, it does not silently pass through.

The one deliberate exception is `analysis.include.modules` and `analysis.exclude.modules`, which name modules by string. These strings are used to construct import-analysis filters — they are not imported at analysis time, and they are only used as include/exclude markers passed to the compiler backend.

### 2. Subprocesses use argument lists

Every invocation of an external tool (`nuitka`, `git`, `git tag`, `git push`, `uv build`, `uv publish`) uses `subprocess.run` with a list of arguments, never a shell string. This eliminates shell injection as a class.

```python
# Correct — used throughout Django Native
subprocess.run(["nuitka", "--standalone", str(entry)], check=True)

# Never used
subprocess.run(f"nuitka --standalone {entry}", shell=True)
```

If you find a code path that constructs a shell string from user input, that is a **High**-severity vulnerability. Report it.

### 3. The blast radius is the project directory

Django Native writes to:

- The project root (for `init`, and for reading configuration).
- `dist/` (or the configured `build.output`) for compiled artifacts.
- A temporary directory under the platform's temp root for build intermediates.

It does **not**:

- Modify your Django settings or source files.
- Install Python packages into your current environment (beyond the optional `[compile]` extra, which installs Nuitka into the venv — this is expected behaviour, documented in the install guide).
- Modify your shell environment permanently.
- Write to `~/.config`, `~/.local`, or user-level directories outside the project tree.

If you find that Django Native writes outside these boundaries, that is at minimum a **Medium**-severity issue.

---

## Build pipeline security

### Environment isolation

Django Native is designed to be usable within an isolated environment. Recommended practice:

- Run builds inside a virtual environment (`uv sync`, `python -m venv`, or a container).
- Pin dependencies with `uv.lock` or `pip-compile` if you need reproducible builds.
- Do not run `django-native build` as **root** or under an account with elevated privileges.
- Do not run `django-native build` on a machine that holds production secrets unless the build is containerised.

### Subprocess hardening

The compiler backend interface is deliberately narrow:

```python
def compile(self, build_plan: BuildManifest, project_root: Path) -> CompileResult: ...
```

Backends receive a validated `BuildManifest` (all fields already schema-checked) and a project root path. They cannot receive raw user strings from the TOML without going through validation. This is a deliberate architectural constraint: it prevents a compromised or buggy backend from accidentally interpolating unvalidated input into a subprocess command.

### Log redaction

Django Native's logs are scanned for common secret patterns before being written. Specifically:

- Values matching `AWS_*`, `GITHUB_TOKEN`, `PYPI_*_TOKEN`, and `UV_PUBLISH_TOKEN` environment variables are redacted.
- The `Authorization` HTTP header format is redacted if it appears in subprocess output.
- `.env` file contents are never echoed in error messages.

**This redaction is best-effort.** Do not rely on it to prevent secrets from appearing in logs. If a build log will be shared publicly (e.g., in a CI artifact or a bug report), always review it manually before sharing.

### Temporary file hygiene

Compiled intermediates are written under a per-invocation temporary directory created by `tempfile.mkdtemp`, with restrictive permissions (`0o700` on POSIX). The directory is removed on both success and failure paths.

If a build crashes with a `SIGKILL` or the machine loses power, the temporary directory may survive. It never contains credentials, but it may contain compiled binaries derived from your source. Standard temp-directory cleanup tools will remove it.

---

## Packaging and artifact security

### What is included in packages

The packaging pipeline copies resources **from** the project **into** the artifact. It uses a controlled set of source locations:

- `templates/` directories within the project tree.
- `static/` directories within the project tree.
- `migrations/` directories within the project tree.
- `locale/` directories within the project tree.
- The compiled binary output of the compiler backend.
- A generated `launcher.py`, `package-manifest.json`, and `checksums.txt`.

**Everything else is excluded by default.** This includes:

- `.env`, `.env.*`, `*.env` files.
- `.git/`, `.github/`, `.vscode/`, `.idea/` directories.
- `requirements-dev.txt`, `requirements-test.txt`, `requirements-*.txt` (only `requirements.txt` is included for documentation).
- `node_modules/`, `venv/`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`.
- Any file matching common secret patterns: `*.pem`, `*.key`, `id_rsa*`, `credentials.json`, `service-account*.json`.

If you need to include a file that is excluded by default, add it explicitly under `resources.include` in configuration. You can also inspect what a package will contain with:

```bash
django-native package --dry-run   # not yet implemented; tracked in roadmap
```

For the current release, run `django-native plan --json` and inspect the `resources` section, then check `dist/<app>/` after packaging to see the actual contents.

### Integrity

Every packaged artifact includes:

- `package-manifest.json` — the full build manifest that produced it.
- `checksums.txt` — SHA-256 checksums of every file in the package.
- `BUILD-REPORT.txt` — build environment, timestamps, and artifact checksums.

To verify an artifact after transport:

```bash
sha256sum -c checksums.txt
```

If any file fails the check, **do not deploy the artifact**. Rebuild from source.

### Path traversal protection

Resource collection resolves every source path to its real path (`Path.resolve()`) and verifies that the resolved path is still within the project root. Symlinks that point outside the project tree are logged as warnings and **not followed**.

This is a deliberate trade-off: it is possible to construct a project where a legitimate resource is a symlink to an external directory. Django Native reports these in `inspect` output under `resources.warnings`. Users who genuinely need to include external files should copy them into the project tree, or add the source directory explicitly under `resources.include_paths` (planned feature; tracked in the roadmap).

### Validation, not trust

`django-native test` runs the packaged artifact and asserts that it starts, responds on the configured port, and shuts down cleanly. This is a **defence in depth** measure — it does not replace the need to test your application, but it does ensure the artifact you are about to deploy is not silently broken.

A "successful" exit code from the compiler is **not** considered proof that the artifact works. If you find a case where `django-native test` reports `PASS` on an artifact that does not run, that is a **High**-severity vulnerability.

---

## Supply-chain security

### Dependencies

Django Native has a deliberately **small runtime dependency footprint**:

- `click` — CLI framework.
- `tomli` — TOML parser backport (Python < 3.11 only; stdlib `tomllib` used on 3.11+).

Compilation support (`[compile]` extra) adds:

- `nuitka` — the compiler backend.
- `ordered-set` — a Nuitka runtime dependency.
- `zstandard` — Nuitka compression.

Development dependencies (`[dev]` extra) are never part of the runtime install and are not installed on user systems.

### Auditing

Every CI run executes:

- **`pip-audit --strict`** — fails the build if any dependency has a known CVE.
- **`dependency-review`** — on every pull request, fails the build if a new dependency is introduced with a high-severity known vulnerability.
- **CodeQL** — static analysis of the toolkit's Python code.
- **Ruff** — with the security-focused rule set (bandit-style checks included).

Weekly scheduled runs of the security workflow catch CVEs that are disclosed **after** a commit lands. When such a CVE is found, the next patch release includes the fix regardless of whether it was reported by an external researcher.

### Lock file discipline

The repository uses `uv` and maintains a lock file (`uv.lock`). CI installs from the lock file. Local development uses `uv sync`, which also respects the lock.

When reporting a vulnerability, if you believe the root cause is a specific dependency version, note it explicitly — it accelerates triage considerably.

---

## Publishing security

### Trusted publishing

Releases to PyPI and TestPyPI are published exclusively via **GitHub Actions with trusted publishing (OIDC)**. This means:

- There is **no `PYPI_API_TOKEN` stored in the repository or in secrets**.
- Publishing rights are bound to a specific GitHub workflow (`release.yml`, `testpypi.yml`), environment (`pypi`, `testpypi`), and repository.
- An attacker who compromises a maintainer's laptop cannot publish a malicious release by itself — they would also need access to the protected GitHub workflow, the environment gate, and the maintainer's approval on the environment.
- Every publish is recorded in the PyPI attestation log (when provenance is enabled), giving downstream users a verifiable link from the published artifact back to the exact commit and workflow run that produced it.

### Environment protection

Both PyPI and TestPyPI environments are protected:

| Environment | Approval required | Deployment branches |
|-------------|-------------------|---------------------|
| `pypi` | ✅ Yes — manual reviewer | Tagged refs only (`v*`) |
| `testpypi` | ❌ No | Tagged refs only (`test-*`) or manual dispatch |

A push to `main` **cannot** publish to PyPI. Only an explicit `v*` tag push, followed by a human approval on the `pypi` environment, results in a production release.

### Release verification

Every publish is preceded by the `verify` job, which runs the full test suite including the compatibility matrix. A release that fails any test is not published, regardless of whether the tag exists.

Every release is followed by a check that the package installs cleanly in a fresh environment:

```bash
pip install --index-url https://test.pypi.org/simple/ \
    --extra-index-url https://pypi.org/simple/ django-native==<version>
```

TestPyPI installation is verified before the production publish on every `test-*` tag. If the package cannot install from TestPyPI, it will not be published to PyPI.

### What to do if a malicious release appears

If you ever see a `django-native` release on PyPI that was not produced through the workflow above:

1. **Do not install it.**
2. Report immediately via GitHub Security Advisories (see [Reporting a vulnerability](#reporting-a-vulnerability)) with the subject line `SUSPECTED MALICIOUS RELEASE`.
3. We will, within hours, yank the release from PyPI, revoke the compromised credentials (if any), and publish a security advisory.

If you have already installed a suspected malicious release, assume your environment is compromised and take standard incident response steps (rotate secrets, review recent activity, rebuild from a known-good environment).

---

## Licensing and compliance

Django Native redistributes nothing that would alter the licensing terms of the applications built with it. This section documents the licensing posture so that users can make informed decisions about redistribution.

### Django Native itself

Django Native is released under the **MIT License**. It has no copyleft obligations on the code you write or the applications you compile with it.

### Django

Django is licensed under the **BSD 3-Clause License**. Compiled applications that include Django source code must reproduce Django's licence text in their distribution. Django Native's packaging pipeline includes Django's licence in the packaged `resources/` directory automatically.

### Nuitka

Nuitka is licensed under the **Apache License 2.0**. Nuitka's compilation does not impose any licensing obligation on the compiled output beyond what the compiled code's own licences require. Nuitka's licence text is included in compiled artifacts under `resources/third-party/nuitka/LICENSE.txt`.

### Third-party packages

Any third-party package included in your compiled application retains its own licence. Django Native:

- Does **not** alter third-party package licences.
- Does **not** strip licence files from third-party packages.
- Includes a `THIRD-PARTY-NOTICES.txt` in every package listing every included package and its declared licence.

If you distribute a compiled application to third parties, review `THIRD-PARTY-NOTICES.txt` and any `LICENSE*` files under `resources/third-party/` to ensure your distribution satisfies all upstream licence obligations.

### Native libraries

Native libraries linked into compiled binaries (e.g., `libpq` for PostgreSQL support, `libssl` for HTTPS) are subject to their own licences. Their licences are **not** automatically preserved by Django Native — you are responsible for confirming that your distribution of a compiled application complies with the licence of every native library it links against.

For applications distributed commercially, we recommend reviewing the native library dependency list produced by your compiler backend. Nuitka provides this via `--report`; the Django Native Nuitka backend surfaces it in the build report when the environment supports it.

### Your obligations as a redistributor

Django Native gives you the **tools** to package and distribute. It does not give you the **right** to redistribute any particular package. That right derives from the package's own licence, which you must verify and honour.

---

## Hardening recommendations

Django Native's defaults are reasonable, but production deployments benefit from additional measures. None of the below are required — they are recommendations for users who want defence in depth.

### For builds

- **Build in a container.** Use an ephemeral image (e.g., `python:3.12-slim` plus a C toolchain). This guarantees no untracked dependencies leak into the build.
- **Pin the environment.** Check `uv.lock` (or `pip-compile` output) into source control and verify it in CI.
- **Do not build as root.** Run builds as a non-privileged user with read access to the source tree and write access to the output directory only.
- **Review the manifest.** Before `build`, run `django-native plan --json` and inspect the `analysis` and `resources` sections. If a distribution you didn't expect appears, investigate before compiling.

### For artifacts

- **Verify checksums after transport.** `sha256sum -c checksums.txt` is a one-line check that catches tampering in transit.
- **Sign artifacts.** Django Native does not sign by default — signing requires a trust anchor (PGP, Authenticode, Apple Developer ID, sigstore) that the publisher must supply. If you distribute broadly, wire signing into your packaging pipeline.
- **Test in the deployment environment.** `django-native test` runs on the build machine. A binary that runs on the build machine may fail on a glibc-incompatible server or a Windows Server SKU. Always smoke-test the artifact in a representative target environment.
- **Keep `django-native` up to date.** Compiler backends and packaging logic are the two areas most likely to receive hardening fixes. Subscribe to release notifications from the [GitHub releases page](https://github.com/django-native/django-native/releases).

### For compiled applications

- **Do not set `DEBUG=True` in the packaged artifact.** Django Native does not override Django's `DEBUG` setting. If your settings file has `DEBUG=True`, the compiled artifact will expose detailed stack traces to end users. Use environment-driven settings, and ship with `DEBUG=False`.
- **Set a real `SECRET_KEY`.** Django Native does not generate or manage `SECRET_KEY`. Follow the standard Django guidance: read it from an environment variable or a secrets manager, never from source control.
- **Bind to `127.0.0.1` for local profiles.** The `local` profile binds to `127.0.0.1` by default. Do not change this to `0.0.0.0` unless you intend to expose the application to the network and have configured authentication and TLS accordingly.
- **Never auto-migrate in production.** `migrations_on_startup` defaults to `false`. Keep it that way for server profiles. Run migrations explicitly, as a distinct deployment step, with a backup taken first.
- **Keep data out of the executable directory.** The launcher writes persistent data to `<package>/data/`. If you distribute the artifact as a `.zip`, extract it to a location the application user has write access to, and treat the extraction directory as ephemeral.
- **Consider WSGI/ASGI for server deployments.** The `runserver` command used by the `local` profile is not intended for production. For server deployments, use the `server` profile, which is documented to pair with a WSGI or ASGI server (Gunicorn, Uvicorn) behind a reverse proxy.

---

## Known limitations

The following limitations are **by design** and are documented so that they are not confused with vulnerabilities:

- **No sandboxing of compilation.** When you run `django-native build`, the compiler backend executes with your user's privileges. If you do not trust the code in your project, do not compile it — this is true of any build system.
- **No signature verification of dependencies.** Django Native does not verify PGP signatures of installed packages during a build. It trusts whatever is in your environment. Use `pip-audit` or `uv`'s dependency verification for supply-chain integrity.
- **No protection against malicious plugins.** If you install a third-party plugin named `django_native_evil`, it can execute arbitrary code. Plugins are opt-in and you are expected to review them before installing, just as you would review any Python package. `django-native plugin list` shows every installed plugin — run it periodically and check nothing unexpected has appeared.
- **No protection against compromised PyPI mirrors.** If you install Django Native from a mirror that serves malicious packages, you get malicious Django Native. Use `pip` with hash verification (`--require-hashes`), or verify wheel checksums against PyPI's published hashes.
- **No protection against compromised compiler toolchains.** If your `gcc`, `clang`, or `nuitka` installation has been tampered with, the compiler backend cannot detect this. Verify toolchain integrity on build machines.
- **Redaction is best-effort.** The log redaction described above catches common secret patterns but does not guarantee that no secret ever appears in a log. Review logs before sharing them.
- **Cross-compilation is not supported.** This is documented in the README. Building for Windows on Linux, or vice versa, requires running the build on the target platform (or a containerised equivalent). This is a limitation, not a vulnerability.

If you believe one of the above limitations can be exploited in a way that causes harm beyond the described scope, please **do** report it — the descriptions here are meant to bound the acknowledged risk, not suppress legitimate findings.

---

## Security hall of fame

We are grateful to the following researchers for responsibly disclosing security issues. With their permission, they are credited here.

*No vulnerabilities have been reported at this time.*

<!--
When adding an entry:

| Researcher | Report | CVE / Advisory | Fixed in |
|------------|--------|----------------|----------|
| Jane Doe (@janedoe) | Path traversal in package assembly | GHSA-xxxx-yyyy-zzzz | 0.2.1 |
-->

---

## Questions?

If your question is not covered here:

- **Is this a vulnerability?** Ask via a private GitHub Security Advisory. We will tell you, and if it is not in scope we will point you at the right place (upstream project, documentation, feature request).
- **Is Django Native secure enough for my use case?** Open a discussion on [GitHub Discussions](https://github.com/django-native/django-native/discussions) — this is not a security-sensitive question, and a public answer benefits everyone.
- **How do I report a vulnerability in Django?** See the [Django security policy](https://www.djangoproject.com/security/). Django Native is downstream of Django and cannot fix Django's vulnerabilities on your behalf.

---

<p align="center">
  <sub>
    Django Native's security posture is documented, not assumed.<br>
    Found something that contradicts this document? That's a vulnerability — tell us.
  </sub>
</p>
