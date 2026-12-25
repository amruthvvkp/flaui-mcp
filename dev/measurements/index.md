# Measurements

Wrapper test apps, Simple Controls tab, Windows 11, 10 snapshots each. Tokens are estimated as characters / 4. Reproduce with `uv run python scripts/measure_snapshot.py <test_applications folder>`.

| App | Backend | Elements | Characters | \~Tokens | Median ms | Max ms |
| --- | --- | --- | --- | --- | --- | --- |
| WinForms | UIA3 | 57 | 2811 | 702 | 122 | 245 |
| WinForms | UIA2 | 56 | 3060 | 765 | 272 | 519 |
| WPF | UIA3 | 52 | 2458 | 614 | 256 | 484 |
| WPF | UIA2 | 54 | 2617 | 654 | 123 | 336 |

Another UI test run was active on the machine during these timings, so read them as upper figures.

`interactive_only` saves about 13%. Starting the server and launching an app took 3.2 to 3.4 seconds, mostly .NET and Python imports.

After an action, the change report was 60 characters for a ticked check box and 1,300 to 2,000 characters (cut at 40 lines) for a tab switch, against about 4,000 for a new snapshot of that tab.

The tool definitions a client loads are about 19,000 characters (\~4,800 tokens), of which \~7,200 characters are output schemas. See the [comparison with Playwright MCP](<https://mcp.pyflaui.dev/dev/playwright-mcp-comparison/index.md>).
