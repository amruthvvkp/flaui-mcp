# flaui-mcp

An MCP server that lets AI agents drive Windows desktop applications through
[FlaUI for Python](https://github.com/amruthvvkp/flaui-uiautomation-wrapper): typed tools, small snapshots,
UIA2 or UIA3, and a process allow-list that denies everything by default.

This is version 0.1.0 with one profile, `control`. It is not published yet: the install commands that name
`amruthvvkp/flaui-mcp` work once the repository exists on GitHub and is tagged `v0.1.0` (see
[RELEASING.md](RELEASING.md)).

## Plugins: server plus agent skills

Three skills (`flaui-mcp-setup`, `flaui-mcp-drive`, `flaui-mcp-test`) come with the server registration.

Claude Code:

```text
/plugin marketplace add amruthvvkp/flaui-mcp
/plugin install flaui-mcp@flaui-mcp
```

Then set the plugin's `allow_process` option (`/plugin configure flaui-mcp@flaui-mcp`).

Codex:

```powershell
codex plugin marketplace add amruthvvkp/flaui-mcp
```

```powershell
codex plugin add flaui-mcp@flaui-mcp
```

Codex plugins take no options, so set the variable for your user and restart Codex:

```powershell
[Environment]::SetEnvironmentVariable('FLAUI_MCP_ALLOW_PROCESS', 'C:\path\to\YourApp.exe', 'User')
```

For the Python library itself, use the wrapper's
[agent skills](https://github.com/amruthvvkp/flaui-uiautomation-wrapper/tree/master/plugins/flaui/skills).

## Server only, one command

```powershell
claude mcp add flaui -- uvx --from git+https://github.com/amruthvvkp/flaui-mcp@v0.1.0 flaui-mcp --allow-process C:/path/to/YourApp.exe
```

```powershell
codex mcp add flaui -- uvx --from git+https://github.com/amruthvvkp/flaui-mcp@v0.1.0 flaui-mcp --allow-process C:/path/to/YourApp.exe
```

## Run from a checkout

Needs Windows, Python 3.11+, [uv](https://docs.astral.sh/uv/) and git (the wrapper is installed from GitHub).

```powershell
uv sync
```

```powershell
uv run flaui-mcp --allow-process notepad.exe
```

The wrapper dependency is pinned to commit `d1820ba` (the branch of wrapper PR #188, which has the final
snake_case names). It moves to the PyPI release `flaui-uiautomation-wrapper` at v1.0.0. All wrapper calls are in
`src/flaui_mcp/adapter.py`.

## Client setup

Claude Code (`.mcp.json` in your project) and Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "flaui": {
      "command": "uv",
      "args": ["run", "--directory", "C:/path/to/flaui-mcp", "flaui-mcp", "--allow-process", "C:/path/to/YourApp.exe"]
    }
  }
}
```

VS Code (`.vscode/mcp.json`) uses `servers` instead of `mcpServers`:

```json
{
  "servers": {
    "flaui": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "--directory", "C:/path/to/flaui-mcp", "flaui-mcp", "--allow-process", "C:/path/to/YourApp.exe"]
    }
  }
}
```

| Option | Meaning |
|---|---|
| `--allow-process EXE` | Executable name or absolute path that may be launched, read and controlled. Repeatable. |
| `--backend uia3\|uia2` | UI Automation version; `uia3` by default. |
| `FLAUI_MCP_ALLOW_PROCESS` | Environment variable adding to the list, separated by semicolons. |
| `--version` | Print the version. |
| `--confirm-close` | Ask you (MCP elicitation) before `close_app`. Clients that cannot ask get a refusal. |
| `--profile control` | The only profile for now. |
| `--log-level` | Logs go to stderr. |

## Tools

"Real input" tools move the pointer or type, so they need the app in front. The others use UIA patterns.

| Tool | What it does | Real input |
|---|---|---|
| `launch_app`, `attach_app`, `close_app` | Start, pick up or close an allowed app | |
| `list_windows` | Windows of allowed processes, including popups | |
| `snapshot` | Element tree with name, type, AutomationId, state and ref | |
| `find_element` | By AutomationId, name, control type or XPath | |
| `get_properties` | Details, value and supported patterns | |
| `invoke`, `toggle`, `select`, `set_value` | Act through UIA patterns | |
| `click`, `double_click`, `right_click` | Mouse | yes |
| `type_text`, `press_keys` | Keyboard | yes |
| `screenshot` | PNG of one window or element | |
| `wait_for` | Poll for exists, not_exists, enabled, disabled, name_contains, value_equals, checked, unchecked | |

### Snapshots and refs

```
snapshot s1 | window "FlaUI WPF Test App" (id 9569150, WpfApplication.exe) | 52 elements
- Window "FlaUI WPF Test App" [s1e1]
  - Tab [s1e12]
    - TabItem "Simple Controls" [s1e13]
      - Edit #TextBox [s1e15] (value="Test TextBox")
      - CheckBox "Test Checkbox" #SimpleCheckBox [s1e23] (unchecked)
