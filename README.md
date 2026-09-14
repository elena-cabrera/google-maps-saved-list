# Google Maps saved list skill

Agent skill for searching and listing places from a **shared** Google Maps saved list. Compatible with [vercel-labs/skills](https://github.com/vercel-labs/skills) (`npx skills add`).

> **Not an official Google API.** There is no public Google API for personal saved lists. This skill fetches shared-list data via Google Maps’ undocumented `entitylist/getlist` preview endpoint. Lists must be shared (anyone-with-the-link or public). Behavior can change without notice.



## En español (rápido)

1. Comparte tu lista de Google Maps (cualquiera con el enlace).
2. Instala: `npx skills add elena-cabrera/google-maps-saved-list`
3. En la carpeta de la skill: `cp lists.example.json lists.json`
4. Añade un alias: `python3 scripts/maps_list.py add mis-sitios "URL_COMPARTIDA"`
5. Busca: `python3 scripts/maps_list.py search mis-sitios "tacos Chamberí" --match any`

El agente lee `SKILL.md` y usa ese script. No hay API oficial de Google para listas guardadas.

## Shared-list requirement

Private-only Maps lists **will not work**. Before using this skill:

1. Open Google Maps → **Saved** → open the list.
2. **Share** → set access to **Anyone with the link** (or public).
3. Copy the share URL.

That URL is what you register under an alias in `lists.json`.

## Install

```bash
npx skills add elena-cabrera/google-maps-saved-list
```

Replace `<owner>/<repo>` with this repository once published (e.g. `elena-cabrera/google-maps-saved-list`).

After install, the skill lives under your skills root as:

```text
skills/google-maps-saved-list/
  SKILL.md
  scripts/maps_list.py
  lists.example.json
```

## Setup

From the skill directory (`skills/google-maps-saved-list/`):

```bash
# 1. Create local config (gitignored — no personal URLs in the repo)
cp lists.example.json lists.json

# 2. Register a shared list alias
python3 scripts/maps_list.py add restaurants "https://maps.app.goo.gl/YOUR_SHARED_LINK" --name "My restaurants"

# 3. Fetch once to verify
python3 scripts/maps_list.py refresh restaurants
```

- **Config:** `lists.json` next to `SKILL.md` (skill root).
- **Cache:** `cache/` under the skill root (default TTL 24 hours via `ttl_hours`).
- **Runtime:** Python 3 standard library only — no `pip install`.

## CLI

Run relative to the skill directory:

```bash
python3 scripts/maps_list.py lists
python3 scripts/maps_list.py add <alias> "<shared-url>" [--name "..."]
python3 scripts/maps_list.py refresh <alias>
python3 scripts/maps_list.py search <alias> "<query>" [--match all|any] [--limit N] [--refresh]
python3 scripts/maps_list.py show <alias> [--summary] [--refresh]
```

Search matches tokens against place **name**, **address**, and **note**.

## Example prompts (for agents / chat)

Once an alias is configured, natural-language asks work well:

- “Find Italian restaurants in my saved Maps list”
- “What’s on my `restaurants` list near Chamberí?”
- “Search my coffee list for specialty espresso”
- “Refresh my Maps restaurants list — I just added places”
- “Add this shared Maps link as alias `weekend`”

The agent should run `python3 scripts/maps_list.py …` from the skill directory (or resolve the path next to `SKILL.md`), then answer from the JSON — without inventing places.

## Layout

```text
.
├── README.md
├── LICENSE
├── .gitignore
└── skills/
    └── google-maps-saved-list/
        ├── SKILL.md
        ├── lists.example.json   # template only — empty lists
        ├── lists.json           # local (gitignored)
        ├── cache/               # local (gitignored)
        └── scripts/
            └── maps_list.py
```

## License

MIT
