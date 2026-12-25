# Library gaps found while building flaui-mcp

Retested on 2026-12-25 against `flaui-uiautomation-wrapper` commit `c899afa` with its WinForms and WPF test apps,
over UIA2 and UIA3. The library was not changed. "Workaround" is what this server does today.

## Open

### 1. WinForms combo boxes cannot be selected through `ComboBox`

```python
combo = window.find_first_descendant(cf.by_automation_id("NonEditableCombo")).as_combo_box()
combo.select("Item 2")  # WinForms, UIA2 and UIA3: ElementNotFound
```

The library documents this as a Windows limitation (library issue #75), and the error is now clear. Over **UIA3**,
however, this server does select the item: it expands the combo box, searches its descendants by name and uses the
`SelectionItem` pattern (`Backend.select` in `adapter.py`, covered by `test_select_combo_item`). Over UIA2 no items
appear either way. **Workaround kept.** The library could use the same approach for UIA3.

### 2. No helper for a cached subtree

`cached_children` now returns wrapped elements, but callers still build the request and walk the tree themselves
(`Backend.tree`). The library's `docs/performance.md` lists such a helper as an idea. **Workaround kept.**

### 3. No image bytes, and capture reads the screen

`CaptureImage` has `to_file`, `bitmap` and `bitmap_image`, but no PNG bytes, and `Capture.element` includes whatever
overlaps the window. Library issue #179 proposes another capture backend. **Workaround kept:** `win32.capture_window`
uses `PrintWindow`, which also keeps other applications out of screenshots.

### 4. DPI awareness is per system, not per monitor

Loading the library calls `SetProcessDPIAware()`. The first call in a process wins, so on monitors with different
scaling, coordinates can be wrong on all but the main one. **Workaround:** `create_session` asks for per-monitor
awareness before it imports the adapter (`tests/unit/test_dpi.py`).

### 5. Cold start

About 2 seconds of imports before the first find (see the library's `docs/performance.md`). It matters little for a
long-running server.

## Documented behaviour we allow for

- **`CacheRequest` defaults to cached data only**, as in C#. Set `automation_element_mode` to `Full` to keep the
  elements usable. The library now documents this.
- **WinForms sliders over UIA3 take percentages.** Setting 7 on a 0-10 slider reads back 0. The library's
  troubleshooting page says to check `is_only_value`.

## Fixed in the library

- `Point(x=1, y=2)` and `Point(1, 2)` work; the `raw_value` workaround is removed.
- `ComboBox.select` raises `ElementNotFound` with an explanation instead of an index error.
