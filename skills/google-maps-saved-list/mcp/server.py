#!/usr/bin/env python3
"""Minimal MCP (stdio, newline-delimited JSON-RPC) for Google Maps saved lists.

Reuses scripts/maps_list.py — Python 3 stdlib only, no pip install.
Launch: python3 mcp/server.py  (from the skill directory)
     or: python3 /ABS/PATH/to/skills/google-maps-saved-list/mcp/server.py
"""
from __future__ import annotations

import json
import sys
import traceback
import urllib.error
from pathlib import Path
from typing import Any

# Import maps_list from sibling scripts/
_SKILL_ROOT = Path(__file__).resolve().parent.parent
_SCRIPTS = _SKILL_ROOT / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

import maps_list  # noqa: E402

SERVER_NAME = "google-maps-saved-list"
SERVER_VERSION = "1.0.0"
PROTOCOL_VERSION = "2024-11-05"

TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_aliases",
        "description": "List configured Google Maps saved-list aliases from lists.json.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "add_list",
        "description": (
            "Register or update a shared Google Maps list alias "
            "(anyone-with-link or public URL required)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "alias": {"type": "string", "description": "Short alias, e.g. restaurants"},
                "url": {"type": "string", "description": "Shared Maps list URL"},
                "name": {
                    "type": "string",
                    "description": "Optional display name",
                },
            },
            "required": ["alias", "url"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_list",
        "description": (
            "Search places in a saved list by tokens matching name, address, and note."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "alias": {"type": "string"},
                "query": {"type": "string"},
                "match": {
                    "type": "string",
                    "enum": ["all", "any"],
                    "default": "all",
                    "description": "all = every token must match; any = at least one",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "description": "Max places to return",
                },
                "refresh": {
                    "type": "boolean",
                    "default": False,
                    "description": "Bypass cache and re-fetch from Maps",
                },
            },
            "required": ["alias", "query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "refresh_list",
        "description": "Force-refresh the cached snapshot for an alias.",
        "inputSchema": {
            "type": "object",
            "properties": {"alias": {"type": "string"}},
            "required": ["alias"],
            "additionalProperties": False,
        },
    },
    {
        "name": "show_list_summary",
        "description": "Show summary metadata for a list (name, counts, fetched_at).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "alias": {"type": "string"},
                "refresh": {
                    "type": "boolean",
                    "default": False,
                    "description": "Bypass cache and re-fetch from Maps",
                },
            },
            "required": ["alias"],
            "additionalProperties": False,
        },
    },
]


