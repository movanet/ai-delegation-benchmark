"""Module T: tie measured tool use to each task. See METHOD.md section 10.3."""
from __future__ import annotations

import json
from typing import Any, Dict, List

from benchlib import ROOT

SHOW_SHARE = 1 / 3      # a tool is listed for a task when used in at least a third of its sessions
DEPEND_SHARE = 0.5      # a task is tool-dependent when a source or check tool reaches half
DEPEND_ROLES = ("source", "check")


def load_roles(path: str | None = None) -> List[Dict[str, Any]]:
    with open(path or ROOT / "config" / "tool_roles.json", encoding="utf-8") as fh:
        return json.load(fh)["tools"]


def tools_for_task(session_ids: List[str], used: Dict[str, Dict[str, int]], roles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Share of a task's sessions in which each mapped tool was called at least once."""
    n = len(session_ids)
    rows = []
    for tool in roles:
        hits = sum(1 for sid in session_ids if any(m in used.get(sid, {}) for m in tool["match"]))
        if n and hits >= 2 and hits / n >= SHOW_SHARE:
            rows.append({"name": tool["name"], "role": tool["role"], "sessions": hits, "share": round(hits / n, 2)})
    rows.sort(key=lambda r: -r["share"])
    dependent = any(r["role"] in DEPEND_ROLES and r["share"] >= DEPEND_SHARE for r in rows)
    return {"tool_dependent": dependent, "tools": rows}
