"""Step 1: extract legal-work sessions from Claude Code transcripts into chunk files.

Usage:
    python extract_claude_code.py --since 2026-06-26 --out runs/2026-12-26/chunks

Reads the transcripts Claude Code keeps on this machine (~/.claude/projects), keeps the
sessions that started on or after --since and look like legal or policy work, and writes
chunkN.json files in the normalised session format described in METHOD.md section 5.

Nothing leaves the machine. The chunks hold truncated message text and belong in the
git-ignored runs/ folder.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

USER_CHARS = 450
PREV_CHARS = 220
CHUNK_CHARS = 45000

# Broad on purpose: the labeller decides what is legal work, this only drops the obvious rest.
LEGAL = re.compile(
    r"transcri|transkrip|notulen|minutes|peraturan|regulation|statute|pasal|provision|clause|"
    r"article \d|putusan|judgment|ruling|court|treaty|literatur|journal|footnote|catatan kaki|"
    r"citation|sitasi|summar|ringkas|translat|terjemah|naskah akademik|kajian|policy brief|"
    r"makalah|deliverable|comparative|perbandingan|batang tubuh|\bRUU\b|\bUU\b|legal|hukum|"
    r"reform|rekomendasi|kelembagaan|regulator|manuscript|reviewer|opinion|contract|kontrak",
    re.I,
)
WRAPPERS = re.compile(
    r"<system-reminder>.*?</system-reminder>|"
    r"<(command-[a-z]+|local-command-[a-z]+|task-notification|pasted_content[^>]*)>.*?</\1>",
    re.S,
)
SKIP_PREFIX = ("Caveat:", "[Request interrupted", "This session is being continued", "<")


def _text_of(content: Any) -> Optional[str]:
    """Return the plain text of a message content field, or None for tool traffic."""
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return None
    if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
        return None
    parts = [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
    return " ".join(parts) if parts else None


def _clean_user(raw: Optional[str]) -> Optional[str]:
    if raw is None:
        return None
    text = WRAPPERS.sub("", raw).strip()
    if not text or text.startswith(SKIP_PREFIX):
        return None
    return re.sub(r"\s+", " ", text)[:USER_CHARS]


def read_session(path: Path) -> Optional[Dict[str, Any]]:
    """Parse one transcript into the normalised session record."""
    turns: List[Dict[str, Any]] = []
    models: collections.Counter = collections.Counter()
    date: Optional[str] = None
    last_assistant = ""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if rec.get("isSidechain") or rec.get("isMeta"):
                    continue
                if date is None and rec.get("timestamp"):
                    date = rec["timestamp"][:10]
                msg = rec.get("message") or {}
                if rec.get("type") == "assistant":
                    if msg.get("model"):
                        models[msg["model"]] += 1
                    text = _text_of(msg.get("content"))
                    if text and text.strip():
                        last_assistant = re.sub(r"\s+", " ", text.strip())
                elif rec.get("type") == "user":
                    text = _clean_user(_text_of(msg.get("content")))
                    if text and (not turns or turns[-1]["text"] != text):
                        turns.append({"i": len(turns), "prev": last_assistant[-PREV_CHARS:], "text": text})
                        last_assistant = ""
    except OSError:
        return None
    if not turns or not date:
        return None
    model = models.most_common(1)[0][0] if models else "unknown"
    return {"id": path.stem[:8], "date": date, "model": model, "turns": turns}


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--since", required=True, help="first session date to include, YYYY-MM-DD")
    ap.add_argument("--out", required=True, help="output directory for chunkN.json")
    ap.add_argument("--root", default=str(Path.home() / ".claude" / "projects"))
    ap.add_argument("--min-hits", type=int, default=2, help="legal keyword hits needed to keep a session")
    args = ap.parse_args()

    kept: List[Dict[str, Any]] = []
    seen = 0
    for dirpath, _, files in os.walk(args.root):
        if "subagents" in dirpath or "tool-results" in dirpath:
            continue
        for name in files:
            if not name.endswith(".jsonl"):
                continue
            session = read_session(Path(dirpath) / name)
            if session is None or session["date"] < args.since:
                continue
            seen += 1
            joined = " ".join(t["text"] for t in session["turns"])
            if len(LEGAL.findall(joined)) >= args.min_hits:
                kept.append(session)

    if not kept:
        raise SystemExit(f"no legal-work sessions found since {args.since} ({seen} sessions scanned)")
    sizes = [len(json.dumps(s, ensure_ascii=False)) for s in kept]
    n_chunks = max(1, round(sum(sizes) / CHUNK_CHARS))
    chunks: List[List[Dict[str, Any]]] = [[] for _ in range(n_chunks)]
    load = [0] * n_chunks
    for size, session in sorted(zip(sizes, kept), key=lambda p: -p[0]):
        k = load.index(min(load))
        chunks[k].append(session)
        load[k] += size
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for k, chunk in enumerate(chunks):
        chunk.sort(key=lambda s: (s["date"], s["id"]))
        with open(out / f"chunk{k}.json", "w", encoding="utf-8", newline="\n") as fh:
            json.dump(chunk, fh, ensure_ascii=False, indent=1)
    manifest = {
        "since": args.since,
        "first_session": min(s["date"] for s in kept),
        "last_session": max(s["date"] for s in kept),
        "sessions_scanned": seen,
        "sessions_kept": len(kept),
        "user_turns": sum(len(s["turns"]) for s in kept),
        "chunks": n_chunks,
        "adapter": "claude_code",
    }
    with open(out / "manifest.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, indent=1)
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
