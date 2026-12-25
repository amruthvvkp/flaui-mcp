# Install

You need Windows, [uv](https://docs.astral.sh/uv/) and git. uv gets Python for you; versions 3.11 to 3.15 work.
The desktop must be unlocked while an agent works.

## Check that it runs

```powershell
uvx --from git+https://github.com/amruthvvkp/flaui-mcp flaui-mcp --version
```

FlaUI MCP is not on PyPI yet, so this installs it from GitHub. Once it is published, `uvx flaui-mcp` will be enough.

Next, [set up your client](clients.md). You never start the server yourself: your client does.

## Profiles

| Profile | Install | Status |
|---|---|---|
| [Standard Core](control/index.md) | The command above | Works |
| [Test Authoring](authoring/index.md) | Will be an optional extra, `flaui-mcp[authoring]` | Planned |

## From a checkout

To change the server, or to stay on one version:

```powershell
git clone https://github.com/amruthvvkp/flaui-mcp
```

```powershell
uv run --directory flaui-mcp flaui-mcp --version
```
