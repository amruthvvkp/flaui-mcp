# Set up your client

Every client starts the same command. Replace `C:/path/to/YourApp.exe` with the application you want to allow; nothing
else can be read or controlled. Repeat `--allow-process` for more applications.

=== "Claude Code"

    ```powershell
    claude mcp add flaui -- uvx --from git+https://github.com/amruthvvkp/flaui-mcp flaui-mcp --allow-process C:/path/to/YourApp.exe
    ```

    To share it with your team, put this in `.mcp.json` in your project:

    ```json
    {
      "mcpServers": {
        "flaui": {
          "command": "uvx",
          "args": ["--from", "git+https://github.com/amruthvvkp/flaui-mcp", "flaui-mcp", "--allow-process", "C:/path/to/YourApp.exe"]
        }
      }
    }
    ```

=== "Codex"

    ```powershell
    codex mcp add flaui -- uvx --from git+https://github.com/amruthvvkp/flaui-mcp flaui-mcp --allow-process C:/path/to/YourApp.exe
    ```

=== "Claude Desktop"

    Add this to `claude_desktop_config.json`, then restart Claude Desktop:

    ```json
    {
      "mcpServers": {
        "flaui": {
          "command": "uvx",
          "args": ["--from", "git+https://github.com/amruthvvkp/flaui-mcp", "flaui-mcp", "--allow-process", "C:/path/to/YourApp.exe"]
        }
      }
    }
    ```

=== "VS Code"

    Add this to `.vscode/mcp.json`. The key is `servers`, not `mcpServers`:

    ```json
    {
      "servers": {
        "flaui": {
          "type": "stdio",
          "command": "uvx",
          "args": ["--from", "git+https://github.com/amruthvvkp/flaui-mcp", "flaui-mcp", "--allow-process", "C:/path/to/YourApp.exe"]
        }
      }
    }
    ```

These follow each client's documented format. A clean install in each client has not been tested yet
([issue 16](https://github.com/amruthvvkp/flaui-mcp/issues/16)).

## Try it

Ask your agent:

> List the windows you can see with flaui, then open C:/path/to/YourApp.exe and describe its main window.

If something is refused or missing, see [Troubleshooting](control/troubleshooting.md).
