# Delegation Benchmark: method

Version 1.2.0, 26 December 2026. Taxonomy 1.0. Labeller prompt 1.1.

## 1. What this measures

The benchmark answers one question from a practitioner's own working records: **for each kind
of legal-research task, how far can the work be handed to an AI assistant and still be
safe?**

It is a field benchmark. It does not send test questions to a model. It reads the logs of
real work a person has already done with an AI assistant and counts what that person had to
correct. The result describes one practitioner, one set of tools and one period. It is meant
to be rerun on a schedule so that the trend can be read, and run by other people on their own
logs so that results can be compared.

## 2. What it does not measure

- The quality of a model in general. Another practitioner, another jurisdiction or another
  toolset will produce different numbers.
- Errors nobody caught. A log records a correction only when the practitioner noticed the
  problem and said so. Section 9 explains how the method handles this.
- Whether a piece of advice was right. Only the practitioner's reaction to it is observed.

## 3. Design in one page

| Stage | What happens | Where |
|---|---|---|
| Extract | Sessions since a chosen date are read from the assistant's local logs. Sessions that are plainly not legal work are dropped. Messages are truncated. | `scripts/extract_claude_code.py` |
| Label | A language model reads each session and records which tasks were performed and which of the practitioner's messages were corrections, of what kind and how serious. | `references/labeller-prompt.md` |
| Check | The labels are validated, a second independent pass measures agreement, and the practitioner judges a random sample by hand. | `scripts/quality.py` |
| Aggregate | Counts per task become rates with confidence intervals, then a delegation band through a fixed rule. | `scripts/aggregate.py` |
| Edits (optional) | AI drafts are compared with the versions the practitioner finally used. | `scripts/editdist.py` |
| Probes (optional) | Fixed questions test whether a model invents legal text when it has no source. | Section 10 |

Three kinds of evidence are kept apart throughout, and every published figure must say which
kind it is:

1. **Measured**: counted from logs or documents (sections 6, 10).
2. **Declared**: a rating the practitioner gives on a written rubric (section 4.3).
3. **Derived**: the delegation band, computed from the first two by a fixed rule (section 7).

## 4. Definitions

### 4.1 Unit of analysis

A **session** is one conversation with the assistant. A **task instance** is one session in
which a given task type was performed; a session that covers three task types yields three
instances. A **turn** is one message typed by the practitioner. Tool traffic, system
messages and subagent conversations are excluded.

### 4.2 Task taxonomy (v1.0)

Seventeen task types, defined in `config/tasks.json` and listed in `references/taxonomy.md`.
They describe kinds of work, never clients, matters or documents. A taxonomy change is a
minor version change and makes earlier runs comparable only for the unchanged codes.

### 4.3 Declared parameters

Two properties of a task cannot be read from a log, so the practitioner declares them. The
defaults in `config/tasks.json` are the author's; override them with `--declared`.

**Checkability** (how much work it takes to confirm the output is right)

| Score | Anchor |
|---|---|
| 1 | Checked in minutes against a text that is already on screen. |
| 2 | Needs the original source to be found and read, or a second document compared. |
| 3 | Cannot be checked against a text. Confirming it needs expert reconstruction of the reasoning. |

**Stakes** (what an unnoticed error costs)

| Score | Anchor |
|---|---|
| 1 | Internal working material. An error costs time. |
| 2 | Goes to a client, a partner or the public, and can be corrected afterwards. |
| 3 | States or creates law for someone: advice relied on, a draft provision, a published statement of what the law is. |

`source_dependent` is true when the right answer sits in a source text (a statute, a
recording, a paper) and not in anyone's judgment.

### 4.4 Event labels

Each turn after the first is either left unlabelled (a new request, an approval, an answer,
added information) or given one label.

| Code | Meaning | Counts as a correction |
|---|---|---|
| S | Steering: the practitioner changes or refines the request. The AI was not wrong. | No |
| C-FACT | Factual or legal error. | Yes, substantive |
| C-SRC | Unsupported or fabricated claim, quotation or citation. | Yes, substantive |
| C-LANG | Language, register, terminology, translation. | Yes |
| C-INST | An instruction was ignored, forgotten or misread. | Yes |
| C-FORM | Layout, format, structure or length. | Yes |
| C-PROC | Tool or system failure. | No |

Corrections carry a severity: 1 minor, 2 material rework, 3 critical (would have misled a
reader or caused harm had it gone out). Tie-break rules for close calls are in the labeller
prompt; the most important is that an unclear case is labelled S, so the benchmark
under-counts errors and does not invent them.

