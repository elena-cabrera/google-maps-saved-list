# MCP server (stdio)

Minimal Model Context Protocol server for this skill. **Python 3 standard library only** — no `pip install`, no official MCP SDK.

## Tools

| Tool | Purpose |
|------|---------|
| `list_aliases` | Show aliases from `lists.json` |
| `add_list` | Register alias + shared Maps URL (+ optional name) |
| `search_list` | Search places (`match`: `all` \| `any`, optional `limit` / `refresh`) |
| `refresh_list` | Force re-fetch into cache |
| `show_list_summary` | List metadata (counts, `fetched_at`) |

Logic is imported from `../scripts/maps_list.py` (same config/cache as the CLI).

## Run manually (smoke test)

From the skill directory (`…/skills/google-maps-saved-list/`):

```bash
# One-shot initialize + tools/list (NDJSON on stdio)
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"smoke","version":"0"}}}' \
  '{"jsonrpc":"2.0","method":"notifications/initialized"}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
| python3 mcp/server.py
```

## Client config

See repo `examples/mcp.client.json` and the root README (Claude Desktop / Cursor / Grok Bot).
