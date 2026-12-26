"""Step 3: turn labelled sessions into per-task metrics, delegation bands and a report.

Usage:
    python aggregate.py --chunks runs/2026-12-26/chunks --labels runs/2026-12-26/labels \
        --out runs/2026-12-26 [--declared my_declared.json] [--labeller claude-haiku-5-5]

Writes results.json (counts and rates only, safe to share) and report.md.
The formulas and the band rule are specified in METHOD.md sections 6 and 7.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

from toolmap import load_roles, tools_for_task
from benchlib import CORRECTION_LABELS, ROOT, SUBSTANTIVE_LABELS, load_config, load_dir, validate, wilson

MIN_N = 5
BAND_NAMES = {
    "hand_over": "Hand it over",
    "source_open": "Hand it over, source open",
    "draft": "AI drafts, you decide",
    "lead": "You lead",
    "insufficient": "Not enough data",
}


def band_for(m: Dict[str, Any], task: Dict[str, Any]) -> Tuple[str, str]:
    """Apply the band rule of METHOD.md section 7. Returns (band, rule that fired)."""
    k, h = task["checkability"], task["stakes"]
    if m["n"] < MIN_N:
        return "insufficient", f"fewer than {MIN_N} task instances"
    if m["critical_rate"] >= 0.25:
        return "lead", "a critical correction in at least 1 of 4 instances"
    if k == 3 and h == 3:
        return "lead", "cannot be checked against a text and the stakes are binding"
    if m["substantive_per_instance"] >= 0.5:
        return "draft", "at least one substantive error per two instances"
    if m["clean_rate"] < 0.4:
        return "draft", "fewer than 40% of instances needed no correction"
    if k == 3:
        return "draft", "cannot be checked against a text"
    if h == 3 and m["substantive_per_instance"] >= 0.2:
        return "draft", "binding stakes with a substantive error in 1 of 5 instances"
    if m["substantive_per_instance"] >= 0.1:
        return "source_open", "a substantive error in at least 1 of 10 instances"
    if h == 3:
        return "source_open", "binding stakes"
    if task["source_dependent"]:
        return "source_open", "the answer lives in a source text"
    return "hand_over", "no rule for a stricter band fired"


def compute(
    sessions: List[Dict[str, Any]],
    labels: List[Dict[str, Any]],
    cfg: Dict[str, Any],
    used: Dict[str, Dict[str, int]] | None = None,
    roles: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    by_id = {s["id"]: s for s in sessions}
    legal = [r for r in labels if r["legal"]]
    per_task: Dict[str, Dict[str, Any]] = {}
    for task in cfg["tasks"]:
        code = task["code"]
        inst = [r for r in legal if code in r["tasks"]]
        counts: collections.Counter = collections.Counter()
        clean = critical = 0
        for rec in inst:
            evs = [e for e in rec.get("events", []) if e.get("task") == code and e["label"] in CORRECTION_LABELS]
            for e in evs:
                counts[e["label"]] += 1
            clean += 0 if evs else 1
            critical += 1 if any(e["sev"] == 3 for e in evs) else 0
            counts["S"] += sum(1 for e in rec.get("events", []) if e["label"] == "S" and e.get("task") == code)
            counts["sev_weight"] += sum(e["sev"] for e in evs)
        n = len(inst)
        corrections = sum(counts[c] for c in CORRECTION_LABELS)
        substantive = sum(counts[c] for c in SUBSTANTIVE_LABELS)
        lo, hi = wilson(clean, n)
        m = {
            "n": n,
            "corrections": corrections,
            "by_label": {c: counts[c] for c in CORRECTION_LABELS},
            "steering": counts["S"],
            "corrections_per_instance": round(corrections / n, 2) if n else None,
            "substantive_per_instance": round(substantive / n, 2) if n else 0.0,
            "substantive_share": round(substantive / corrections, 2) if corrections else None,
            "severity_load": round(counts["sev_weight"] / n, 2) if n else None,
            "clean_rate": round(clean / n, 2) if n else 0.0,
            "clean_rate_ci90": [round(lo, 2), round(hi, 2)],
            "critical_rate": round(critical / n, 2) if n else 0.0,
        }
        m["band"], m["band_reason"] = band_for(m, task)
        if used is not None and n >= MIN_N:
            m.update(tools_for_task([r["id"] for r in inst], used, roles or []))
        per_task[code] = {"name": task["name"], "checkability": task["checkability"], "stakes": task["stakes"], **m}

    kept = [by_id[r["id"]] for r in legal]
    all_events = [e for r in legal for e in r.get("events", [])]
    return {
        "legal_sessions": len(legal),
        "labelled_sessions": len(labels),
        "user_turns": sum(len(s["turns"]) for s in kept),
        "first_session": min((s["date"] for s in kept), default=None),
        "last_session": max((s["date"] for s in kept), default=None),
        "models": dict(collections.Counter(s["model"] for s in kept).most_common()),
        "label_totals": dict(collections.Counter(e["label"] for e in all_events).most_common()),
        "tools_measured": used is not None,
        "tasks": per_task,
    }


def render(res: Dict[str, Any]) -> str:
    run = res["run"]
    lines = [
        f"# Delegation benchmark report: {run['date']}",
        "",
        f"Benchmark v{run['benchmark_version']}, taxonomy v{run['taxonomy_version']}, labeller `{run['labeller']}`.",
        f"{res['legal_sessions']} legal-work sessions ({res['first_session']} to {res['last_session']}), "
        f"{res['user_turns']} user turns, out of {res['labelled_sessions']} sessions labelled.",
        "",
        "| Task | n | Corrections / instance | Substantive / instance | Clean runs (90% CI) | Critical | Band | Why |",
        "|---|---:|---:|---:|---:|---:|---|---|",
    ]
    order = ["hand_over", "source_open", "draft", "lead", "insufficient"]
    rows = sorted(res["tasks"].items(), key=lambda kv: (order.index(kv[1]["band"]), -kv[1]["n"]))
    for code, m in rows:
        if m["n"] == 0:
            continue
        ci = f"{m['clean_rate']:.0%} ({m['clean_rate_ci90'][0]:.0%} to {m['clean_rate_ci90'][1]:.0%})"
        lines.append(
            f"| {code} {m['name']} | {m['n']} | {m['corrections_per_instance']} | {m['substantive_per_instance']} | "
            f"{ci} | {m['critical_rate']:.0%} | {BAND_NAMES[m['band']]} | {m['band_reason']} |"
        )
    lines += [
        "",
        "Corrections by kind across all legal sessions: "
        + ", ".join(f"{k} {v}" for k, v in res["label_totals"].items()) + ".",
        "",
        "Models that did the work: " + ", ".join(f"`{k}` {v}" for k, v in res["models"].items()) + ".",
        "",
        "Read with METHOD.md section 9. The logs hold only the errors the practitioner caught; "
        "checkability and stakes are declared, not measured. A session with no correction may be a "
        "session where the practitioner trusted the output and did not check it (trust bias, 9.2).",
    ]
    if res.get("tools_measured"):
        lines += ["", "## Tools behind each band", "",
                  "A band marked *with tools* was earned with the tools listed and does not carry over to a bare chat window. "
                  "Share = sessions of that task in which the tool was called (session level, METHOD.md 10.3).", "",
                  "| Task | Band | With tools | Tools (share of sessions) |", "|---|---|---|---|"]
        for code, m in rows:
            if "tools" in m:
                listed = ", ".join(f"{t['name']} {t['share']:.0%}" for t in m["tools"]) or "none mapped"
                lines.append(f"| {code} {m['name']} | {BAND_NAMES[m['band']]} | {'yes' if m['tool_dependent'] else 'no'} | {listed} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--chunks", required=True)
    ap.add_argument("--labels", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--declared", help="JSON {task code: {checkability, stakes}} overriding the defaults")
    ap.add_argument("--labeller", default="unspecified", help="model id of the labeller, for the run card")
    ap.add_argument("--tools", help="tools.json written by tools_used.py (module T)")
    ap.add_argument("--tool-roles", help="your own tool map; default config/tool_roles.json")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    args = ap.parse_args()

    cfg = load_config()
    if args.declared:
        with open(args.declared, encoding="utf-8") as fh:
            overrides = json.load(fh)
        for task in cfg["tasks"]:
            task.update(overrides.get(task["code"], {}))
    sessions = load_dir(args.chunks, "chunk")
    labels = load_dir(args.labels, "labels")
    problems = validate(sessions, labels, cfg)
    if problems:
        raise SystemExit("labels are not valid:\n  " + "\n  ".join(problems[:40]))

    used = None
    if args.tools:
        with open(args.tools, encoding="utf-8") as fh:
            used = json.load(fh)
    res = compute(sessions, labels, cfg, used, load_roles(args.tool_roles) if used is not None else None)
    res["run"] = {
        "date": args.date,
        "benchmark_version": (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        "taxonomy_version": cfg["taxonomy_version"],
        "labeller": args.labeller,
        "min_n": MIN_N,
        "declared_overrides": bool(args.declared),
    }
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "results.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    with open(out / "report.md", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(res))
    print(render(res))


if __name__ == "__main__":
    main()
