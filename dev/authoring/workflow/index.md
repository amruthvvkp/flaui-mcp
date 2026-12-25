# Planned workflow

This page describes intent, not features. The [design](<https://github.com/amruthvvkp/flaui-mcp/issues/20>) may change it.

## 1\. Explore

The agent walks through windows, dialogs, tabs and menus and gets a compact summary. ([issue 23](<https://github.com/amruthvvkp/flaui-mcp/issues/23>))

## 2\. Map

A name map gives each element a name, so tests say `save_button` and only one place knows how to find it. The server will propose a map, rank the ways to find each element, and report anything missing or ambiguous in the running application. Your manual edits will be kept. ([issue 24](<https://github.com/amruthvvkp/flaui-mcp/issues/24>))

## 3\. Generate

Tests will use the name map instead of raw selectors, and wait for conditions instead of sleeping. The rules come from the library's [test design tips](<https://pyflaui.dev/latest/test-design/>) and will be checked automatically. ([issue 25](<https://github.com/amruthvvkp/flaui-mcp/issues/25>))

## 4\. Run and repair

When a control is renamed, the map changes and the tests do not. ([issue 26](<https://github.com/amruthvvkp/flaui-mcp/issues/26>))

## 5\. Port

The agent will list the old suite's tests and locators, match them to the running application, convert in small batches, run each batch and report what it could not convert. ([issue 29](<https://github.com/amruthvvkp/flaui-mcp/issues/29>))

## Safety

- Files will be written only inside a workspace folder that you set.
- Running generated tests executes code, so it will be off until you turn it on.