```

Refs belong to one snapshot. `snapshot` replaces all of them; `find_element` adds refs to the current one.
An old, unknown or vanished ref returns an error that says to take a new snapshot.

Offscreen elements, unnamed layout panes and labels that repeat their parent's name are left out. Options:
`root_ref`, `window_id`, `depth`, `include_offscreen`, `interactive_only`, `control_types`, `name_contains`.

Default limits: depth 30, **300 elements, 16,000 characters** (about 4,000 tokens). Output that hits a limit ends
with a `CUT:` line that says how many elements are missing. Names are cut at 80 characters and values at 60.

## Safety model

- **Deny by default.** Without `--allow-process` every application action is refused.
- **Checked on every call.** The owning process of each window, element and subtree is compared with the list.
- **Real input is guarded.** The target must own the foreground window and keyboard focus, and for a click it
  must be the window under the pointer. Text is sent in 16-character pieces with a check before each.
- **No command execution.** Only listed `.exe` files start. Shells and script hosts (`cmd`, `powershell`,
  `python`, `wscript`, `explorer`, terminals and similar) cannot be listed. Bare names are resolved from `PATH`,
  never from the working directory.
- **No system shortcuts.** The Windows key, Alt+Tab, Alt+Esc, Ctrl+Esc and Ctrl+Alt+Del are refused.
- **Screenshots show one window**, not the screen, so overlapping apps are not captured.
- Password values are never read back.

### Limits of these protections

Read these before allowing an app:

- An allowed app can do whatever its own UI offers: open files, follow links, run macros, start programs from a
  file dialog. Allowing an office suite, browser or IDE gives the agent a lot of reach.
- A bare name such as `app.exe` matches that name in **any** folder. Use a full path where it matters. A renamed
  shell is not recognised.
- Focus is checked just before input, not atomically with it. Do not rely on this on a machine where something
  else raises windows.
- `--confirm-close` covers `close_app` only. The agent can still close an app through its own buttons or Alt+F4,
  and no other action (such as pressing "Delete") is treated as destructive.
- A window that embeds another process's content shows that content in screenshots.
- Text read from an application goes to the model and may contain instructions. Treat it as untrusted.
- Elevated apps cannot be controlled from a non-elevated server.

## Measurements

Wrapper test apps, Simple Controls tab, Windows 11, 10 snapshots each. Tokens are estimated as characters / 4.
Reproduce with `uv run python scripts/measure_snapshot.py <test_applications folder>`.

| App | Backend | Elements | Characters | ~Tokens | Median ms | Max ms |
|---|---|---|---|---|---|---|
| WinForms | UIA3 | 57 | 2812 | 703 | 94 | 167 |
| WinForms | UIA2 | 56 | 3060 | 765 | 212 | 346 |
| WPF | UIA3 | 52 | 2457 | 614 | 203 | 352 |
| WPF | UIA2 | 54 | 2616 | 654 | 101 | 189 |

`interactive_only` saves about 13%. Starting the server and launching an app took 2.7 to 3.2 seconds, mostly
.NET and Python imports. The tool definitions a client loads are about 14,500 characters (~3,600 tokens),
of which ~5,500 characters are output schemas. See the [comparison with Playwright MCP](docs/playwright-mcp-comparison.md).

## Tests

```powershell
uv run pytest tests/unit
```

Integration tests run a scripted MCP client (no AI) against the wrapper's test apps:

```powershell
$env:FLAUI_MCP_TEST_APPS = "C:\path\to\flaui-uiautomation-wrapper\test_applications"; uv run pytest
```

The real mouse and keyboard tests take over the desktop and only run with `$env:FLAUI_MCP_REAL_INPUT = "1"`.
pytest runs with `-p no:faulthandler` (set in `pyproject.toml`), because Windows raises handled RPC errors when
an app under test exits.

Lint and types: `uv run ruff check .` and `uv run ty check`.

MCP Inspector (CLI mode) listed the tools and called `list_windows`:

```powershell
npx @modelcontextprotocol/inspector --cli uv run flaui-mcp --allow-process notepad.exe --method tools/list
```

## Known gaps

- `uvx flaui-mcp` will work only once the package is published.
- Refs are not dropped on UIA structure-changed events; each use checks that the element still exists.
- `wait_for` polls every 250 ms and does not use the wrapper's `expect()`.
- No scroll or drag tools.
- Popups, menus and drop-downs can be separate windows: use `list_windows`, then pass `window_id`.
- Windows can refuse to bring an app to the front while you work in another one; real input is then refused.
- The server does not close apps it launched when it stops.
- WinForms: over UIA2 combo boxes expose no items; over UIA3 sliders take percentages.
- Only tested with the wrapper's two test apps, not with real-world or Win32/UWP applications.

Wrapper problems found while building this are in [WRAPPER_GAPS.md](WRAPPER_GAPS.md).

## CI and releases

See [RELEASING.md](RELEASING.md). Publishing is off until the wrapper's v1.0.0 is on PyPI.

## License

MIT. The wrapper it depends on is LGPL-3.0-or-later.
