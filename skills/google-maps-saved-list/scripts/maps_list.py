#!/usr/bin/env python3
"""Query shared Google Maps saved lists (no official API).

Requires the list to be shared (anyone-with-link or public).
Uses Google's undocumented entitylist/getlist endpoint.

Config (lists.json) and cache/ live next to the skill root
(the directory that contains SKILL.md), i.e. parent of scripts/.
"""
from __future__ import annotations

import argparse
import calendar
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from html import unescape
from pathlib import Path
from typing import Any

# Skill root = parent of scripts/ (where SKILL.md and lists.json live)
ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "lists.json"
CACHE_DIR = ROOT / "cache"
DEFAULT_TTL_HOURS = 24
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def _http_get(url: str, *, browser_ua: bool = True, timeout: float = 60.0) -> str:
    headers = {"User-Agent": USER_AGENT} if browser_ua else {}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _strip_xssi(raw: str) -> Any:
    i = 0
    while i < len(raw) and raw[i] in ")]}'\n\\":
        i += 1
    return json.loads(raw[i:])


def _load_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        return {"ttl_hours": DEFAULT_TTL_HOURS, "lists": {}}
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _save_config(cfg: dict[str, Any]) -> None:
    CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _cache_path(alias: str) -> Path:
    safe = re.sub(r"[^a-zA-Z0-9_-]+", "_", alias.strip().lower()) or "list"
    return CACHE_DIR / f"{safe}.json"


def _extract_list_id(text: str) -> str | None:
    # Shared list mid: data=!4m...!2sLISTID or /lists/... patterns
    m = re.search(r"!2s([0-9A-Za-z_-]{10,})", text)
    if m:
        return m.group(1)
    m = re.search(r"1s([0-9A-Za-z_-]{10,})!2e", text)
    if m:
        return m.group(1)
    m = re.search(r"[?&]mid=([^&]+)", text)
    if m:
        return m.group(1)
    return None


def _resolve_list_id(url: str, list_id: str | None) -> tuple[str, str | None]:
    if list_id:
        return list_id, url
    # Short links: omit UA so Google returns proper redirects
    try:
        page = _http_get(url, browser_ua=False)
    except Exception:
        page = _http_get(url, browser_ua=True)
    # Prefer preload getlist href
    m = re.search(r'href="([^"]*entitylist/getlist[^"]*)"', page)
    if m:
        api = unescape(m.group(1))
        if api.startswith("/"):
            api = "https://www.google.com" + api
        lid = _extract_list_id(api) or _extract_list_id(page)
        if lid:
            return lid, url
        # Fetch via discovered API URL directly later — stash as special
        return "__api__", api
    lid = _extract_list_id(page) or _extract_list_id(url)
    if not lid:
        raise ValueError(
            "Could not find list id. Is the list shared (anyone with the link)?"
        )
    return lid, url


def _fetch_by_list_id(list_id: str) -> dict[str, Any]:
    api = (
        "https://www.google.com/maps/preview/entitylist/getlist"
        f"?authuser=0&hl=en&gl=us&pb=!1m1!1s{list_id}!2e2!3e2!4i10000!16b1"
    )
    raw = _http_get(api, browser_ua=True)
    return _parse_getlist(raw, list_id=list_id, source_url=None)


def _fetch_by_api_url(api_url: str) -> dict[str, Any]:
    # Bump page size if present
    if "!4i" not in api_url:
        api_url = api_url + ("&" if "?" in api_url else "?") + "pb=!4i10000"
    raw = _http_get(api_url, browser_ua=True)
    lid = _extract_list_id(api_url)
    return _parse_getlist(raw, list_id=lid, source_url=None)


