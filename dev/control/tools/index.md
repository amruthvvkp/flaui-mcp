# Tools

Every tool of Standard Core (`--profile control`), generated from the server. "Real input" tools move the pointer or type, so the application must be in front. The others work through UI Automation patterns.

Action tools take `ref`, from `snapshot` or `find_element`, and `element`, the element's type and name as the snapshot shows them. See [How it works](<https://mcp.pyflaui.dev/dev/control/how-it-works/index.md>).

| Tool | What it does | Kind |
| --- | --- | --- |
| [`launch_app`](<#launch_app>) | Start an allow-listed application. | Acts |
| [`attach_app`](<#attach_app>) | Use an already running allow-listed application. | Acts |
| [`close_app`](<#close_app>) | Close an application. | Closes the application |
| [`list_windows`](<#list_windows>) | List windows of allowed processes, including popups and dialogs. | Reads |
| [`snapshot`](<#snapshot>) | Show the element tree with refs. Replaces all earlier refs. | Reads |
| [`find_element`](<#find_element>) | Find elements and get refs without a full snapshot. | Reads |
| [`click`](<#click>) | Left-click with the real mouse. | Real input |
| [`double_click`](<#double_click>) | Double-click with the real mouse. | Real input |
| [`right_click`](<#right_click>) | Right-click with the real mouse. | Real input |
| [`hover`](<#hover>) | Move the real mouse over an element. | Real input |
| [`drag`](<#drag>) | Drag one element onto another with the real mouse. | Real input |
| [`scroll`](<#scroll>) | Scroll by pattern, or the mouse wheel if none. | Real input only without a pattern |
| [`type_text`](<#type_text>) | Type with the real keyboard, into ref or the focused element. | Real input |
| [`press_keys`](<#press_keys>) | Press keys with the real keyboard. | Real input |
| [`select`](<#select>) | Select an element or one of its items. | Acts |
| [`toggle`](<#toggle>) | Toggle a checkbox or toggle button. | Acts |
| [`invoke`](<#invoke>) | Press a button or menu item without the mouse. | Acts |
| [`set_value`](<#set_value>) | Set a text box, slider or spinner value without the keyboard. | Acts |
| [`get_properties`](<#get_properties>) | Get one element's details, value and supported patterns. | Reads |
| [`screenshot`](<#screenshot>) | PNG of one window or element. Popups are separate windows. | Reads |
| [`wait_for`](<#wait_for>) | Wait until an element meets a condition. | Reads |

## `launch_app`

Start an allow-listed application.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `executable` | text | **required** | Allowed .exe: absolute path or name on PATH. |
| `arguments` | list of text |  | Command-line arguments. |

## `attach_app`

Use an already running allow-listed application.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `process_name` | text |  | Executable name, e.g. notepad.exe. |
| `pid` | whole number | `0` | Process id; use when several match the name. |

## `close_app`

Close an application.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `pid` | whole number | `0` | 0 for the current application. |
| `force` | true/false | `false` | Kill it if it does not close. |

## `list_windows`

List windows of allowed processes, including popups and dialogs.

No arguments.

## `snapshot`

Show the element tree with refs. Replaces all earlier refs.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `root_ref` | text |  | Element ref; empty for the window. |
| `window_id` | whole number | `0` | window\_id from list\_windows; 0 for the current window. |
| `depth` | whole number, 1 to 60 | `30` | Levels below the root. |
| `include_offscreen` | true/false | `false` | Include offscreen elements. |
| `interactive_only` | true/false | `false` | Only controls you can act on. |
| `control_types` | list of text |  | Only these types, e.g. \['Button'\]. |
| `name_contains` | text |  | Match name or AutomationId. |
| `max_elements` | whole number, 1 to 2000 | `300` | Element cap. |
| `max_chars` | whole number, 500 to 100000 | `16000` | Character cap. |

## `find_element`

Find elements and get refs without a full snapshot.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `automation_id` | text |  | Exact AutomationId. |
| `name` | text |  | Exact name. |
| `control_type` | text |  | Control type, e.g. Button or Edit. |
| `xpath` | text |  | XPath from the root; used alone. |
| `root_ref` | text |  | Element ref; empty for the window. |
| `window_id` | whole number | `0` | window\_id from list\_windows; 0 for the current window. |
| `limit` | whole number, 1 to 50 | `10` | Most matches to return. |

## `click`

Left-click with the real mouse.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `element` | text | **required** | ref as the snapshot shows it, e.g. Button "Save". Must match. |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |

## `double_click`

Double-click with the real mouse.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `element` | text | **required** | ref as the snapshot shows it, e.g. Button "Save". Must match. |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |

## `right_click`

Right-click with the real mouse.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `element` | text | **required** | ref as the snapshot shows it, e.g. Button "Save". Must match. |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |

## `hover`

Move the real mouse over an element.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `element` | text | **required** | ref as the snapshot shows it, e.g. Button "Save". Must match. |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |

## `drag`

Drag one element onto another with the real mouse.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `element` | text | **required** | ref as the snapshot shows it, e.g. Button "Save". Must match. |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |
| `to_element` | text | **required** | Type and name of the drop target. Must match to\_ref. |
| `to_ref` | text | **required** | Ref of the drop target. |

## `scroll`

Scroll by pattern, or the mouse wheel if none.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `element` | text | **required** | ref as the snapshot shows it, e.g. Button "Save". Must match. |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |
| `direction` | `up`, `down`, `left`, `right`, `into_view` | `down` | Where to scroll; into\_view reveals ref itself. |
| `amount` | whole number, 1 to 20 | `1` | Pages. |

## `type_text`

Type with the real keyboard, into ref or the focused element.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `text` | text | **required** | Text to type; \\n presses Enter. |
| `element` | text |  | Required with ref: its type and name, e.g. Edit \#TextBox. |
| `ref` | text |  | Element ref; empty for the window. |

## `press_keys`

Press keys with the real keyboard.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `keys` | list of text | **required** | Chords in order, e.g. \['ctrl+a', 'delete'\]. |
| `element` | text |  | Required with ref: its type and name, e.g. Edit \#TextBox. |
| `ref` | text |  | Element ref; empty for the window. |

## `select`

Select an element or one of its items.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `element` | text | **required** | ref as the snapshot shows it, e.g. Button "Save". Must match. |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |
| `item` | text |  | Child item name, for lists, combo boxes and tabs. |

## `toggle`

Toggle a checkbox or toggle button.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `element` | text | **required** | ref as the snapshot shows it, e.g. Button "Save". Must match. |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |

## `invoke`

Press a button or menu item without the mouse.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `element` | text | **required** | ref as the snapshot shows it, e.g. Button "Save". Must match. |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |

## `set_value`

Set a text box, slider or spinner value without the keyboard.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `element` | text | **required** | ref as the snapshot shows it, e.g. Button "Save". Must match. |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |
| `value` | text | **required** | New text or number. |

## `get_properties`

Get one element's details, value and supported patterns.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `ref` | text | **required** | Element ref from snapshot or find\_element. |

## `screenshot`

PNG of one window or element. Popups are separate windows.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `ref` | text |  | Element ref; empty for the window. |
| `window_id` | whole number | `0` | window\_id from list\_windows; 0 for the current window. |

## `wait_for`

Wait until an element meets a condition.

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `condition` | `exists`, `not_exists`, `enabled`, `disabled`, `name_contains`, `value_equals`, `checked`, `unchecked` | **required** | What to wait for. |
| `ref` | text |  | Element ref; empty for the window. |
| `automation_id` | text |  | Exact AutomationId. |
| `name` | text |  | Exact name. |
| `control_type` | text |  | Control type, e.g. Button or Edit. |
| `expected` | text |  | For name\_contains and value\_equals. |
| `timeout_seconds` | number, 0 to 60 | `10` | Give up after this long. |
| `window_id` | whole number | `0` | window\_id from list\_windows; 0 for the current window. |
