"""Module T: record which tools the assistant used in each extracted session.

Usage:
    python tools_used.py --chunks runs/2026-12-26/chunks --out runs/2026-12-26/tools.json

Reads the same Claude Code logs as the extractor, for the sessions already in the chunks,
and counts tool calls by name. Only names are kept, never arguments or results:
  - a connector tool is recorded by its server:      mcp:<server>
  - a skill by its name:                             skill:<name>
  - a shell command by its program name only:        cli:<program>
  - a subagent by its type:                          agent:<type>
  - any other tool by its own name:                  <Name>

Tool names can identify private systems. The output stays in the git-ignored runs/ folder;
aggregate.py publishes only the names you map in config/tool_roles.json or your local file.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, Optional

from benchlib import load_dir

SHELL_TOOLS = ("Bash", "PowerShell")
PROGRAM = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{1,30}$")
SKIP_PROGRAMS = {
    "cd", "ls", "cat", "echo", "grep", "sed", "awk", "head", "tail", "rm", "cp", "mv", "mkdir", "find",
    "export", "set", "for", "if", "while", "test", "true", "sleep", "wc", "sort", "tr", "cut", "xargs",
}


def _program(command: str) -> Optional[str]:
    """Program name of the first real command in a shell line, without any argument."""
    for part in re.split(r"&&|\|\||;|\n|\|", command):
        tokens = [t for t in part.strip().split() if "=" not in t.split("/")[0] or t.startswith(("/", "."))]
        if not tokens:
            continue
        name = tokens[0].strip("\"'&").replace("\\", "/").split("/")[-1].lower()
        name = re.sub(r"\.(exe|cmd|bat|ps1|sh)$", "", name)
        if PROGRAM.match(name) and name not in SKIP_PROGRAMS:
            return name
    return None


def family(block: Dict[str, Any]) -> Optional[str]:
    name = block.get("name") or ""
    inp = block.get("input") or {}
    if name.startswith("mcp__"):
        parts = name.split("__")
        return f"mcp:{parts[1]}" if len(parts) > 2 else None
    if name == "Skill":
        return f"skill:{inp.get('skill', 'unknown')}"
    if name in ("Agent", "Task"):
        return f"agent:{inp.get('subagent_type', 'general')}"
    if name in SHELL_TOOLS:
        prog = _program(str(inp.get("command", "")))
        return f"cli:{prog}" if prog else None
    return name or None


def count_tools(path: Path) -> Dict[str, int]:
    counts: collections.Counter = collections.Counter()
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"tool_use"' not in line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if rec.get("isSidechain") or rec.get("type") != "assistant":
                    continue
                content = (rec.get("message") or {}).get("content")
                if not isinstance(content, list):
                    continue
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_use":
                        fam = family(block)
                        if fam:
                            counts[fam] += 1
    except OSError:
        pass
    return dict(counts)


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--chunks", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--root", default=str(Path.home() / ".claude" / "projects"))
    args = ap.parse_args()

    wanted = {s["id"] for s in load_dir(args.chunks, "chunk")}
    found: Dict[str, Dict[str, int]] = {}
    for dirpath, _, files in os.walk(args.root):
        if "subagents" in dirpath or "tool-results" in dirpath:
            continue
        for name in files:
            if name.endswith(".jsonl") and name[:8] in wanted and name[:8] not in found:
                found[name[:8]] = count_tools(Path(dirpath) / name)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(found, fh, indent=1, sort_keys=True)
    totals: collections.Counter = collections.Counter()
    for counts in found.values():
        totals.update(counts.keys())
    print(f"{len(found)} of {len(wanted)} sessions found")
    for fam, n in totals.most_common(60):
        print(f"{n:4d} sessions  {fam}")


if __name__ == "__main__":
    main()
