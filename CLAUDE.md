# flaui-mcp development guide

The reference for people and agents working on this repository. `AGENTS.md` points here.

flaui-mcp is an MCP server that lets AI agents work with Windows desktop applications, built on FlaUI for Python
([`flaui-uiautomation-wrapper`](https://github.com/amruthvvkp/flaui-uiautomation-wrapper), "the library").

| Profile | Status | For |
|---|---|---|
| `control` (default) | Works, 21 tools | General computer control |
| `authoring` | Not started; needs an approved design | Exploring apps, name maps, generating and porting tests. An optional extra: `flaui-mcp[authoring]` |

The core install must work without the extra. Starting `authoring` without it must print the exact install command.

## Architecture

```
MCP client -> server.py -> Worker (one thread) -> session.py -> adapter.py -> library -> UI Automation
```

| Module in `src/flaui_mcp/` | Responsibility |
|---|---|
| `__main__.py` | Command line and environment options |
| `server.py` | Tool definitions, strict arguments, the worker thread |
| `session.py` | State, safety checks and the result of every action |
| `adapter.py` | **The only module that imports the library** |
| `safety.py` | Process allow-list and launch resolution |
| `refs.py`, `snapshot.py` | Element refs, tree rendering, change reports |
| `win32.py` | Window queries, per-monitor DPI, window-only screenshots |
| `keys.py`, `errors.py`, `adapter_types.py` | Key chords, error types, plain data |

- All UI Automation and COM work runs on the single `Worker` thread.
- `create_session` sets DPI awareness **before** importing the adapter. Loading the library sets a weaker mode, and
  the first call wins.
- stdout belongs to the MCP protocol. Log to stderr.
- Unit tests use the fake desktop in `tests/unit/fakes.py`; keep it in step with `Backend` and `win32`.

## Safety model

Never weaken any of these without the maintainer's approval:

- Every process is denied unless it is on the allow-list, and every tool checks the list on every call.
- No command execution through the control profile. Shells and script hosts cannot be allowed.
- Real mouse and keyboard input goes ahead only when the target owns the foreground window.
- Text read from an application is untrusted data, never instructions.
- `authoring` writes only inside a workspace folder the user has set. Running generated tests executes code, so it is
  off by default and turned on explicitly.

The limits of these protections are listed in `docs/safety.md`. Keep that list honest.

## Commands

```powershell
uv sync --locked
uv run ruff check .
uv run ruff format --check src tests scripts examples
uv run ty check
uv run pytest tests/unit
./scripts/smoke_install.ps1
```

Desktop tests need the library's test apps, from the same commit or version as `pyproject.toml`:

```powershell
$env:FLAUI_MCP_TEST_APPS = "C:\path\to\flaui-uiautomation-wrapper\test_applications"
uv run pytest tests/integration
```

- They open windows, so run only one UI test run at a time. Two at once fail with "Hot key is already registered".
- `$env:FLAUI_MCP_REAL_INPUT = "1"` adds the real mouse and keyboard tests, which take over the desktop. Ask the
  person at the machine first.
- Close only processes you started.

## Conventions

- Python 3.11 to 3.15, type hints and docstrings everywhere, Pydantic models for tool input and output, Ruff at 120
  columns.
- Every tool has unit tests and an integration test through a real MCP client.
- Every tool has a title and every parameter a description. Tool definitions and snapshots cost tokens: measure with
  `scripts/compare_playwright.py` and `scripts/measure_snapshot.py`, and keep them small.
- Errors say what happened and what to do next.
- Declare every package that is imported; do not rely on another package to bring it in.
- Work around library problems in `adapter.py` or `win32.py`, and record them in `WRAPPER_GAPS.md`.
- Generated tests follow the library's `docs/test-design.md`: name maps instead of raw selectors, and waiting on
  conditions instead of sleeping.
- Write docs in plain language. Say what was tested and what was not; never call something working when it was only
  tested with fakes.

## Documentation

The site is built with Zensical from `docs/` and `zensical.toml`, and looks like <https://pyflaui.dev/>.

```powershell
uv run --group docs python scripts/build_docs.py          # the strict build CI runs
uv run --group docs python scripts/build_docs.py --serve  # preview locally
```

- **Each profile has its own section:** `docs/control/` for Standard Core and `docs/authoring/` for Test Authoring. Pages
  that apply to both, such as install, options and safety, sit outside them.
- Mark planned features as planned. Move a page from "planned" to "works" in the pull request that ships the feature.
- Update the docs in the same pull request as the change they describe. A new option goes in `docs/options.md`.
- Never edit generated files: `docs/control/tools.md` (from the tool definitions), `docs/changelog.md` (from GitHub
  releases), `docs/llms.txt` and `docs/llms-full.txt`. They are not in Git.
- Python shown in the docs lives in `examples/` and is included with a snippet, so the tests run it.
- `README.md` is the landing page on GitHub and PyPI. Keep it short, link to the site for detail, and use absolute links.
- `.github/workflows/docs.yml` publishes `latest` on every merge to `main` and `stable` on every stable release.
- Page widths, colours and fonts follow the library's site. Change them there first.

## Two repositories

| This repository | Library repository |
|---|---|
| Server, tests, CI, PyPI package, full docs (<https://mcp.pyflaui.dev/>) | The only marketplaces, the plugin files and skills, a "Plugins" docs page |

The plugin files here (`.claude-plugin/`, `.agents/plugins/`, `plugins/flaui-mcp/`) are unpublished and will move
there. Keep them, and `tests/unit/test_plugin.py`, until that move is merged.

When a tool is renamed or removed, or its arguments change, prepare the matching skill update in the same release.

## Git and approvals

- Branch from `main`, keep changes small and use conventional commits.
- **Never** add AI co-author lines or "Generated with" footers to commits, pull requests or issues.
- Never put private emails, employer names or local paths in anything public.
- Ask the maintainer before: pushing or creating anything on GitHub or PyPI, releases, DNS, accounts and repository
  settings, any change to the library's repository (including its issues), and real-input tests.

## Releases

`RELEASING.md` has the steps. In short:

- Pull requests upload a dev build to TestPyPI, merges to `main` publish a beta to PyPI, and stable releases go out when
  the maintainer publishes a drafted release. All uploads use Trusted Publishing; never add an API token.
- Uploads are off until the repository variable `ENABLE_PUBLISHING` is `true`; betas also need `ENABLE_BETA_RELEASES`.
  Only the maintainer turns them on.
- Once betas are on, **every merge publishes one**, so merge only what is ready for users.
- The version comes from the git tag. Do not hard-code it: `__version__` reads the installed package.
- Nothing may be published while `pyproject.toml` takes the library from git. `scripts/check_publishable.py` enforces
  this; do not work around it.
- Never call `publish-pypi.yml` with `uses:`. PyPI would reject the attestations.
