# Wrapper gaps found while building flaui-mcp

Checked against `flaui-uiautomation-wrapper` commit `d1820ba` (PR #188) with the wrapper's test apps.
The wrapper was not changed. Snippets assume an `automation` and the main `window` of a test app.

## Matters for v1.0.0

### 1. `Point(x=..., y=...)` raises

```python
from flaui.lib.system.drawing import Point
Point(x=1, y=2)  # pydantic ValidationError: raw_value is required
```

The wrapper's `CLAUDE.md` describes `Point` as accepting `x`/`y`, and `x`/`y` are the obvious way to build one
for `Mouse.left_click`. Workaround here: `Point(raw_value=(x, y))`.
**Suggestion: fix in v1** (accept `x`/`y`), since changing the constructor later is an API change.

### 2. A default `CacheRequest` returns elements that cannot be used

`CacheRequest().automation_element_mode` is `None`, so elements from a cached search have no live reference.

```python
from FlaUI.Core.Conditions import TrueCondition
request = CacheRequest()
request.tree_scope = TreeScope.Subtree
request.add_property(automation.cs_automation.PropertyLibrary.Element.Name)
with request.activate():
    child = window.raw_element.FindFirst(TreeScope.Element.value, TrueCondition.Default).CachedChildren[0]
child.Properties.ClassName.Value
# UIA3: System.Runtime.InteropServices.COMException E_FAIL
# UIA2: InvalidOperationException ... "contains only cached data"
```

The UIA3 error does not hint at the cause. Workaround: set `automation_element_mode = AutomationElementMode.Full`.
**Suggestion: v1**, at least a note next to the caching docs and the cached-subtree advice in `performance.md`;
consider defaulting to `Full` in the Python class if differing from C# is acceptable.

### 3. WinForms `ComboBox` and UIA3 `Slider`

```python
window.find_first_descendant(cf.by_automation_id("NonEditableCombo")).as_combo_box().select(1)
# WinForms, UIA2 and UIA3: SystemException "... Index was outside the bounds of the array"

slider = window.find_first_descendant(cf.by_automation_id("Slider")).as_slider()
slider.value = 7
# WinForms UIA3: slider.value was 50.0 before and reads 0.0 after. WinForms UIA2: reads 7.0.
```

The combo box problem is already known. The slider has no `RangeValue` pattern over UIA3 WinForms, only an
MSAA `Value` in percent. Both may be C# FlaUI behaviour.
**Suggestion: v1 documentation** (troubleshooting page); a fix can come later. A `select` that raises a clear
`ElementNotFound`-style error instead of an index error would help.

## Can wait until after v1.0.0

### 4. No helper for a cached subtree

`cached_children` returns raw C# objects, so callers wrap each one and manage the request themselves
(see `Backend.tree` in `adapter.py`). A method returning wrapped elements or plain data would help any tree dump.

### 5. No image bytes, and capture is screen-based

`CaptureImage` offers `to_file`, `bitmap` and `bitmap_image`, but no PNG `bytes`. `Capture.element` copies the
screen, so overlapping windows of other apps end up in the picture. This server uses `PrintWindow` instead.
An additive `to_png_bytes()` would be enough for most users.

### 6. Cold start

About 2 seconds of imports before the first find (already in `docs/performance.md`). It matters little for a
long-running server.
