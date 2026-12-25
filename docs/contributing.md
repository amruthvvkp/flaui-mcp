# Contributing

The code, issues and plans are on [GitHub](https://github.com/amruthvvkp/flaui-mcp).
[CLAUDE.md](https://github.com/amruthvvkp/flaui-mcp/blob/main/CLAUDE.md) is the development guide for people and agents:
architecture, commands, conventions and the safety rules.

## Work on the server

```powershell
uv sync
```

```powershell
uv run pytest tests/unit
```

Desktop tests need the library's test applications and open windows on your screen. The guide explains how to run them.

## Work on the docs

```powershell
uv run --group docs python scripts/build_docs.py --serve
```

This generates the tool reference, changelog and `llms.txt`, then serves the site. Without `--serve` it runs the same
strict build as CI.

## Report a security problem

Use GitHub's
[private report form](https://github.com/amruthvvkp/flaui-mcp/security/advisories/new), not a public issue.