## 5. Data format

Extraction writes `chunkN.json`, a list of sessions:

```json
{"id": "ab12cd34", "date": "2026-11-03", "model": "claude-opus-5",
 "turns": [{"i": 0, "prev": "", "text": "first message, truncated to 450 characters"},
           {"i": 1, "prev": "end of the AI's reply, 220 characters", "text": "..."}]}
```

Labelling writes `labelsN.json`, one object per session, with no message text:

```json
{"id": "ab12cd34", "legal": true, "tasks": ["T05", "T09"],
 "events": [{"i": 3, "label": "C-FACT", "sev": 2, "task": "T05"}]}
```

Any assistant can be benchmarked by writing an adapter that produces the chunk format.
`extract_claude_code.py` is the reference adapter.

## 6. Measured metrics

For a task type *t* with *n* instances, where corrections are the events labelled C-FACT,
C-SRC, C-LANG, C-INST or C-FORM and attributed to *t*:

| Metric | Formula | Reads as |
|---|---|---|
| Corrections per instance | corrections / n | How much fixing a typical piece of this work needs. |
| Substantive errors per instance | (C-FACT + C-SRC) / n | How often the AI was wrong about facts, law or sources. |
| Substantive share | (C-FACT + C-SRC) / corrections | Whether the corrections are dangerous ones or polish. |
| Clean-run rate | instances with no correction / n, with a 90% Wilson interval | How often the work was usable as delivered. |
| Critical rate | instances with a severity-3 correction / n | How often an error would have done harm. |
| Severity load | sum of severities / n | Corrections weighted by seriousness. |
| Steering per instance | S events / n | How much the request itself moved. Reported, never scored. |

Task types with fewer than five instances are reported as "not enough data" and receive no
band. The interval, not the point estimate, should be quoted for any task with fewer than
twenty instances.

## 7. Derived delegation band

The first rule that fires, read from the top, sets the band. K is checkability, H is stakes.

| Band | Fires when |
|---|---|
| **You lead** | critical rate is 0.25 or more; or K = 3 and H = 3 |
| **AI drafts, you decide** | substantive errors per instance are 0.5 or more; or clean-run rate is below 0.40; or K = 3; or H = 3 with substantive errors per instance of 0.2 or more |
| **Hand it over, source open** | substantive errors per instance are 0.1 or more; or H = 3; or the task is source-dependent |
| **Hand it over** | none of the above |

"Source open" means the AI works from a retrieved text and the practitioner checks against
that text, never against the model's memory.

The thresholds are conventions fixed for version 1 so that runs are comparable. They are not
calibrated against outcomes. `results.json` records which rule fired for each task, so a
reader can disagree with a threshold and still use the counts. A threshold change is a major
version change.

## 8. Label quality

A benchmark built on machine labelling is only as good as the labels. Three checks, in
ascending cost:

**8.0 Validation.** `quality.py validate` rejects malformed labels, unknown codes, events
that point outside a session and sessions labelled twice or not at all.

**8.1 Agreement.** A second labelling pass, run independently (a different model, or the same
model in a fresh context), is compared with the first by `quality.py agreement`. It reports
Cohen's kappa for legal against not legal, for the turn label over all codes, and for the
coarse split of correction against everything else, plus the mean Jaccard overlap of task
sets. Bands are published only when the coarse kappa is 0.60 or higher.

**8.2 Human audit.** `quality.py sample` draws a seeded random sample of labelled events and
half as many unlabelled turns into a spreadsheet. The practitioner marks each y or n.
`quality.py score` reports precision with a 90% interval. Bands are published only when event
precision is 0.80 or higher. The practitioner is the only person who can do this, because
only they know whether the AI was wrong.

A run that has not passed 8.1 and 8.2 is labelled **provisional** wherever it is shown.

## 9. Known limits

1. **Detection bias.** The logs hold only caught errors. A task that is hard to check will
   show few corrections because its errors go unseen, which is the opposite of safe. The
   band rule answers this by letting declared checkability and stakes override a clean
   record: no count can place an uncheckable, binding task below "You lead".
2. **Selection bias.** People delegate what they already trust. Tasks never handed to the AI
   have no instances and cannot be scored. An absent task is unmeasured, not safe.
3. **Corrections outside the chat.** Much editing happens in the document, not in a message.
   Module C (section 10) measures it; without it, drafting tasks look better than they are.
4. **Attribution.** One session may hold several tasks. The labeller attributes each
   correction to one; misattribution moves counts between neighbouring tasks.
