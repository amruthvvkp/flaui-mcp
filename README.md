<div align="center">

<img src="https://raw.githubusercontent.com/amruthvvkp/flaui-mcp/main/docs/logo.png" alt="FlaUI MCP logo" width="160">

# FlaUI MCP

**Let AI agents work with Windows desktop applications, safely.**

[![CI](https://github.com/amruthvvkp/flaui-mcp/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/amruthvvkp/flaui-mcp/actions/workflows/ci.yml)
[![Python 3.11 to 3.15](https://img.shields.io/badge/python-3.11%20to%203.15-blue)](https://mcp.pyflaui.dev/latest/install/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/amruthvvkp/flaui-mcp/blob/main/LICENSE)

[Documentation](https://mcp.pyflaui.dev/) ·
[Set up your client](https://mcp.pyflaui.dev/latest/clients/) ·
[Tools](https://mcp.pyflaui.dev/latest/control/tools/) ·
[Safety](https://mcp.pyflaui.dev/latest/safety/)

</div>

FlaUI MCP is a [Model Context Protocol](https://modelcontextprotocol.io/) server for Windows, built on
[FlaUI for Python](https://pyflaui.dev/). Agents read an application as text, act on named elements, and see what changed:

```text
- Window "FlaUI WPF Test App" [s1e1]
  - Edit #TextBox [s1e15] (value="Test TextBox")
  - CheckBox "Test Checkbox" #SimpleCheckBox [s1e23] (unchecked)

toggle  element='CheckBox "Test Checkbox"'  ref=s1e23

~ CheckBox "Test Checkbox" #SimpleCheckBox [s1e23] (checked)
```

- **Safe by default.** Nothing can be read or controlled until you allow it. Shells can never be allowed.
- **Small output.** Compact snapshots, and only the changes after each action.
- **Leaves your mouse alone.** Most actions use UI Automation patterns instead of real input.
- **Clear approvals.** Each action names its target, and is refused if the real element does not match.

## Quick start

You need Windows, [uv](https://docs.astral.sh/uv/) and git. Replace the path with the application you want to allow.

**Claude Code**

```powershell
claude mcp add flaui -- uvx --from git+https://github.com/amruthvvkp/flaui-mcp flaui-mcp --allow-process C:/path/to/YourApp.exe
```

**Codex**

```powershell
codex mcp add flaui -- uvx --from git+https://github.com/amruthvvkp/flaui-mcp flaui-mcp --allow-process C:/path/to/YourApp.exe
```

**Claude Desktop, VS Code and others:** see [Set up your client](https://mcp.pyflaui.dev/latest/clients/).

Then ask your agent to open the application and describe its main window.

## Two profiles

| | Standard Core | Test Authoring |
|---|---|---|
| For | Any agent that needs to use a Windows application | Test automation teams |
| Does | Launch, read, act, wait, screenshot: [21 tools](https://mcp.pyflaui.dev/latest/control/tools/) | Explore, build name maps, generate, repair and port test suites |
| Status | **Works today** | **Planned** |
| Docs | [Standard Core](https://mcp.pyflaui.dev/latest/control/) | [Test Authoring](https://mcp.pyflaui.dev/latest/authoring/) |

## Status

This is a preview, version 0.1.0, and is not on PyPI yet.

- **Tested:** a WinForms and a WPF test application, over UIA2 and UIA3.
- **Not tested yet:** other applications, and the real mouse and keyboard tools on a real desktop.

An allowed application can do whatever its own interface offers, and text it shows may try to mislead an agent. Read
[the limits](https://mcp.pyflaui.dev/latest/safety/#limits) before you allow something powerful.

## Contributing

Plans and progress are in the [issues](https://github.com/amruthvvkp/flaui-mcp/issues).
[CLAUDE.md](https://github.com/amruthvvkp/flaui-mcp/blob/main/CLAUDE.md) is the development guide, and
[SECURITY.md](https://github.com/amruthvvkp/flaui-mcp/blob/main/SECURITY.md) says how to report a vulnerability.

MIT licensed, like the library it is built on.