def _log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def _send(msg: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(msg, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def _ok(req_id: Any, result: Any) -> None:
    _send({"jsonrpc": "2.0", "id": req_id, "result": result})


def _err(req_id: Any, code: int, message: str, data: Any = None) -> None:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    _send({"jsonrpc": "2.0", "id": req_id, "error": err})


def _text_result(payload: Any, *, is_error: bool = False) -> dict[str, Any]:
    if isinstance(payload, str):
        text = payload
    else:
        text = json.dumps(payload, ensure_ascii=False, indent=2)
    return {
        "content": [{"type": "text", "text": text}],
        "isError": is_error,
    }


def _tool_list_aliases(_args: dict[str, Any]) -> dict[str, Any]:
    cfg = maps_list._load_config()
    lists = cfg.get("lists") or {}
    out = [
        {
            "alias": alias,
            "name": entry.get("name") or "",
            "url": entry.get("url") or "",
            "list_id": entry.get("list_id"),
        }
        for alias, entry in sorted(lists.items())
    ]
    return {"aliases": out, "count": len(out)}


def _tool_add_list(args: dict[str, Any]) -> dict[str, Any]:
    alias = str(args["alias"]).strip()
    url = str(args["url"]).strip()
    name = args.get("name")
    if not alias or not url:
        raise ValueError("alias and url are required")
    cfg = maps_list._load_config()
    lists = cfg.setdefault("lists", {})
    entry: dict[str, Any] = {
        "name": (str(name).strip() if name else None) or alias,
        "url": url,
    }
    if alias in lists and lists[alias].get("list_id"):
        # keep discovered list_id unless URL changed
        if lists[alias].get("url") == url:
            entry["list_id"] = lists[alias]["list_id"]
    lists[alias] = entry
    maps_list._save_config(cfg)
    return {"added": alias, "name": entry["name"], "url": url}


def _tool_search_list(args: dict[str, Any]) -> dict[str, Any]:
    alias = str(args["alias"])
    query = str(args["query"])
    match = str(args.get("match") or "all")
    if match not in ("all", "any"):
        raise ValueError("match must be 'all' or 'any'")
    limit = args.get("limit")
    if limit is not None:
        limit = int(limit)
    refresh = bool(args.get("refresh") or False)
    data = maps_list.fetch_list(alias, force=refresh)
    hits = maps_list.search_places(data, query, match=match, limit=limit)
    return {
        "alias": alias,
        "list_name": data.get("list_name"),
        "query": query,
        "match": match,
        "total_in_list": data.get("count"),
        "hits": len(hits),
        "places": hits,
    }


def _tool_refresh_list(args: dict[str, Any]) -> dict[str, Any]:
    alias = str(args["alias"])
    data = maps_list.fetch_list(alias, force=True)
    return {
        "alias": alias,
        "list_name": data.get("list_name"),
        "count": data.get("count"),
        "named_count": data.get("named_count"),
        "fetched_at": data.get("fetched_at"),
        "cache": str(maps_list._cache_path(alias)),
    }


def _tool_show_list_summary(args: dict[str, Any]) -> dict[str, Any]:
    alias = str(args["alias"])
    refresh = bool(args.get("refresh") or False)
    data = maps_list.fetch_list(alias, force=refresh)
    return {
        "alias": alias,
        "list_name": data.get("list_name"),
        "owner": data.get("owner"),
        "count": data.get("count"),
        "named_count": data.get("named_count"),
        "fetched_at": data.get("fetched_at"),
    }


_HANDLERS = {
    "list_aliases": _tool_list_aliases,
    "add_list": _tool_add_list,
    "search_list": _tool_search_list,
    "refresh_list": _tool_refresh_list,
    "show_list_summary": _tool_show_list_summary,
}


def _call_tool(name: str, arguments: dict[str, Any] | None) -> dict[str, Any]:
    handler = _HANDLERS.get(name)
    if handler is None:
        return _text_result(f"Unknown tool: {name}", is_error=True)
    try:
        result = handler(arguments or {})
        return _text_result(result)
    except (KeyError, ValueError, urllib.error.URLError) as e:
        return _text_result(f"Error: {e}", is_error=True)
    except Exception as e:
        _log(traceback.format_exc())
        return _text_result(f"Internal error: {e}", is_error=True)


def _handle(msg: dict[str, Any]) -> None:
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    # Notifications (no id) — ignore after initialized
    if req_id is None:
        if method == "notifications/initialized":
            return
        if method == "notifications/cancelled":
            return
        return

    if method == "initialize":
        _ok(
            req_id,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
                "instructions": (
                    "Query shared Google Maps saved lists. "
                    "Lists must be shared (anyone-with-link or public). "
                    "Config: lists.json next to SKILL.md in the skill directory."
                ),
            },
        )
        return

    if method == "ping":
        _ok(req_id, {})
        return

    if method == "tools/list":
        _ok(req_id, {"tools": TOOLS})
        return

    if method == "tools/call":
        name = params.get("name") or ""
        arguments = params.get("arguments") or {}
        _ok(req_id, _call_tool(name, arguments))
        return

    if method in (
        "resources/list",
        "resources/templates/list",
        "prompts/list",
    ):
        key = "resources" if method.startswith("resources") else "prompts"
        if method == "resources/templates/list":
            _ok(req_id, {"resourceTemplates": []})
        else:
            _ok(req_id, {key: []})
        return

    _err(req_id, -32601, f"Method not found: {method}")


def main() -> int:
    _log(f"{SERVER_NAME} MCP server starting (skill root={_SKILL_ROOT})")
    # Ensure config path exists context is clear in logs
    _log(f"lists.json -> {maps_list.CONFIG_PATH}")
    try:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError as e:
                _log(f"invalid JSON: {e}")
                continue
            if isinstance(msg, list):
                for item in msg:
                    if isinstance(item, dict):
                        _handle(item)
            elif isinstance(msg, dict):
                _handle(msg)
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
