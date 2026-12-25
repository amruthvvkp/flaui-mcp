# Standard Core

Standard Core is general computer control for any AI agent, and the default profile (`--profile control`). It has 21 tools, listed in the [tool reference](<https://mcp.pyflaui.dev/dev/control/tools/index.md>).

| You want to | Tools |
| --- | --- |
| Open or pick up an application | `launch_app`, `attach_app`, `close_app`, `list_windows` |
| Read it | `snapshot`, `find_element`, `get_properties`, `screenshot` |
| Act without the mouse or keyboard | `invoke`, `toggle`, `select`, `set_value`, `scroll` |
| Act with the real mouse or keyboard | `click`, `double_click`, `right_click`, `hover`, `drag`, `type_text`, `press_keys` |
| Wait for something | `wait_for` |

## Where to go next

1. [How it works](<https://mcp.pyflaui.dev/dev/control/how-it-works/index.md>): snapshots, refs and change reports.
2. [Examples](<https://mcp.pyflaui.dev/dev/control/examples/index.md>): a complete run you can try.
3. [Safety](<https://mcp.pyflaui.dev/dev/safety/index.md>): what is protected and what is not.

Do you want a repeatable test suite rather than a one-off task? See [Test Authoring](<https://mcp.pyflaui.dev/dev/authoring/index.md>).
