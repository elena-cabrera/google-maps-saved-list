---
name: google-maps-saved-list
description: >-
  Use when the user wants to search, filter, list, or refresh places from a
  shared Google Maps saved list (e.g. “find Italian places in my saved
  restaurants”, “what’s on my Maps list”, “add this shared Maps link as an
  alias”). Requires a shareable (anyone-with-link or public) list URL — not an
  official Google API.
---

# Google Maps saved list

Query **shared** Google Maps saved lists in natural language (search / filter / list / refresh). There is no official Google API for personal saved lists; this skill uses the shared-list link plus Google’s undocumented `entitylist/getlist` endpoint.

## Requirements

- The Maps list must be **shared** (anyone with the link, or public). Private-only lists will not work.
- Python 3 stdlib only — no pip install.
- Config and cache live in the **skill directory** (the folder that contains this `SKILL.md`):
  - `lists.json` — aliases → shared URLs (create from `lists.example.json`)
  - `cache/` — fetched list snapshots (TTL default 24h)

## Discover the skill directory

Run the script relative to this skill’s install location (the directory next to `SKILL.md`, which also contains `scripts/`):

```bash
# From the skill directory (recommended):
python3 scripts/maps_list.py <command> ...
```

If you are not already in that directory, locate it from where the skill was installed (e.g. under a skills root after `npx skills add …`), or resolve the path of this `SKILL.md` and use its parent as `SKILL_DIR`:

```bash
SKILL_DIR="<path-to-folder-containing-SKILL.md>"
python3 "$SKILL_DIR/scripts/maps_list.py" <command> ...
```

Do **not** hard-code absolute machine paths from another user’s setup.

## Setup (once per install)

1. Copy the example config (no personal URLs are shipped):

```bash
cp lists.example.json lists.json
```

2. Ask the user for a **shared** Maps list link (Maps → Saved → list → Share → copy link).
3. Add an alias:

```bash
python3 scripts/maps_list.py add <alias> "<shared-url>" --name "Optional title"
```

4. Verify with a refresh:

```bash
python3 scripts/maps_list.py refresh <alias>
```

Prefer short aliases the user will say out loud (`restaurants`, `coffee`, etc.).

## Workflow

1. Figure out which list (alias). If unclear and more than one exists, run `lists` and pick; if only one fits, use it.
2. Translate the user’s ask into a text query over **name + address + note** (e.g. `Chamberí`, `tacos`, `italiano Chamberí`).
3. Run search:

```bash
python3 scripts/maps_list.py search <alias> "<query>" --match all
```

- `--match all` (default): every token must appear somewhere in name/address/note.
- `--match any`: any token is enough (broader).
- `--limit N`: cap results.
- `--refresh`: bypass cache and re-fetch from Maps.

4. Answer in plain language: top matches with name, neighbourhood/address snippet, and Maps link. If zero hits, say so and offer a broader `--match any` or a different query. Do not invent places that are not in the JSON.

### Other commands

```bash
python3 scripts/maps_list.py lists

python3 scripts/maps_list.py add <alias> "<shared-url>" --name "Optional title"

python3 scripts/maps_list.py refresh <alias>

python3 scripts/maps_list.py show <alias> --summary
```

Cache TTL defaults to 24h (`ttl_hours` in `lists.json`). Refresh when the user says the list changed or results look stale.

## Adding a new list for the user

1. Ask them to open Maps → Saved → the list → Share → copy link (anyone with the link).
2. `add` the alias + URL.
3. `refresh` once to verify count.
4. Confirm the alias name they’ll use in chat.

## Do not

- Claim there is an official Google “saved lists” API.
- Scrape while signed in / use cookies to reach private lists.
- Dump hundreds of places into chat unless they asked for the full list — summarize and offer filters.
- Commit or publish personal list URLs (`lists.json` is gitignored; keep them local).