def _parse_getlist(raw: str, list_id: str | None, source_url: str | None) -> dict[str, Any]:
    data = _strip_xssi(raw)
    root = data[0] if isinstance(data, list) and data else None
    if not isinstance(root, list):
        raise ValueError("Google returned no list. Is it shared (anyone with the link)?")
    items = root[8] if isinstance(root, list) and len(root) > 8 and root[8] else []
    places: list[dict[str, Any]] = []
    named = 0
    empty = 0
    for item in items:
        if not isinstance(item, list) or len(item) <= 2:
            continue
        name = item[2] if isinstance(item[2], str) else ""
        note = item[3] if len(item) > 3 and isinstance(item[3], str) else None
        place_info = item[1] if len(item) > 1 and isinstance(item[1], list) else None
        address = lat = lng = gpid = None
        if place_info:
            if len(place_info) > 2 and isinstance(place_info[2], str) and place_info[2]:
                address = place_info[2]
            elif len(place_info) > 4 and isinstance(place_info[4], str) and place_info[4]:
                address = place_info[4]
            if len(place_info) > 5 and isinstance(place_info[5], list) and len(place_info[5]) > 3:
                coords = place_info[5]
                if isinstance(coords[2], (int, float)):
                    lat = float(coords[2])
                if isinstance(coords[3], (int, float)):
                    lng = float(coords[3])
            if len(place_info) > 7 and isinstance(place_info[7], str):
                gpid = place_info[7]
        if name:
            named += 1
        else:
            empty += 1
        # The ids here (/g/…, /m/…) aren't the place ids Maps links take, so
        # link to a search for the place instead.
        gurl = None
        where = address or name
        if name and address and name not in address:
            where = f"{name}, {address}"
        if not where and lat is not None and lng is not None:
            where = f"{lat},{lng}"
        if where:
            gurl = "https://www.google.com/maps/search/?" + urllib.parse.urlencode(
                {"api": 1, "query": where}
            )
        places.append(
            {
                "name": name or None,
                "note": note or None,
                "address": address,
                "latitude": lat,
                "longitude": lng,
                "google_place_id": gpid,
                "google_maps_url": gurl,
            }
        )
    owner = None
    if isinstance(root, list) and len(root) > 3 and isinstance(root[3], list) and root[3]:
        owner = root[3][0] if isinstance(root[3][0], str) else None
    list_name = root[4] if isinstance(root, list) and len(root) > 4 else None
    return {
        "list_name": list_name,
        "owner": owner,
        "list_id": list_id,
        "source_url": source_url,
        "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "count": len(places),
        "named_count": named,
        "empty_name_count": empty,
        "places": places,
    }


def fetch_list(alias: str, *, force: bool = False) -> dict[str, Any]:
    cfg = _load_config()
    lists = cfg.get("lists") or {}
    if alias not in lists:
        raise KeyError(
            f"Unknown list alias '{alias}'. Known: {', '.join(sorted(lists)) or '(none)'}"
        )
    entry = lists[alias]
    url = entry.get("url") or ""
    list_id = entry.get("list_id")
    ttl_h = float(entry.get("ttl_hours", cfg.get("ttl_hours", DEFAULT_TTL_HOURS)))
    cache = _cache_path(alias)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if cache.exists() and not force:
        cached = json.loads(cache.read_text(encoding="utf-8"))
        fetched_at = cached.get("fetched_at")
        if fetched_at:
            try:
                ts = calendar.timegm(time.strptime(fetched_at, "%Y-%m-%dT%H:%M:%SZ"))
                if time.time() - ts < ttl_h * 3600:
                    return cached
            except Exception:
                pass

    lid, resolved = _resolve_list_id(url, list_id)
    if lid == "__api__":
        data = _fetch_by_api_url(resolved)  # type: ignore[arg-type]
    else:
        data = _fetch_by_list_id(lid)
    data["source_url"] = url or data.get("source_url")
    data["alias"] = alias
    # Persist discovered list_id back into config
    if data.get("list_id") and not entry.get("list_id"):
        entry["list_id"] = data["list_id"]
        lists[alias] = entry
        cfg["lists"] = lists
        _save_config(cfg)
    cache.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


