# Changelog

Versioning follows `METHOD.md` section 13. Major: metrics, band rule or thresholds. Minor:
taxonomy, label set or labeller prompt. Patch: fixes that do not change results.

## 1.2.0 (2026-12-26)

- Module T, tools: `scripts/tools_used.py` counts tool calls by name in the extracted
  sessions; `aggregate.py --tools` names the tools behind each band and marks a task
  "with tools" when a source or check tool was called in at least half of its sessions.
  The band rule is unchanged; the mark is a condition on the band. Results stay comparable
  with 1.1.0.
- New limit, trust bias (METHOD.md section 9): a session with no correction may be one the
  practitioner trusted and did not check. Stated in every report.

## 1.1.0 (2026-12-26)

Changes after the first field run.

- Labeller prompt 1.1: adds an explicit test for a correction (the message must point at
  something wrong in the AI's output and could not have followed a faultless output), a
  test for steering, and three close-call rules (rewrite requests, "have you done this"
  questions, irritation without a stated error).
- Default labeller is now a Sonnet-class model. In the first field run (60 sessions, 608
  turns) a Haiku-class labeller under prompt 1.0 agreed poorly with a Sonnet second pass
  (kappa 0.31 on correction against not, measured on 23 sessions) and called about twice
  as many corrections. Two independent Sonnet passes under prompt 1.1 reached kappa 0.88.
- `quality.py agreement` now accepts a second pass that covers only some of the chunks.
- Runs labelled under prompt 1.0 are not comparable with runs under 1.1.

## 1.0.0 (2026-12-26)

First release.

- Taxonomy 1.0: seventeen task types, seven event labels, three severity levels.
- Labeller prompt 1.0.
- Metrics: corrections per instance, substantive errors per instance, substantive share,
  clean-run rate with a 90% Wilson interval, critical rate, severity load, steering.
- Band rule with four bands and a minimum of five instances per task.
- Quality checks: validation, two-pass agreement (Cohen's kappa), hand audit with precision.
- Optional modules: document edits (`editdist.py`), fabrication probes (protocol only).
- Reference adapter for Claude Code logs.
