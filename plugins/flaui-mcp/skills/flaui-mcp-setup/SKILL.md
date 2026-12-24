---
name: flaui-mcp-setup
description: Set up and troubleshoot the flaui-mcp server for Windows desktop apps - allow-list, UIA2 or UIA3 backend, refused actions, missing windows. Use when the flaui tools are missing or refuse to act.
---

# flaui-mcp: set up and troubleshoot

The server drives Windows desktop apps. It needs Windows, Python 3.11+, `uv` and git, and an unlocked,
interactive desktop.

## Allow the application

Nothing is allowed by default. The person, not the agent, chooses what is allowed:

- Claude Code plugin: the plugin's `allow_process` option.
- Anywhere: `--allow-process` in the server's arguments, or the `FLAUI_MCP_ALLOW_PROCESS` environment variable
  (executable names or full paths, separated by semicolons).

Restart the server after a change. Never work around a refusal: ask the person to allow the program.

## Choose a backend

`--backend uia3` (default) suits WPF and modern apps. Try `--backend uia2` when a WinForms or older app shows
missing values or wrong types. On WinForms, combo boxes expose no items over UIA2, and sliders take
percentages over UIA3.

## When something is refused or missing

| Message or symptom | What to do |
|---|---|
| "not on the allow-list" | Ask the person to allow that executable. |
| "stale" or "element is gone" | Call `snapshot` again and use the new ref. |
| "foreground window belongs to ..." | Another window is in front. Use `invoke`, `toggle`, `select` or `set_value`, or ask the person to stop using the desktop. |
| A dialog, menu or drop-down is not in the snapshot | Call `list_windows` and pass its `window_id` to `snapshot`. |
| "CUT:" at the end of a snapshot | Narrow with `root_ref`, `control_types`, `name_contains` or `interactive_only`. |

For the Python library itself (not this server), see the wrapper's
[agent skills](https://github.com/amruthvvkp/flaui-uiautomation-wrapper/tree/master/plugins/flaui/skills).