def _fold(text: str) -> str:
    """Lowercase without accents, so "chamberi" finds "Chamberí"."""
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _haystack(place: dict[str, Any]) -> str:
    parts = [
        place.get("name") or "",
        place.get("note") or "",
        place.get("address") or "",
    ]
    return _fold(" ".join(parts))


def search_places(
    data: dict[str, Any],
    query: str,
    *,
    match: str = "all",
    limit: int | None = None,
) -> list[dict[str, Any]]:
    tokens = [t for t in re.split(r"\s+", _fold(query).strip()) if t]
    places = data.get("places") or []
    if not tokens:
        out = places
    else:
        out = []
        for p in places:
            h = _haystack(p)
            hits = sum(1 for t in tokens if t in h)
            if match == "any" and hits >= 1:
                out.append(p)
            elif match == "all" and hits == len(tokens):
                out.append(p)
    if limit is not None:
        out = out[: max(0, limit)]
    return out


def cmd_list_aliases(_: argparse.Namespace) -> int:
    cfg = _load_config()
    lists = cfg.get("lists") or {}
    if not lists:
        print("(no lists configured — copy lists.example.json to lists.json and add aliases)")
        return 0
    for alias, entry in sorted(lists.items()):
        print(f"{alias}\t{entry.get('name') or ''}\t{entry.get('url') or ''}")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    cfg = _load_config()
    lists = cfg.setdefault("lists", {})
    lists[args.alias] = {
        "name": args.name or args.alias,
        "url": args.url,
        "list_id": args.list_id,
    }
    # drop null list_id
    if not lists[args.alias]["list_id"]:
        lists[args.alias].pop("list_id", None)
    _save_config(cfg)
    print(f"added {args.alias}")
    return 0


def cmd_refresh(args: argparse.Namespace) -> int:
    data = fetch_list(args.alias, force=True)
    print(
        json.dumps(
            {
                "alias": args.alias,
                "list_name": data.get("list_name"),
                "count": data.get("count"),
                "named_count": data.get("named_count"),
                "fetched_at": data.get("fetched_at"),
                "cache": str(_cache_path(args.alias)),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    data = fetch_list(args.alias, force=args.refresh)
    hits = search_places(data, args.query, match=args.match, limit=args.limit)
    out = {
        "alias": args.alias,
        "list_name": data.get("list_name"),
        "query": args.query,
        "match": args.match,
        "total_in_list": data.get("count"),
        "hits": len(hits),
        "places": hits,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    data = fetch_list(args.alias, force=args.refresh)
    if args.summary:
        print(
            json.dumps(
                {
                    "alias": args.alias,
                    "list_name": data.get("list_name"),
                    "owner": data.get("owner"),
                    "count": data.get("count"),
                    "named_count": data.get("named_count"),
                    "fetched_at": data.get("fetched_at"),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Fetch and search shared Google Maps saved lists"
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("lists", help="Show configured aliases")
    s.set_defaults(func=cmd_list_aliases)

    s = sub.add_parser("add", help="Add or update a list alias")
    s.add_argument("alias")
    s.add_argument("url")
    s.add_argument("--name")
    s.add_argument("--list-id")
    s.set_defaults(func=cmd_add)

    s = sub.add_parser("refresh", help="Force-refresh cache for an alias")
    s.add_argument("alias")
    s.set_defaults(func=cmd_refresh)

    s = sub.add_parser("search", help="Search places in a list")
    s.add_argument("alias")
    s.add_argument("query")
    s.add_argument("--match", choices=["all", "any"], default="all")
    s.add_argument("--limit", type=int, default=None)
    s.add_argument("--refresh", action="store_true")
    s.set_defaults(func=cmd_search)

    s = sub.add_parser("show", help="Dump list (or summary)")
    s.add_argument("alias")
    s.add_argument("--summary", action="store_true")
    s.add_argument("--refresh", action="store_true")
    s.set_defaults(func=cmd_show)

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (KeyError, ValueError, urllib.error.URLError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
