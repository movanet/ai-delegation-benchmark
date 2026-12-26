# AI Delegation Benchmark

A Claude Code skill that measures, from your own working logs, **which legal-research tasks
you can safely hand to an AI assistant**.

It does not send test questions to a model. It reads the sessions you have already had with
Claude Code, counts the corrections you made, sorts them by task and by kind, and applies a
fixed rule to place each task in one of four bands:

| Band | Meaning |
|---|---|
| Hand it over | The AI does the work; you spot-check. |
| Hand it over, source open | Safe only when the AI works from a retrieved text and you check against that text. |
| AI drafts, you decide | A useful first pass that needs real rework. |
| You lead | The AI is a sparring partner, not the author. |

## What you get

- `results.json`: per task, the number of instances, corrections per instance, substantive
  errors per instance, the share of clean runs with a confidence interval, the critical-error
  rate, the band and the rule that produced it. Counts and rates only.
- `report.md`: the same as a readable table.
- A run card: date, version, window, labelling model and the models that did the work, so
  that a run next quarter can be compared with this one.

## Install

Clone the repository into your Claude Code skills folder:

```bash
git clone https://github.com/movanet/ai-delegation-benchmark ~/.claude/skills/ai-delegation-benchmark
```

Requirements: Claude Code, Python 3.9 or later. The scripts use only the standard library
(`python-docx` is optional, for comparing `.docx` drafts; `pytest` for the tests).

## Use

In Claude Code, ask:

> Run the delegation benchmark for the last six months.

The skill extracts the sessions, labels them with Sonnet subagents, checks the labels, and
reports. It will ask you to judge a small random sample by hand; until you do, the result is
marked provisional.

You can also run the stages yourself. See `SKILL.md` for the commands.

## Try it without your own data

```bash
python scripts/aggregate.py --chunks examples/synthetic/chunks --labels examples/synthetic/labels --out /tmp/demo --labeller synthetic
python -m pytest tests
```

The data in `examples/synthetic/` is invented by a script. It contains no real sessions.

## How it works, and what it cannot tell you

`METHOD.md` is the full design. Five points matter most:

1. **Measured, declared and derived figures are kept apart.** Correction counts are
   measured. How hard a task is to check and what an error would cost are declared by you on
   a written rubric. The band is derived from both by a published rule.
2. **Logs hold only the errors you caught.** A task that is hard to check will show few
   corrections because its errors go unseen. The band rule therefore lets the declared
   ratings override a clean record.
3. **A clean record can mean you stopped checking.** No correction has two readings: the
   output was right, or you trusted it and did not look. The log cannot tell them apart, so
   clean rates on tasks you are confident about are an upper bound.
4. **The bands describe the AI with its tools.** A legal database, a citation checker or a
   search tool is often why a task can be handed over at all. The tools module reads which
   tools were called in each session, names them beside each band, and marks a band "with
   tools" when it was earned that way. The band does not carry over to a bare chat window.
5. **The corrections are classified by a language model.** The method includes an agreement
   check between two labelling passes and a hand audit by you, with thresholds a run must
   pass before its bands are treated as more than provisional.

## Privacy

Your logs are read on your machine. The intermediate files that contain message text are
written to `runs/`, which is git-ignored. Labelling sends truncated messages to the model
that does the labelling, under your own account. The outputs meant for sharing contain no
text. Read `METHOD.md` section 11 before publishing anything.

## Other assistants

The pipeline needs only the chunk format described in `METHOD.md` section 5. To benchmark
another assistant, write an adapter that produces it; `scripts/extract_claude_code.py` is
the reference.

## Status

Version 1.2.0, 26 December 2026. The thresholds of the band rule are conventions fixed for
comparability, not values calibrated against outcomes. Issues and adapters are welcome.

Licence: MIT.

Developed at the Center for Regulation, Policy and Governance (CRPG), [crpg.id](https://crpg.id).
