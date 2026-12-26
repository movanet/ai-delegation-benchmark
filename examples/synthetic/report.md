# Delegation benchmark report: 2026-12-26

Benchmark v1.0.0, taxonomy v1.0, labeller `synthetic`.
77 legal-work sessions (2026-07-01 to 2026-12-27), 451 user turns, out of 83 sessions labelled.

| Task | n | Corrections / instance | Substantive / instance | Clean runs (90% CI) | Critical | Band | Why |
|---|---:|---:|---:|---:|---:|---|---|
| T01 Transcribing meetings and interviews | 12 | 0.08 | 0.0 | 92% (70% to 98%) | 0% | Hand it over, source open | the answer lives in a source text |
| T04 Collecting legal texts | 10 | 0.1 | 0.0 | 90% (65% to 98%) | 0% | Hand it over, source open | the answer lives in a source text |
| T02 Checking citations and footnotes | 9 | 0.11 | 0.0 | 89% (62% to 97%) | 0% | Hand it over, source open | the answer lives in a source text |
| T09 Writing formal legal and policy prose | 15 | 2.13 | 0.33 | 0% (0% to 15%) | 0% | AI drafts, you decide | fewer than 40% of instances needed no correction |
| T05 Finding and quoting provisions | 14 | 0.5 | 0.36 | 57% (36% to 76%) | 7% | AI drafts, you decide | binding stakes with a substantive error in 1 of 5 instances |
| T07 Checking legal status | 8 | 1.25 | 1.0 | 38% (16% to 65%) | 25% | You lead | a critical correction in at least 1 of 4 instances |
| T13 Reform advice: recommending a design | 6 | 2.17 | 1.33 | 0% (0% to 31%) | 50% | You lead | a critical correction in at least 1 of 4 instances |
| T16 Producing documents, slides and diagrams | 3 | 0.67 | 0.0 | 33% (8% to 75%) | 0% | Not enough data | fewer than 5 task instances |

Corrections by kind across all legal sessions: S 64, C-INST 19, C-FORM 15, C-FACT 13, C-SRC 13, C-LANG 7.

Models that did the work: `model-a` 40, `model-b` 37.

Read with METHOD.md section 9. The logs hold only the errors the practitioner caught; checkability and stakes are declared, not measured.
