# Examples

## Ask an agent

Good requests name the application, the goal and how to know it worked:

> Open C:/path/to/YourApp.exe. Tick "Remember me", type "hello" in the notes box, then tell me what both show.

> In the running YourApp.exe, go through every tab and list the buttons that are disabled.

## Run it without an AI

This script is a complete MCP client. It starts the server, fills in a text box, ticks a check box and closes the
application. The desktop tests run it, so it stays correct.

```python
--8<-- "examples/fill_form.py"
```

It uses the WPF test application from the
[library's repository](https://github.com/amruthvvkp/flaui-uiautomation-wrapper/tree/master/test_applications). From a
checkout of this repository:

```powershell
uv run python examples/fill_form.py C:/path/to/test_applications/WPFApplication/WpfApplication.exe
```

It prints one result per action:

```json
{"message":"Set Edit #TextBox; value is now 'hello'.","warning":null,"changes":"~ Edit #TextBox [s1e17] (value=\"hello\")"}
{"message":"Toggled CheckBox \"Test Checkbox\"; now checked.","warning":null,"changes":"~ CheckBox \"Test Checkbox\" #SimpleCheckBox [s1e25] (checked)"}
{"message":"checked after 0.0s.","warning":null,"changes":null}
```
