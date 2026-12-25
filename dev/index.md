# FlaUI MCP

![FlaUI MCP logo](<https://mcp.pyflaui.dev/dev/logo.png>)

FlaUI MCP is a server that lets AI agents work with Windows desktop applications. It speaks the [Model Context Protocol](<https://modelcontextprotocol.io/>), so it works with Claude Code, Codex, VS Code and other clients, and it is built on [FlaUI for Python](<https://pyflaui.dev/>).

An agent reads an application as a short text tree instead of guessing from pixels:

```
- Window "FlaUI WPF Test App" [s1e1]
  - Tab [s1e12]
    - TabItem "Simple Controls" [s1e13]
      - Edit #TextBox [s1e15] (value="Test TextBox")
      - CheckBox "Test Checkbox" #SimpleCheckBox [s1e23] (unchecked)
```

It then acts on a ref such as `s1e23`, and the result says what changed.

## Two profiles

### Standard Core

General computer control: launch or attach to an application, read it, act on it, wait and take screenshots.

**Works today.** [Start here](<https://mcp.pyflaui.dev/dev/control/index.md>)

### Test Authoring

For test teams: explore an application, build name maps, and write, repair and port test suites.

**Planned.** [See what is coming](<https://mcp.pyflaui.dev/dev/authoring/index.md>)

## Why use it

- **Small output.** A snapshot of the test application's first tab is about 2,500 characters. After an action you get only the changes.
- **Safe by default.** Nothing can be read or controlled until you allow it. See [Safety](<https://mcp.pyflaui.dev/dev/safety/index.md>).
- **Polite.** Most actions use UI Automation patterns, so your mouse and keyboard stay yours.
- **Clear approval prompts.** Each action names its target, and is refused if the real element does not match.

## Status

Version 0.1.0 is a preview and is not on PyPI yet; [install it from GitHub](<https://mcp.pyflaui.dev/dev/install/index.md>). It is tested on a WinForms and a WPF test application over UIA2 and UIA3. It has not been tested on other applications, and the tools that use the real mouse and keyboard still need a full test on a real desktop.
