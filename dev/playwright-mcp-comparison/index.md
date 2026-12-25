# flaui-mcp compared with Playwright MCP

Playwright MCP drives browsers; flaui-mcp drives Windows desktop apps. This compares their polish, not what they automate. Compared on 2026-12-24: Playwright MCP 0.0.88 and flaui-mcp 0.1.0 (unpublished).

Sources for Playwright MCP: [README](<https://github.com/microsoft/playwright-mcp>), [introduction](<https://playwright.dev/mcp/introduction>), [installation](<https://playwright.dev/mcp/installation>), [snapshots](<https://playwright.dev/mcp/snapshots>), [releases](<https://github.com/microsoft/playwright-mcp/releases>), [tests](<https://github.com/microsoft/playwright-mcp/tree/main/tests>). The README and release page were read partly as summaries, so option and tool details not marked "measured" come from documentation and were not run.

"Measured" means `uv run python scripts/compare_playwright.py <folder>` (both servers over stdio) or `scripts/measure_snapshot.py`.

## Measured

|  | Playwright MCP | flaui-mcp |
| --- | --- | --- |
| Tools listed by default | 25 | 21 |
| Tool definitions, compact JSON | 21,857 chars | 19,052 chars (11,823 without output schemas) |
| Tools with an output schema | 0 | 19 |
| Parameters with a description | 75 of 75 | 65 of 65 |
| Tools rejecting unknown arguments (schema) | 25 of 25 | 21 of 21 |
| Snapshot of a comparable form | 927 chars, 30 lines (tree only) | 2,458 chars, 52 elements (WPF, UIA3) |

The snapshots are not like for like: theirs is an HTML page rebuilt to resemble the test app's first tab, without its menus, title bar, tabs or scroll bars. Per line they are about 31 and 47 characters.

## Row by row

| Area | Playwright MCP | flaui-mcp | Gap |
| --- | --- | --- | --- |
| Install | `npx @playwright/mcp@latest`; the browser downloads on first use | Needs a checkout or a git URL; nothing published | **Large**: publish to PyPI |
| Per-client setup | About 20 clients, many with one-line commands | Claude Code, Codex, Claude Desktop, VS Code | Medium: add and test more clients |
| Plugins and skills | Not covered by the pages read | Claude Code and Codex marketplaces, 3 skills | Not compared |
| Tool naming | `browser_` prefix on every tool | No prefix; clients namespace by server | Choice, no change |
| Descriptions | Short; every parameter described; titles | Same, after adding parameter descriptions and titles here | Closed |
| Approval prompts | Actions take a human-readable `element` text for the permission prompt | Same argument, and the server refuses the action unless it matches the real element's type and name | Closed |
| Snapshot | YAML tree; `target`, `depth`, `boxes`, save to `filename`; `browser_find` searches it | Text tree; root, depth, filters, caps; `find_element` queries UIA | Small: no bounds or save-to-file |
| Refs | `e<n>`, valid until the page changes; a selector also works | `s<snapshot>e<n>`, replaced by the next snapshot; refs only | Choice: the prefix makes staleness detectable |
| After an action | Returns a new snapshot (with change summaries since 0.0.87) | Returns only what changed, cut at 40 lines or 3,000 characters; refs stay valid | Closed |
| Errors | `Ref e999 not found in the current page snapshot. Try capturing new snapshot.` (measured) | Says what happened and what to call next; unknown arguments name the valid ones | Closed |
| Configuration | Many flags, env vars for most, JSON config file | 7 flags, one env var | Small today; grows with features |
| Safety | States it is not a security boundary; origin allow and block lists; file access limited to workspace roots | Deny-by-default process list, guarded input, no shells, window-only screenshots; limits listed | None found in this comparison; neither was attacked or audited |
| Output size | `--output-max-size`, `--snapshot-mode none`, `--image-responses`, `depth` | Element and character caps with a `CUT:` notice, filters; images up to 1600 px wide | Small: no way to turn images off |
| Coverage of actions | hover, drag, drop, fill form, dialogs, file upload, tabs, resize | hover, drag and scroll added; no fill form, file drop or upload, or resize; dialogs and tabs handled as ordinary elements | Small |
| Docs | Documentation site plus README | README and two repo documents | Medium |
| Tests | Test suite in the repository, run across browsers (matrix not checked) | Unit tests and scripted-client tests on 2 apps x 2 backends; CI written but never run | Medium: run CI, test real apps |
| Releases | 0.0.88; ten releases between August and December | None | **Large** |
| Project files | LICENSE, SECURITY, CONTRIBUTING | LICENSE, SECURITY and CHANGELOG (added here) | Small: CONTRIBUTING |

## Closed since the first comparison

- Every parameter has a description and every tool a title.
- Unknown arguments are rejected instead of ignored.
- `--version` and `FLAUI_MCP_ALLOW_PROCESS`.
- `SECURITY.md`, `CHANGELOG.md`, client commands in the README.
- Actions report what changed.
- Scroll, drag and hover.
- Element descriptions in approval prompts, checked against the real element.

The cost: tool definitions grew from 14,527 to 19,052 characters.

Drag, hover and the mouse wheel fallback are covered by unit tests with a fake desktop. Their real-desktop test has not been run.

## Larger gaps, by priority

1. **Publish**: repository, tag, then PyPI after the wrapper's v1.0.0. Run CI and AppVeyor for the first time.
2. **Real applications and agents**: run the real-input tests, test with non-sample apps, then the agent benchmark (issue \#147).
3. **Smaller tool definitions**: decide whether the output schemas earn their \~7,200 characters.
4. **Config file, `--image-responses`, more clients, docs site.**
