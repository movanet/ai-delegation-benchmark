"""Shared loading, validation and statistics for the delegation benchmark."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
CORRECTION_LABELS = ("C-FACT", "C-SRC", "C-LANG", "C-INST", "C-FORM")
SUBSTANTIVE_LABELS = ("C-FACT", "C-SRC")
Z90 = 1.645


def load_config() -> Dict[str, Any]:
    with open(ROOT / "config" / "tasks.json", encoding="utf-8") as fh:
        return json.load(fh)


def load_dir(path: str, prefix: str) -> List[Dict[str, Any]]:
    """Load and concatenate every <prefix>N.json list in a directory."""
    records: List[Dict[str, Any]] = []
    files = sorted(Path(path).glob(f"{prefix}*.json"))
    if not files:
        raise SystemExit(f"no {prefix}*.json files in {path}")
    for file in files:
        with open(file, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, list):
            raise SystemExit(f"{file}: expected a JSON list")
        records.extend(data)
    return records


def validate(sessions: List[Dict[str, Any]], labels: List[Dict[str, Any]], cfg: Dict[str, Any]) -> List[str]:
    """Return a list of problems; empty means the labels are usable."""
    problems: List[str] = []
    task_codes = {t["code"] for t in cfg["tasks"]}
    label_codes = set(cfg["labels"])
    by_id = {s["id"]: s for s in sessions}
    seen = set()
    for rec in labels:
        sid = rec.get("id")
        if sid not in by_id:
            problems.append(f"{sid}: not in the chunks")
            continue
        if sid in seen:
            problems.append(f"{sid}: labelled twice")
        seen.add(sid)
        if not isinstance(rec.get("legal"), bool):
            problems.append(f"{sid}: 'legal' must be true or false")
        tasks = rec.get("tasks", [])
        for code in tasks:
            if code not in task_codes:
                problems.append(f"{sid}: unknown task {code}")
        if rec.get("legal") and not tasks:
            problems.append(f"{sid}: legal session without a task")
        n_turns = len(by_id[sid]["turns"])
        used = set()
        for ev in rec.get("events", []):
            i = ev.get("i")
            if not isinstance(i, int) or not 0 <= i < n_turns:
                problems.append(f"{sid}: event index {i} out of range")
            elif i in used:
                problems.append(f"{sid}: turn {i} labelled twice")
            used.add(i)
            if ev.get("label") not in label_codes:
                problems.append(f"{sid}: unknown label {ev.get('label')}")
            if ev.get("label") in CORRECTION_LABELS:
                if ev.get("sev") not in (1, 2, 3):
                    problems.append(f"{sid}: correction at turn {i} needs sev 1, 2 or 3")
                if ev.get("task") not in tasks:
                    problems.append(f"{sid}: correction at turn {i} names a task not listed for the session")
    for sid in by_id:
        if sid not in seen:
            problems.append(f"{sid}: not labelled")
    return problems


def wilson(successes: int, n: int, z: float = Z90) -> Tuple[float, float]:
    """Wilson score interval for a proportion."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def cohen_kappa(pairs: List[Tuple[str, str]]) -> float:
    """Cohen's kappa for two raters over the same items."""
    n = len(pairs)
    if n == 0:
        return float("nan")
    cats = sorted({c for pair in pairs for c in pair})
    observed = sum(1 for a, b in pairs if a == b) / n
    expected = sum(
        (sum(1 for a, _ in pairs if a == c) / n) * (sum(1 for _, b in pairs if b == c) / n) for c in cats
    )
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)
