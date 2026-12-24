---
name: flaui-mcp-test
description: Test a Windows desktop application through the flaui-mcp tools and turn the checks into repeatable tests. Use when asked to test, smoke-test or reproduce a bug in a Windows app.
---

# Test a Windows app with flaui-mcp

## Before you start

Agree on the expected behaviour and on what may be changed or deleted. Use test data only.

## One check

Arrange, act, then assert on what the app reports, not on what you expect it did:

```tool-calls
launch_app(executable="C:/path/to/App.exe")
snapshot()
set_value(element="Edit #Amount", ref="s1e4", value="2")
invoke(element="Button 'Calculate'", ref="s1e9")
wait_for(condition="name_contains", automation_id="Result", expected="4", timeout_seconds=5)
get_properties(ref="s1e11")
screenshot()
close_app(force=True)
```

- A `wait_for` timeout is a failure. Do not retry the action until it passes.
- Report each check as expected, observed, and pass or fail, with a `screenshot` for failures.
- Start each scenario with a freshly launched app.
- Use `close_app` with `force=True` only for an app this test launched.

## Make it repeatable

An agent run is not a regression test. To keep a check, write it in Python with AutomationIds taken from the
snapshot. See the wrapper skill
[flaui-write-tests](https://github.com/amruthvvkp/flaui-uiautomation-wrapper/blob/master/plugins/flaui/skills/flaui-write-tests/SKILL.md) for pytest layout, element maps
and waiting, and
[flaui-debug-flaky](https://github.com/amruthvvkp/flaui-uiautomation-wrapper/blob/master/plugins/flaui/skills/flaui-debug-flaky/SKILL.md) for unreliable runs.
