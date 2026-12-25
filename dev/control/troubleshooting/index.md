# Troubleshooting

| What you see | What to do |
| --- | --- |
| "not on the allow-list" | Add the executable with `--allow-process` and restart the server. |
| "runs arbitrary commands and cannot be allowed" | Shells and script hosts are always blocked. See [Safety](<https://mcp.pyflaui.dev/dev/safety/index.md>). |
| "stale", or "the element is gone" | Take a new `snapshot` and use the new ref. |
| "foreground window belongs to ..." | Another window is in front. Use `invoke`, `toggle`, `select` or `set_value`, or leave the desktop alone while the agent works. |
| A menu, dialog or drop-down is missing | Call `list_windows` and pass its `window_id` to `snapshot`. |
| `CUT:` at the end of a snapshot | Narrow it with `root_ref`, `interactive_only`, `control_types` or `name_contains`. |
| Values or types are missing | Try the other backend: `--backend uia2`. |
| An application running as administrator is refused | A server without administrator rights cannot control it. |

## Known limits

- **WinForms:** combo boxes show no items over UIA2, and sliders take percentages over UIA3.
- Lists that create rows only when shown need `scroll`, then `find_element`.
- Scrolling often changes nothing in the tree. The result then gives the position instead.
- Windows can refuse to bring an application to the front while you work in another one. Real input is then refused.
- The server does not close applications it launched when it stops.

## Get more detail

Add `--log-level DEBUG`. Logs go to stderr, which most clients keep in their MCP log. If you are stuck, [open an issue](<https://github.com/amruthvvkp/flaui-mcp/issues>) with the message and the kind of application. Remove private details first.
