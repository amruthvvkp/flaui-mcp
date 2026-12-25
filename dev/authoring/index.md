# Test Authoring

> [!WARNING]
>
> **Planned, not available yet**
>
> Nothing in this section works today unless a page says so. The design comes first, and this section will grow as features ship. Follow the [milestone](<https://github.com/amruthvvkp/flaui-mcp/milestone/3>) for progress.

Test Authoring will be a second profile, for test automation teams. It will include everything in [Standard Core](<https://mcp.pyflaui.dev/dev/control/index.md>), and help an agent turn an application into a test suite that people can maintain.

## What it will do

| Step | Result |
| --- | --- |
| Explore | A short summary of the application's windows, tabs and dialogs |
| Map | Name maps and page objects, checked against the running application |
| Generate | Tests in pytest first, then behave, unittest and Robot Framework |
| Run and repair | Test results, and fixes when the application changes |
| Port | Existing suites, for example from pywinauto, WinAppDriver, C\# FlaUI or TestComplete |

[Planned workflow](<https://mcp.pyflaui.dev/dev/authoring/workflow/index.md>) describes each step.

## How it will be installed

It will be an optional extra, `flaui-mcp[authoring]`, started with the `authoring` profile. Standard Core will keep working without it.

## Until then

You can already have an agent write good tests. See [Write tests today](<https://mcp.pyflaui.dev/dev/authoring/write-tests-today/index.md>).
