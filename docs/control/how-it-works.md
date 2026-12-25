# How it works

An agent repeats three steps: read, act, check what changed.

## Read: snapshots and refs

```text
snapshot s1 | window "FlaUI WPF Test App" (id 9569150, WpfApplication.exe) | 52 elements
- Window "FlaUI WPF Test App" [s1e1]
  - Tab [s1e12]
    - TabItem "Simple Controls" [s1e13]
      - Edit #TextBox [s1e15] (value="Test TextBox")
      - CheckBox "Test Checkbox" #SimpleCheckBox [s1e23] (unchecked)
```

Each line has the control type, the name, the AutomationId after `#`, the ref in brackets and the state.

- Refs belong to one snapshot. `snapshot` replaces them all; `find_element` and actions add to the current ones.
- An old, unknown or vanished ref returns an error that says to take a new snapshot.
- Offscreen elements, unnamed layout panes and labels that repeat their parent's name are left out.

Output stops at 300 elements or 16,000 characters. It then ends with a `CUT:` line that says how much is missing. Narrow
it with `root_ref`, `depth`, `interactive_only`, `control_types` or `name_contains`.

## Act: name the target

Action tools take a `ref` and an `element`, the type and name as the snapshot shows them: `Button "Save"`, or
`Edit #TextBox` when there is no name. Your client shows it when it asks for approval, and the server does nothing if it
does not match the real element.

Prefer `invoke`, `toggle`, `select` and `set_value`. They work through UI Automation, so they do not move your pointer
and the window can be behind others. The real mouse and keyboard tools need the application in front.

## Check: what changed

Every action reports what changed in its window, so a new snapshot is rarely needed:

```text
~ CheckBox "Test Checkbox" #SimpleCheckBox [s1e23] (checked)
```

`~` changed, `+` appeared, `-` disappeared. Elements keep their refs. The list is cut at 40 lines or 3,000 characters and
says how many changes are missing. `--no-changes` turns it off.

Use `wait_for` when the application needs time. It can wait for an element to exist or not, to be enabled or disabled, to
be checked or unchecked, or to have a given name or value.

## Popups and dialogs

Menus, drop-downs and dialogs can be separate windows. Call `list_windows`, then pass the `window_id` to `snapshot`.
