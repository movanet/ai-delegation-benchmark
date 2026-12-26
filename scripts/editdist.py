"""Module C: measure how much of an AI draft the practitioner rewrote.

Usage:
    python editdist.py pairs.csv [--out runs/2026-12-26/edits.json]

pairs.csv has a header and three columns: task,draft,final
  task   a task code from config/tasks.json (usually T09, T10 or T12)
  draft  path to the text the AI produced (.md, .txt, or .docx with python-docx installed)
  final  path to the text after the practitioner's edits

Chat logs miss the corrections people make directly in a document. This counts them:
for each pair, the share of the draft's paragraphs that survive unchanged, and the
character-level similarity of the two texts. Output holds numbers only, no text.
"""
from __future__ import annotations

import argparse
import collections
import csv
import difflib
import json
import re
import statistics
from pathlib import Path
from typing import Any, Dict, List


def read_text(path: str) -> str:
    p = Path(path)
    if p.suffix.lower() == ".docx":
        try:
            import docx  # type: ignore
        except ImportError as exc:
            raise SystemExit("reading .docx needs: pip install python-docx") from exc
        return "\n\n".join(par.text for par in docx.Document(str(p)).paragraphs)
    return p.read_text(encoding="utf-8", errors="replace")


def paragraphs(text: str) -> List[str]:
    parts = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", text)]
    return [p for p in parts if len(p) >= 20]


def compare(draft: str, final: str) -> Dict[str, Any]:
    d, f = paragraphs(draft), paragraphs(final)
    final_set = set(f)
    kept = sum(1 for p in d if p in final_set)
    ratio = difflib.SequenceMatcher(None, " ".join(d), " ".join(f), autojunk=False).ratio()
    return {
        "draft_paragraphs": len(d),
        "final_paragraphs": len(f),
        "paragraphs_unchanged": round(kept / len(d), 2) if d else None,
        "similarity": round(ratio, 2),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("pairs")
    ap.add_argument("--out")
    args = ap.parse_args()

    by_task: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    with open(args.pairs, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            by_task[row["task"]].append(compare(read_text(row["draft"]), read_text(row["final"])))
    summary = {}
    for task, rows in sorted(by_task.items()):
        unchanged = [r["paragraphs_unchanged"] for r in rows if r["paragraphs_unchanged"] is not None]
        summary[task] = {
            "pairs": len(rows),
            "median_paragraphs_unchanged": round(statistics.median(unchanged), 2) if unchanged else None,
            "median_similarity": round(statistics.median(r["similarity"] for r in rows), 2),
        }
    text = json.dumps(summary, indent=1)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
