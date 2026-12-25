# Safety

FlaUI MCP can read and control desktop applications, so it starts with everything denied. This page applies to both
profiles.

## Protections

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

## Limits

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

## Test Authoring

That profile is planned. It will write only inside a folder you set, and running tests will be off until you turn it on.

## Report a problem

Use GitHub's [private report form](https://github.com/amruthvvkp/flaui-mcp/security/advisories/new), not a public issue.