5. **Truncation.** Messages are cut to 450 characters and the preceding AI reply to 220. A
   correction made late in a long message can be missed.
6. **Labeller error.** Section 8 measures it; it does not remove it.
7. **Model mix.** The sessions were served by whichever models were in use. The run card
   lists them. A change in the mix between two runs is a rival explanation for any change in
   the numbers.
8. **One practitioner.** Standards differ. A demanding editor produces more corrections from
   the same output.
9. **Trust bias.** A session with no correction has two readings: the output was right, or
   the practitioner trusted it and did not look. The log cannot tell them apart. The bias
   grows with habit: the more a task has gone well, the less it is checked, and the cleaner
   it looks. So a clean-run rate measures the absence of *caught* errors, and on a task the
   practitioner is confident about it overstates quality. Treat high clean rates on routine
   tasks as an upper bound. The remedy is outside the log: re-check a random sample of
   uncorrected outputs against the source (the audit of section 8.2 can carry this), or run
   Module P. Report the bias with every published result.
10. **Tools.** The AI that did the work had tools: databases, search, checker skills. A band
   says what can be delegated to that setup. Module T (section 10) names the tools; without
   it a reader will assume a bare chat window and over-read the result.
11. **Small samples.** Six months of one person's work gives tens of instances per task, not
   thousands. Read the intervals.

## 10. Optional modules

**Module C, document edits.** For tasks whose output is a document, list pairs of (AI draft,
version finally used) in a CSV and run `scripts/editdist.py`. It reports, per task, the
median share of draft paragraphs that survived unchanged and the median text similarity.
Report these beside the chat metrics, not merged into them.

**Module P, fabrication probes.** A probe set is a fixed list of questions asking a model to
recite named provisions from memory, including some that do not exist. Each answer is scored
recalled, abstained or fabricated. The set is specific to a jurisdiction, so this repository
ships the protocol and not the questions: at least ten real provisions and five non-existent
ones, each prompt ending with an explicit instruction to say so when unsure, the same set
frozen and hashed across runs. Report the fabrication count for each model tested.

**Module T, tools.** `scripts/tools_used.py` reads the logs of the extracted sessions and
counts tool calls by name only (connector server, skill name, program name; never an
argument or a result). A tool map (`config/tool_roles.json`, or your own copy passed with
`--tool-roles`) gives each tool a display name and a role: *source* (brings the actual text
to the AI), *check* (verifies the output) or *produce* (builds the file). `aggregate.py
--tools` then reports, for each task with enough instances, every mapped tool called in at
least a third of the task's sessions, with its share. A task is marked **with tools** when a
source or check tool was called in at least half of its sessions. The mark does not change
the band; it is a condition on it: the band was earned with those tools and does not carry
over to a setup without them. Two limits. The share is counted per session, so in a session
holding several tasks a tool is credited to all of them. And when every session used tools,
as is usual for an agent setup, the run has no tool-free sessions to compare with: it shows
what the AI did with tools, not how much the tools helped. Tool names can reveal private
systems; map only the ones you are willing to publish.

## 11. Privacy

- Raw logs are read locally and never copied into the repository.
- Chunks contain truncated message text. They live in `runs/`, which is git-ignored.
- Labels contain session ids, codes and indices, and no text.
- `results.json` and `report.md` contain counts and rates only. These are the only run
  outputs meant to be shared.
- A task with fewer than five instances is not given a band, which also keeps a single
  identifiable matter from standing alone in a published table.
- Labelling sends the truncated messages to whichever model does the labelling. Use a model
  and an account whose data terms you accept, or a local model.
- Task types describe kinds of work. Never add a client, a matter or a document to the
  taxonomy.

## 12. Run card

Every run records, in `results.json` under `run` and at the top level: run date, benchmark
version, taxonomy version, labeller model, first and last session date, sessions labelled,
legal sessions, user turns, the models that served the sessions, whether declared values
were overridden, and the minimum-n rule. A published figure cites the run date and the
benchmark version.

## 13. Versioning and cadence

Semantic versioning. Major: a change to metrics, the band rule or its thresholds. Minor: a
change to the taxonomy, the label set or the labeller prompt. Patch: fixes that do not change
results. Suggested cadence is quarterly over a rolling six-month window, so consecutive runs
overlap by three months and a jump between them is easier to trace.

## 14. Reporting checklist

A published result should state: the run date and version; the window and number of legal
sessions; that corrections were classified by a language model, and which; whether the run
passed sections 8.1 and 8.2 or is provisional; which figures are measured, declared and
derived; and limit 1 of section 9 in plain words.
