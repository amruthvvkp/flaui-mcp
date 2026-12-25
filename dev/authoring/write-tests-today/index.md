# Write tests today

You do not have to wait for the Test Authoring profile. Two things that already exist work together:

- **Standard Core** lets the agent look at the running application and read real names and AutomationIds.
- **The FlaUI for Python skills** teach the agent to write tests that follow the library's guidelines.

## Set it up

1. [Set up this server](<https://mcp.pyflaui.dev/dev/clients/index.md>) and allow the application you want to test.
2. Install the library's `flaui` plugin for [Claude Code or Codex](<https://pyflaui.dev/latest/ai-agents/>). Its `flaui-write-tests` skill covers pytest layout, name maps and waiting.
3. Add the library to your test project. Its documentation says [how to install it](<https://pyflaui.dev/>).

## Ask for a test

> Use flaui to open C:/path/to/YourApp.exe and look at the settings dialog. Then use the flaui-write-tests skill to write a pytest test that turns on "Remember me" and checks that it is still on after a restart. Use a name map.

Then run the test yourself and read it before you keep it. This server does not run tests or write files.

## Good habits

- Prefer AutomationIds. Names change with wording and language.
- Wait for a condition, never for a number of seconds.
- Start each scenario from a freshly launched application.
- An agent clicking through an application once is a check, not a regression test. Keep the code.
