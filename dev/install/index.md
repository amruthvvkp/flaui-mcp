# Install

You need Windows, [uv](<https://docs.astral.sh/uv/>) and git. uv gets Python for you; versions 3.11 to 3.15 work. The desktop must be unlocked while an agent works.

## Check that it runs

```
uvx --from git+https://github.com/amruthvvkp/flaui-mcp flaui-mcp --version
```

FlaUI MCP is not on PyPI yet, so this installs it from GitHub. Once it is published, `uvx flaui-mcp` will be enough.

Next, [set up your client](<https://mcp.pyflaui.dev/dev/clients/index.md>). You never start the server yourself: your client does.

## Profiles

| Profile | Install | Status |
| --- | --- | --- |
| [Standard Core](<https://mcp.pyflaui.dev/dev/control/index.md>) | The command above | Works |
| [Test Authoring](<https://mcp.pyflaui.dev/dev/authoring/index.md>) | Will be an optional extra, `flaui-mcp[authoring]` | Planned |

## From a checkout

To change the server, or to stay on one version:

```
git clone https://github.com/amruthvvkp/flaui-mcp
```

```
uv run --directory flaui-mcp flaui-mcp --version
```
