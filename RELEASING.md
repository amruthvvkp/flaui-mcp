# Releasing

Nothing has been published yet. The remaining setup steps need the maintainer's GitHub, PyPI and AppVeyor accounts.

## What runs where

| File | Runs | Does |
|---|---|---|
| `.github/workflows/ci.yml` | push and PR to `main` | Ruff, `ty`, unit tests on Python 3.11-3.15, wheel and sdist, clean-install smoke test |
| `.appveyor.yml` | push to `main` and PRs | Desktop integration tests, including real mouse and keyboard |
| `.github/workflows/publish-testpypi.yml` | PR to `main` | `<next version>.dev<run_id>` to TestPyPI |
| `.github/workflows/release-beta.yml` | push to `main` | `v<next version>bN` pre-release, then starts the PyPI upload |
| `.github/workflows/release-stable.yml` | by hand | Drafts a stable release |
| `.github/workflows/publish-pypi.yml` | release published, or by hand | Builds a tag and uploads it to PyPI |

There is no Azure pipeline: GitHub Actions covers lint, tests and packaging, and AppVeyor covers the desktop.

## One-time setup

1. **Repository.** Done: public, with default branch `main`.
2. **Environments.** `pypi` and `testpypi` are created by the first run that uses them. To approve each PyPI upload
   yourself, create `pypi` first (Settings > Environments) and add yourself as a required reviewer.
3. **AppVeyor.** Add the project for the repository; it reads `.appveyor.yml`. Turn on "Rolling builds".
4. **Branch protection** (optional): require the `CI` jobs and `continuous-integration/appveyor/pr` on `main`.

## Publish the plugins and marketplaces (no PyPI needed)

> **On hold.** The plugin files will move to the wrapper repository, which will hold the only marketplaces. Do not
> publish them from here; this section and the files go once that move is merged.

The repository itself is both marketplaces (`.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`).
The plugins start the server from the tag `v0.1.0`, so after step 1:

- `git tag v0.1.0` and `git push origin v0.1.0`.
- `uvx` and both marketplaces clone the repository, which is public.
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

## How releases work

| When | Result |
|---|---|
| A pull request is opened or updated | `X.Y.Z.dev<run>` on TestPyPI |
| A pull request is merged to `main` | `vX.Y.ZbN` pre-release on GitHub, then PyPI |
| You publish a drafted stable release | `vX.Y.Z` on PyPI |

The git tag decides the version, and `flaui-mcp --version` reports it. `scripts/next_beta.py` picks the beta: the version
in `pyproject.toml` until that is released, then the next patch version. Set a higher version there to start a new
series.

To try a TestPyPI build:

```powershell
uvx --index https://test.pypi.org/simple/ --index-strategy unsafe-best-match flaui-mcp@X.Y.Z.devN --version
```

## Releasing a stable version

1. Run **Actions > Draft stable release** with the version, for example `0.1.0`.
2. Review the draft under Releases and click **Publish release**. That creates the tag and starts the upload.
3. Until the plugin files move, keep the version in `pyproject.toml`, both `plugin.json` files and the `@v` pin in
   `plugin.json` / `codex.mcp.json` equal (`tests/unit/test_plugin.py` checks this).

The name `flaui-mcp` was unclaimed on PyPI on 2026-12-25; a pending publisher does not reserve it, so upload soon after
registering.

To retry an upload, run **Publish to PyPI** by hand with the tag.
