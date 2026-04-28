# MCP Repo Stats Server

Install and run:

```sh
make mcp
.venv/bin/python mcp/server.py
```

Claude Desktop config snippet:

```json
{
  "mcpServers": {
    "repo-stats": {
      "command": "/Users/holdy/projects/mcp_cli_lesson/.venv/bin/python",
      "args": ["/Users/holdy/projects/mcp_cli_lesson/mcp/server.py"],
      "env": {
        "GITHUB_TOKEN": "optional-token-for-higher-rate-limits"
      }
    }
  }
}
```
