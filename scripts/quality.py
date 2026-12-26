"""Step 4: check how far the labels can be trusted.

    python quality.py validate  --chunks C --labels L
    python quality.py agreement --chunks C --labels L --second L2
    python quality.py sample    --chunks C --labels L --out audit_2026-12-26.csv [--n 60]
    python quality.py score     --csv audit_2026-12-26.csv

validate   schema check; exits 1 on any problem.
agreement  Cohen's kappa between two independent labelling passes (METHOD.md 8.1).
sample     draws turns for the practitioner to judge by hand (METHOD.md 8.2). The CSV holds
           message text: keep it local, it is git-ignored.
score      reads the judged CSV (column 'ok' = y or n) and reports labeller precision.
"""
from __future__ import annotations

import argparse
import csv
import random
import sys
from typing import Any, Dict, List, Tuple

from benchlib import cohen_kappa, load_config, load_dir, validate, wilson


def _turn_labels(labels: List[Dict[str, Any]], sessions: List[Dict[str, Any]]) -> Dict[Tuple[str, int], str]:
    """Label of every user turn in every legal session; unlabelled turns are 'N'."""
    n_turns = {s["id"]: len(s["turns"]) for s in sessions}
    out: Dict[Tuple[str, int], str] = {}
    for rec in labels:
        if not rec["legal"] or rec["id"] not in n_turns:
            continue
        for i in range(n_turns[rec["id"]]):
            out[(rec["id"], i)] = "N"
        for ev in rec.get("events", []):
            out[(rec["id"], ev["i"])] = ev["label"]
    return out


def cmd_validate(args: argparse.Namespace) -> None:
    problems = validate(load_dir(args.chunks, "chunk"), load_dir(args.labels, "labels"), load_config())
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("labels valid")


def cmd_agreement(args: argparse.Namespace) -> None:
    sessions = load_dir(args.chunks, "chunk")
    first, second = load_dir(args.labels, "labels"), load_dir(args.second, "labels")
    known = {s["id"] for s in sessions}
    first = [r for r in first if r["id"] in known]
    second = [r for r in second if r["id"] in known]
    legal_a = {r["id"]: r["legal"] for r in first}
    legal_b = {r["id"]: r["legal"] for r in second}
    shared = sorted(set(legal_a) & set(legal_b))
    kappa_legal = cohen_kappa([(str(legal_a[i]), str(legal_b[i])) for i in shared])
    a, b = _turn_labels(first, sessions), _turn_labels(second, sessions)
    keys = sorted(set(a) & set(b))
    kappa_turn = cohen_kappa([(a[k], b[k]) for k in keys])
    coarse = lambda x: "C" if x.startswith("C-") and x != "C-PROC" else "other"
    kappa_coarse = cohen_kappa([(coarse(a[k]), coarse(b[k])) for k in keys])
    tasks_a = {r["id"]: set(r["tasks"]) for r in first if r["legal"]}
    tasks_b = {r["id"]: set(r["tasks"]) for r in second if r["legal"]}
    both = [i for i in tasks_a if i in tasks_b]
    jaccard = sum(len(tasks_a[i] & tasks_b[i]) / len(tasks_a[i] | tasks_b[i]) for i in both) / max(1, len(both))
    print(f"sessions compared: {len(shared)}; turns compared: {len(keys)}")
    print(f"kappa, legal vs not legal:          {kappa_legal:.2f}")
    print(f"kappa, turn label (all codes):      {kappa_turn:.2f}")
    print(f"kappa, correction vs not:           {kappa_coarse:.2f}")
    print(f"mean Jaccard of task sets:          {jaccard:.2f}")
    print("METHOD.md 8.1: publish bands only when 'correction vs not' kappa is 0.60 or higher.")


def cmd_sample(args: argparse.Namespace) -> None:
    sessions = {s["id"]: s for s in load_dir(args.chunks, "chunk")}
    labels = load_dir(args.labels, "labels")
    turn_labels = _turn_labels(labels, list(sessions.values()))
    events = [k for k, v in turn_labels.items() if v != "N"]
    plain = [k for k, v in turn_labels.items() if v == "N" and k[1] > 0]
    rng = random.Random(args.seed)
    picked = rng.sample(events, min(args.n, len(events))) + rng.sample(plain, min(args.n // 2, len(plain)))
    rng.shuffle(picked)
    with open(args.out, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["session", "turn", "ai_said_before", "user_said", "label", "ok"])
        for sid, i in picked:
            turn = sessions[sid]["turns"][i]
            writer.writerow([sid, i, turn["prev"], turn["text"], turn_labels[(sid, i)], ""])
    print(f"wrote {len(picked)} turns to {args.out}; fill the 'ok' column with y or n, then run 'score'")


def cmd_score(args: argparse.Namespace) -> None:
    with open(args.csv, encoding="utf-8-sig", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["ok"].strip().lower() in ("y", "n")]
    if not rows:
        sys.exit("no judged rows: fill the 'ok' column with y or n")
    for name, subset in (("events", [r for r in rows if r["label"] != "N"]), ("no-event turns", [r for r in rows if r["label"] == "N"])):
        if subset:
            good = sum(1 for r in subset if r["ok"].strip().lower() == "y")
            lo, hi = wilson(good, len(subset))
            print(f"{name}: {good}/{len(subset)} judged correct ({good / len(subset):.0%}, 90% CI {lo:.0%} to {hi:.0%})")
    print("METHOD.md 8.2: publish bands only when event precision is 0.80 or higher.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Label quality checks for the delegation benchmark")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("validate", cmd_validate), ("agreement", cmd_agreement), ("sample", cmd_sample)):
        p = sub.add_parser(name)
        p.add_argument("--chunks", required=True)
        p.add_argument("--labels", required=True)
        p.set_defaults(fn=fn)
        if name == "agreement":
            p.add_argument("--second", required=True, help="labels directory of the second pass")
        if name == "sample":
            p.add_argument("--out", required=True)
            p.add_argument("--n", type=int, default=60)
            p.add_argument("--seed", type=int, default=42)
    p = sub.add_parser("score")
    p.add_argument("--csv", required=True)
    p.set_defaults(fn=cmd_score)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
