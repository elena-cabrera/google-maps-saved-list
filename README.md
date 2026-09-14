# Google Maps saved list skill

Agent skill + minimal MCP server for searching and listing places from a **shared** Google Maps saved list. Compatible with [vercel-labs/skills](https://github.com/vercel-labs/skills) (`npx skills add`) and any MCP client that can launch a local stdio server (Claude Desktop, Cursor, etc.).

> **Not an official Google API.** There is no public Google API for personal saved lists. This skill fetches shared-list data via Google Maps’ undocumented `entitylist/getlist` preview endpoint. Lists must be shared (anyone-with-the-link or public). Behavior can change without notice.

## En español (rápido)

1. Comparte tu lista de Google Maps (cualquiera con el enlace).
2. Instala la skill: `npx skills add elena-cabrera/google-maps-saved-list`
3. En la carpeta de la skill: `cp lists.example.json lists.json`
4. Añade un alias: `python3 scripts/maps_list.py add mis-sitios "URL_COMPARTIDA"`
5. Busca: `python3 scripts/maps_list.py search mis-sitios "tacos Chamberí" --match any`
6. (Opcional) MCP: apunta Claude / Cursor / Grok Bot al script `mcp/server.py` (ver abajo).

El agente lee `SKILL.md` y usa ese script (o las tools MCP). No hay API oficial de Google para listas guardadas.

## Shared-list requirement

Private-only Maps lists **will not work**. Before using this skill:

1. Open Google Maps → **Saved** → open the list.
2. **Share** → set access to **Anyone with the link** (or public).
3. Copy the share URL.

That URL is what you register under an alias in `lists.json`. Do **not** commit personal list URLs — `lists.json` is gitignored.

---

## Install (Agent Skills)

```bash
npx skills add elena-cabrera/google-maps-saved-list
```

After install, the skill lives under your skills root as:

```text
skills/google-maps-saved-list/
  SKILL.md
  scripts/maps_list.py
  lists.example.json
  mcp/server.py
```

### Setup (once)

From the skill directory (`skills/google-maps-saved-list/`):

```bash
cp lists.example.json lists.json
python3 scripts/maps_list.py add restaurants "https://maps.app.goo.gl/YOUR_SHARED_LINK" --name "My restaurants"
python3 scripts/maps_list.py refresh restaurants
```

- **Config:** `lists.json` next to `SKILL.md` (skill root).
- **Cache:** `cache/` under the skill root (default TTL 24 hours via `ttl_hours`).
- **Runtime:** Python 3 **standard library only** — no `pip install` for the CLI or the MCP server.

### CLI

```bash
python3 scripts/maps_list.py lists
python3 scripts/maps_list.py add <alias> "<shared-url>" [--name "..."]
python3 scripts/maps_list.py refresh <alias>
python3 scripts/maps_list.py search <alias> "<query>" [--match all|any] [--limit N] [--refresh]
python3 scripts/maps_list.py show <alias> [--summary] [--refresh]
```

Search matches tokens against place **name**, **address**, and **note**.

---

## Claude Code / Claude Desktop

### Skill (Agent Skills)

1. Install with `npx skills add elena-cabrera/google-maps-saved-list` (or clone this repo and point your skills root at `skills/`).
2. Copy `lists.example.json` → `lists.json` and add a shared-list alias (see Setup).
3. Claude Code will pick up `SKILL.md` when the skill is on its skills path; ask it to search your Maps list by alias.

### MCP (custom connector / local server)

Claude Desktop reads `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows).

Add a stdio server (use an **absolute** path to `server.py`):

```json
{
  "mcpServers": {
    "google-maps-saved-list": {
      "command": "python3",
      "args": [
        "/ABS/PATH/to/google-maps-saved-list/skills/google-maps-saved-list/mcp/server.py"
      ]
    }
  }
}
```

Fully quit and relaunch Claude Desktop. Tools appear as: `list_aliases`, `add_list`, `search_list`, `refresh_list`, `show_list_summary`.

Claude Code can also register local MCP servers via its MCP settings / `.mcp.json` (same `command` + `args` shape). Prefer absolute paths; Claude does not always inherit your shell `cwd`.

---

## Cursor (skills + MCP)

### Skill

```bash
npx skills add elena-cabrera/google-maps-saved-list
```

Or clone this repo and ensure `skills/google-maps-saved-list/` is on Cursor’s skills / agent-skills path. Then configure `lists.json` as above.

### MCP (`mcp.json`)

Project: `.cursor/mcp.json` · Global: `~/.cursor/mcp.json`

```json
{
  "mcpServers": {
    "google-maps-saved-list": {
      "command": "python3",
      "args": [
        "/ABS/PATH/to/google-maps-saved-list/skills/google-maps-saved-list/mcp/server.py"
      ]
    }
  }
}
```

Reload MCP servers (or restart Cursor). Same five tools as Claude.

A checked-in template lives at [`examples/mcp.client.json`](examples/mcp.client.json).

---

## Grok Bot (honest notes)

Grok Bot does **not** automatically inherit Cursor’s `~/.cursor/mcp.json`. Treat Cursor and Grok Bot as separate wiring.

| Path | What it does |
|------|----------------|
| **Marketplace / Plugins** | Install catalog plugins from Grok Bot → **Plugins**. This repo is **not** a marketplace plugin by itself — you wire it as a custom MCP or use the skill files locally. |
| **Custom MCP (remote URL)** | At [grok.com/connectors](https://grok.com/connectors) → **New Connector** → **Custom**, paste a **publicly reachable** MCP URL. A local `python3 …/server.py` process is **not** reachable until you host or tunnel it. |
| **Custom MCP (ask in chat)** | In Grok Bot chat you can ask to add a custom MCP by **URL** (hosted) or, where supported, by describing a **start command**. Localhost-only servers usually need a tunnel or a hosted endpoint. |
| **Skill (`SKILL.md`)** | For agent environments that load Agent Skills / `SKILL.md` folders (Cursor agents, Claude Code, local Grok/CLI skill paths), install via `npx skills add elena-cabrera/google-maps-saved-list` or copy `skills/google-maps-saved-list/` into the skills root. Then use the CLI from `scripts/maps_list.py`. |

**Practical recommendation for Grok Bot today:** either (1) run the skill CLI in an agent environment that can execute `python3 scripts/maps_list.py`, or (2) host this MCP over HTTPS (or tunnel stdio→HTTP) and add it as a **custom connector** with that URL. Do not expect a private Maps list or a laptop-only stdio process to work as a Grok marketplace plugin without publishing/hosting.

---

## MCP tools (summary)

| Tool | Args |
|------|------|
| `list_aliases` | — |
| `add_list` | `alias`, `url`, optional `name` |
| `search_list` | `alias`, `query`, optional `match` (`all`\|`any`), `limit`, `refresh` |
| `refresh_list` | `alias` |
| `show_list_summary` | `alias`, optional `refresh` |

Implementation: [`skills/google-maps-saved-list/mcp/server.py`](skills/google-maps-saved-list/mcp/server.py) — thin JSON-RPC stdio wrapper that **imports** [`scripts/maps_list.py`](skills/google-maps-saved-list/scripts/maps_list.py) (no duplicated fetch logic, no extra dependencies).

---

## Example prompts

- “Find Italian restaurants in my saved Maps list”
- “What’s on my `restaurants` list near Chamberí?”
- “Search my coffee list for specialty espresso”
- “Refresh my Maps restaurants list — I just added places”
- “Add this shared Maps link as alias `weekend`”

With the skill only, the agent should run `python3 scripts/maps_list.py …` from the skill directory. With MCP, it should call the tools above. Never invent places that are not in the JSON.

---

## Layout

```text
.
├── README.md
├── LICENSE
├── .gitignore
├── examples/
│   └── mcp.client.json          # Claude / Cursor mcpServers snippet
└── skills/
    └── google-maps-saved-list/
        ├── SKILL.md
        ├── lists.example.json   # template only — empty lists
        ├── lists.json           # local (gitignored)
        ├── cache/               # local (gitignored)
        ├── mcp/
        │   ├── README.md
        │   └── server.py        # stdio MCP (stdlib)
        └── scripts/
            └── maps_list.py
```

## License

MIT
