# Options

| Option | Meaning |
|---|---|
| `--allow-process EXE` | Executable name or full path that may be launched, read and controlled. Repeatable. |
| `--backend uia3` | UI Automation version: `uia3` (default) or `uia2`. |
| `--profile control` | Standard Core, the default and the only profile for now. |
| `--no-changes` | Do not report what changed after actions. |
| `--confirm-close` | Ask you before `close_app`. Clients that cannot ask get a refusal. |
| `--log-level INFO` | `DEBUG`, `INFO`, `WARNING` (default) or `ERROR`. Logs go to stderr. |
| `--version` | Print the version. |

`FLAUI_MCP_ALLOW_PROCESS` adds to the allowed applications. Separate them with semicolons:

```powershell
$env:FLAUI_MCP_ALLOW_PROCESS = "C:\path\to\First.exe;C:\path\to\Second.exe"
```

## UIA2 or UIA3

`uia3` suits WPF and modern applications. Try `uia2` when a WinForms or older application shows missing values or wrong
types. The library's guide has [more on the difference](https://pyflaui.dev/latest/uia2-uia3/).
