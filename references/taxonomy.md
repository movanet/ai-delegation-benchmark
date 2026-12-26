# Taxonomy v1.0

The machine-readable source is `config/tasks.json`. This page is the same content in prose,
for people deciding how to label a borderline case.

## Task types

Task types name kinds of work. They never name a client, a matter or a document.

| Code | Task | Includes | Does not include |
|---|---|---|---|
| T01 | Transcribing meetings and interviews | Transcripts, minutes and notes from audio or rough ASR text | Analysing what was said (T03, T15) |
| T02 | Checking citations and footnotes | Existence, format and support of references | Finding new literature (T06) |
| T03 | Summarising documents and rulings | Condensing a supplied text | Stating what the law is on a point (T05, T15) |
| T04 | Collecting legal texts | Finding and retrieving statutes, regulations, decisions, treaties | Reading them for an answer (T05) |
| T05 | Finding and quoting provisions | Locating the governing article and reporting its content | Whether it is still in force (T07) |
| T06 | Legal and policy literature search | Finding, screening and describing academic and grey literature | Checking references in a finished draft (T02) |
| T07 | Checking legal status | In force, amended, revoked, struck down; amendment chains | Quoting the current text (T05) |
| T08 | Comparative law mapping | How other jurisdictions regulate a matter | Recommending one of them (T13) |
| T09 | Writing formal legal and policy prose | Reports, papers, briefs, concept notes, academic text | Operative legal text (T12); translation (T10) |
| T10 | Translating legal text | Between any two languages | Rewriting for register in one language (T09) |
| T11 | Reform advice: mapping options and precedents | The menu of options and where each has been tried | Choosing among them (T13) |
| T12 | Drafting legal provisions | Operative text of laws, regulations, contracts | Explanatory or academic prose (T09) |
| T13 | Reform advice: recommending a design | Choosing and justifying an institutional or regulatory design | Listing options without a choice (T11) |
| T14 | Reform advice: judging what is workable | Political feasibility, stakeholder positions, sequencing | Legal correctness of the design (T13, T15) |
| T15 | Legal analysis and opinions | Applying law to facts and stating a conclusion | Reporting what a provision says (T05) |
| T16 | Producing documents, slides and diagrams | Layout, conversion, charts, decks | The substance being laid out |
| T99 | Other legal or policy work | Anything legal that fits none of the above | Non-legal work (mark the session not legal) |

## Event labels

| Code | Use when the practitioner's message shows that... | Example pattern (invented) |
|---|---|---|
| S | they want something different now; the AI had done what was asked | "Make it two slides, not one." |
| C-FACT | the AI was wrong about a fact or the law | "That article was repealed; the approval now sits with the ministry." |
| C-SRC | a claim has no source, or the source looks invented | "Where is this quotation from? We have no record of it." |
| C-LANG | the language is wrong for the purpose | "This reads like a translation. Use the standard legal term." |
| C-INST | an instruction was ignored or misread | "I said to keep the existing structure." |
| C-FORM | the output's form is wrong | "The table lost its header row." |
| C-PROC | a tool or system failed | "The upload did not go through." |

Severity for C-FACT, C-SRC, C-LANG, C-INST and C-FORM: 1 minor, 2 material rework, 3 critical.

## Changing the taxonomy

Add a code; do not reuse or renumber one. Record the change in `CHANGELOG.md` and raise the
minor version. Runs made under different taxonomy versions are comparable only for codes
whose definition did not change.
