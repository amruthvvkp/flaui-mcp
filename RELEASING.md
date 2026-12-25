# Releasing

Nothing below is done yet. These steps need a person with the GitHub, PyPI and AppVeyor accounts.

## What runs where

| File | Runs | Does |
|---|---|---|
| `.github/workflows/ci.yml` | push and PR to `main` | Ruff, `ty`, unit tests on Python 3.11-3.15, wheel and sdist, clean-install smoke test |
| `.appveyor.yml` | push to `main` and PRs | Desktop integration tests, including real mouse and keyboard |
| `.github/workflows/publish-testpypi.yml` | PR to `main` | `<version>.dev<run_id>` to TestPyPI |
| `.github/workflows/release-beta.yml` | push to `main` | `v<version>bN` pre-release, then starts the PyPI upload |
| `.github/workflows/release-stable.yml` | by hand | Drafts a stable release |
| `.github/workflows/publish-pypi.yml` | release published, or by hand | Builds a tag and uploads it to PyPI |

There is no Azure pipeline: GitHub Actions covers lint, tests and packaging, and AppVeyor covers the desktop.

## One-time setup

1. **Repository.** Create `amruthvvkp/flaui-mcp` on GitHub with default branch `main` and push.
2. **Environments** (Settings > Environments): create `pypi` and `testpypi`. Optionally require your approval
   on `pypi`.
3. **AppVeyor.** Add the project for the repository; it reads `.appveyor.yml`. Turn on "Rolling builds".
4. **Branch protection** (optional): require the `CI` jobs and `continuous-integration/appveyor/pr` on `main`.

## Publish the plugins and marketplaces (no PyPI needed)

> **On hold.** The plugin files will move to the wrapper repository, which will hold the only marketplaces. Do not
> publish them from here; this section and the files go once that move is merged.

The repository itself is both marketplaces (`.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`).
The plugins start the server from the tag `v0.1.0`, so after step 1:

- `git tag v0.1.0` and `git push origin v0.1.0`.
- Make the repository public (or give users access); `uvx` and both marketplaces clone it.
- In a clean profile, run the install commands from the README and call `list_windows`.

Listing in a vendor-run directory is separate and optional: submit through Anthropic's or OpenAI's current
plugin submission form. Nothing here has been submitted.

## Before the first upload (after the wrapper's v1.0.0 is on PyPI)

Publishing is blocked until this is done. `[tool.uv.sources]` is not written into wheel metadata, so PyPI would
**accept** an upload made today, and installing it would pull an incompatible wrapper.
`scripts/check_publishable.py` fails the publish workflows until it is fixed.

5. In `pyproject.toml`, delete `[tool.uv.sources]` and change the dependency to
   `"flaui-uiautomation-wrapper>=1.0.0"`. Run `uv lock`, then the tests. `.appveyor.yml` then takes the
   test apps from the tag of the wrapper version in `uv.lock`.
6. **PyPI publisher** (pypi.org > Account > Publishing > Add a pending publisher):
   project `flaui-mcp`, owner `amruthvvkp`, repository `flaui-mcp`, workflow `publish-pypi.yml`,
   environment `pypi`.
7. **TestPyPI publisher** (test.pypi.org, same page): project `flaui-mcp`, owner `amruthvvkp`, repository
   `flaui-mcp`, workflow `publish-testpypi.yml`, environment `testpypi`.
8. **Repository variables** (Settings > Secrets and variables > Actions > Variables):
   - `ENABLE_PUBLISHING` = `true` turns on every upload.
   - `ENABLE_BETA_RELEASES` = `true` also cuts a beta on each merge to `main`. Leave it unset to release only
     by hand.

No secrets or API tokens are needed.

## Releasing a version

1. Set `version` in `pyproject.toml`, `__version__`, both `plugin.json` files and the `@v` pin in
   `plugin.json` / `codex.mcp.json` (`tests/unit/test_plugin.py` checks they agree). Run `uv lock`, merge to `main`.
2. Run **Actions > Draft stable release** with the version.
3. Review the draft under Releases and click **Publish release**.

After the first PyPI release, change the two plugin server commands to `uvx flaui-mcp@<version>`.

The name `flaui-mcp` was unclaimed on PyPI on 2026-12-24; step 6 (pending publisher) does not reserve it, so
upload soon after registering.

To retry an upload, run **Publish to PyPI** by hand with the tag.
