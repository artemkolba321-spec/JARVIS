# Contributing to JARVIS

Thank you for your interest in contributing to JARVIS! This document describes the workflow and conventions used to keep development understandable, reviewable, and safe.

By participating, you agree to communicate respectfully and focus discussion on the code and the problem being solved.

## 1. Before you start

- Search existing issues and pull requests before starting substantial work.
- For a large feature or architectural change, open an issue or discussion first so the approach can be agreed on.
- Keep changes focused. A pull request should solve one problem or introduce one coherent feature.
- Do not include unrelated formatting changes or generated build output.

## 2. Branch naming

Create a short, descriptive branch from the current `main` branch. Use lowercase words separated by hyphens.

| Branch prefix | Use |
|---|---|
| `feature/` | New functionality |
| `fix/` | Bug fixes |
| `improve/` | Improvements to existing behavior or performance |
| `docs/` | Documentation-only changes |
| `refactor/` | Internal restructuring without intended behavior changes |
| `test/` | Tests and test infrastructure |
| `ci/` | CI/CD and GitHub Actions changes |

Examples:

```text
feature/voice-settings
fix/windows-archive-layout
improve/startup-performance
docs/installation-guide
refactor/platform-adapter
test/android-build-checks
ci/release-workflow
```

Avoid vague names such as `updates`, `stuff`, or `my-branch`.

## 3. Commit message format

Use a short imperative description and one of the following prefixes:

```text
<type>: <short description>
```

If useful, add a scope:

```text
<type>(<scope>): <short description>
```

Supported types:

| Type | Meaning | Example |
|---|---|---|
| `feat` | Add a user-facing feature | `feat: add voice settings` |
| `fix` | Fix incorrect behavior | `fix: handle missing microphone` |
| `improve` | Improve existing behavior or usability | `improve: simplify settings layout` |
| `perf` | Improve performance or resource usage | `perf: reduce startup time` |
| `docs` | Documentation changes | `docs: explain Windows installation` |
| `refactor` | Internal code change without intended behavior change | `refactor: isolate audio backend` |
| `test` | Add or update tests | `test: cover platform detection` |
| `build` | Build system or dependency changes | `build: pin deployment tool version` |
| `ci` | CI/CD workflow changes | `ci: cache Android toolchain` |
| `chore` | Maintenance that does not fit another type | `chore: update ignore rules` |

Examples:

```text
feat(agent): add web page summaries
fix(windows): resolve bundled resource path
improve(audio): make wake-word feedback clearer
perf(android): reduce application startup work
docs: update quick-start instructions
```

### Release-note categories

The automated release-note generator uses these commit prefixes:

- `feat:` → **Added**
- `fix:` → **Fixed**
- `improve:` and `perf:` → **Improved**

Other commit types are not included in those three user-facing sections. If the release workflow changes, keep this mapping in sync with this document.

## 4. Code rules

### General

- Prefer clear, readable code over clever or overly compact implementations.
- Keep functions and classes focused on one responsibility.
- Use descriptive names for variables, functions, classes, and files.
- Follow the existing Python style and surrounding code conventions.
- Add or update docstrings when behavior or public interfaces are not self-explanatory.
- Avoid unnecessary dependencies. Explain why a new dependency is needed.
- Handle expected errors explicitly; do not silently swallow exceptions.
- Do not claim an operation succeeded unless its result has been checked.
- Keep platform-specific code in the platform adapter or the appropriate platform-specific module rather than scattering OS checks throughout the application.
- Preserve compatibility across supported platforms when changing shared code.

### Python

- Use Python 3.11-compatible syntax for code that participates in the release build.
- Prefer the standard library when it is sufficient.
- Keep imports organized and remove unused imports.
- Use `pathlib` for filesystem paths where practical.
- Avoid hard-coded machine-specific paths.
- Do not use broad `except Exception` blocks unless there is a clear boundary where the exception is logged and handled safely.
- Keep long-running or blocking work off the GUI thread.
- Communicate with the Qt interface through the established signals/threading patterns.

### QML and interface

- Keep UI components consistent with the existing JARVIS design.
- Use clear object and property names.
- Avoid putting business logic in QML when it belongs in Python.
- Check that UI changes remain usable at the supported desktop/mobile sizes.
- Ensure controls have meaningful labels and accessible interaction states.

### Platform-specific behavior

- Check platform capabilities instead of assuming that a command or service exists.
- Do not invoke Linux-only commands on Windows or desktop shell commands on Android.
- Keep Android permissions and filesystem access as narrow as possible.
- Provide a clear unsupported-platform response instead of silently attempting an unavailable operation.

### Security and user data

- Never commit passwords, API keys, access tokens, private URLs, personal data, or local configuration containing secrets.
- Do not weaken file-access restrictions or command validation without a clear security rationale.
- Treat web pages, downloaded files, and model-generated commands as untrusted.
- Destructive file operations and system changes must be explicit and carefully guarded.
- Do not add hidden microphone recording, background data collection, or undisclosed network requests.
- Do not ask users to disable antivirus or operating-system security protections to run a build.

## 5. Tests and validation

Before opening a pull request:

1. Run the relevant tests for the code you changed.
2. Run Python syntax checks for modified Python modules.
3. Check QML files when changing the interface.
4. Verify platform-specific behavior where practical.
5. Update documentation and configuration examples if behavior changed.
6. Review the final diff and remove temporary files, local build output, and secrets.

The repository's GitHub Actions workflows also validate and build the supported release targets. A green CI run is required before merging changes that affect the release pipeline.

Do not claim that a platform was tested if you only inspected the code or ran a different platform's tests. State any untested platforms clearly in the pull request.

## 6. Pull requests

A good pull request should include:

- A concise title using the commit convention where practical.
- What changed and why.
- How the change was tested.
- Screenshots or a short recording for visible UI changes, when useful.
- Known limitations and platforms that were not tested.

Keep pull requests focused and respond constructively to review feedback. Do not force-push over a reviewer's work or resolve review threads without addressing the underlying concern.

## 7. Conduct

- Be respectful, patient, and constructive.
- Critique code and ideas, not people.
- Explain disagreements with technical reasoning.
- Accept that maintainers may request changes or decline a contribution.
- Do not spam issues, pull requests, discussions, or maintainers.
- Do not publish another person's private information or credentials.
- Report security issues privately to the repository maintainer rather than posting exploitable details in a public issue.

## 8. Questions

For bugs and feature requests, use the repository's GitHub Issues. For broader design discussions, use GitHub Discussions if enabled.

Thank you for helping improve JARVIS!
