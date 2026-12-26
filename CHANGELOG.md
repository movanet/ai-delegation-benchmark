# Changelog

Versioning follows `METHOD.md` section 13. Major: metrics, band rule or thresholds. Minor:
taxonomy, label set or labeller prompt. Patch: fixes that do not change results.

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
