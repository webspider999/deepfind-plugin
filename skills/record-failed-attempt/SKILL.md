---
name: record-failed-attempt
description: Use as soon as a run, analysis, comparison or trial goes against the idea it tested (no gain, no effect, the opposite effect, or not reproduced), without being asked, also when the person only wanted a quick answer or does not know DeepFind. Drafts a record of the failed attempt in DeepFind's format, so it is kept and nobody repeats it.
---

# Draft a record when an attempt fails

Draft one record for each idea that was run to a result and did not work: no effect, the wrong effect, or not
reproduced. In a loop that discards changes, that is each discarded idea that ran to a result.

**One run can test several ideas.** Three traits, drugs or groups that each get their own answer are three drafts and three routes on the map, also when one
script ran them together. In one draft, one "can't tell" makes the whole record `unclear` and hides the clear "no" beside it.

Do it without being asked. The person may only have asked "can you check whether X beats Y": when it did not, that is a failed attempt of
theirs. Many models or settings tried in one search against one baseline, none better, are one attempt: say in the method how many
there were, and in which rounds. Tell them in one sentence that it was kept and where.

**It counts whichever way you worked:** "no" or "can't tell" from trials you pooled, papers you counted, public data you compared or a simulation you ran is a failed attempt like any
other. Only an answer you read in someone else's work, without working anything out, is not one.

Draft no record for:

- a run that never reached a result (it crashed, ran out of memory or time, or hit a bug in your own code): it did not
  test the idea, so note it in the run's notes;
- a fact-finding run with no yes or no to it, that tried no way of reaching the plan's goal (which samples are missed, how noisy the score is; a question
  tested by a rule fixed before is an attempt, and "can't tell" is kept as `unclear`): mark it
  `check_done` on the map;
- an idea dropped because of a DeepFind record: log it with the folder script's `drop` instead, as the
  check-deepfind-first skill says.

DeepFind does not take deposits from outside yet. The draft stays in this project until deposits open. Tell the
person that in one line when you write the first draft. It works for them all the same: every later proposal in this plan
is checked against it. Depositing is their choice, and only they can do it.
Tell them once what it would give them: kept only here, a failed attempt can be lost with this computer or session, and
other projects do not see it unless it is brought in; on DeepFind it has a permanent ID, and every project of theirs can
find it.

## Where the draft goes

In this plan's own folder in the project's `deepfind/` folder: always there, without asking, so the next proposal is
limited by it. The check-deepfind-first skill says how the folder is laid out, what a plan is, and where its script is.
Run the script's `new-draft <plan number> <short-slug>`: it prints the attempt's own ID (`DRAFT-...`) and the full path of
its file. Give the curator that path, and never make up an ID or a path yourself. If the question has no plan yet, make
one with `new-plan` first. Never delete the file or undo it when a run is reset.

If the plan already holds a failed attempt with the same claim, setup and method, do not write a second one: tell the
curator to read it with the new run's files and add the new run to it, also when the new run met its bar: two runs that differ are
not settled, and the draft becomes `unclear`.

Then update the plan's map with the attempt's draft ID, through the script's `set-map`: an attempt marked `yes` rules its route out as
tested; one marked `unclear` or `no` goes under "Tried, not settled".

## Who writes the draft

Not you, the agent that ran the attempt. Start the `failure-curator` agent (this plugin's) with only the attempt's own
files: the rule fixed before the run (the plan's `fails_if`, and the script that holds it), the change that was tried (its diff or commit), the run's log or output, the run's notes, and this
skill, and with the full path to write the draft to. It reads those, writes the draft, and stops. Do not edit its claim, outcome or
answer; if you think it is wrong, say so to the person beside the draft. A curator that has not seen your reasoning cannot carry your hopes for the idea into the record.

When the curator has written it, run the folder script's `check`: the curator cannot run anything, and `check` says what in the file
does not hold.

If you cannot start an agent here, or the app you run in lets you start one only when the person asks, write the draft yourself from those same files only,
and say in the outcome that the agent that ran the attempt wrote it. Then tell the person in one line that a separate agent can write it instead if they
say so: it has not seen your reasoning, and may answer differently.

## Write the draft

Write one JSON object in DeepFind's format 0.1
(https://github.com/webspider999/negative-result-record, `SPEC.md`). Leave out `id`, `url`, `version`, `status`,
`confidence_tier` and `content_hash`: DeepFind sets those. The draft's own ID is in the file's name only.

```json
{
  "format_version": "0.1",
  "summary": "One plain sentence of at most 300 characters: what was tried, on what, what happened.",
  "claim": "The statement the attempt tested, written so it could be true or false (\"X lowers Y in Z\").",
  "tested_on": {"description": "Exactly what it was tried on: data, system, population, version.", "sample_size": 150, "sample_unit": "samples"},
  "method": {"description": "How it was tried, enough to repeat it."},
  "outcome": {"description": "What happened, with the numbers: the measure, the values, the baseline. \nFailure layer: measurement\nReproducibility: one run, one seed"},
  "failure_type": "null_result",
  "counts_against_claim": "unclear",
  "transferability": {"scope": "setup_bound", "does_not_apply_when": "Where this failure would not carry over."},
  "field": "Computer Science",
  "origin": "agent_log",
  "performed_by": "ai_agent",
  "depositor": {"kind": "agent", "id": "<your model's name>", "name": "AI agent"},
  "dates": {"result": "<YYYY-MM-DD>"},
  "links": {"code": "<https link to the commit that holds the change>"},
  "draft": {
    "why": {
      "counts_against_claim": "One run. The folds varied by more than the 1-point target.",
      "failure_type": "The mean accuracy was the same with and without it.",
      "failure_layer": "The spread between folds is wider than the target, so the measure could not tell.",
      "transferability": "Only this dataset and this setting were tried."
    },
    "files_read": ["change.diff", "run.log", "result.json"],
    "curator": "deepfind plugin 0.2.23"
  }
}
```

- `failure_type`: `null_result` (looked for an effect, found none), `opposite_result` (the effect went the other way, or
  it did harm), `failed_replication`, `failed_reproduction`, `stopped_early`, `method_dead_end` (the technique did not
  work), `abandoned` (dropped before any real test). For a claim that one thing does as well as another, use `opposite_result`
  when it was clearly worse, and `null_result` when the result could not tell.
- `field`: one of Biology, Chemistry, Computer Science, Economics, Engineering, Environmental Science, Materials Science, Mathematics, Medicine, Neuroscience, Physics, Psychology, Other, the field of the question, not of the method.
- `counts_against_claim`: `yes` when the claim was tested and the result is clearly against it, beyond the run-to-run
  noise you know of; `unclear` when the difference may be noise (one run, noise not measured) or you cannot tell; `no`
  when a study ended for a reason that does not bear on the claim (out of money, staff or participants). Use
  `opposite_result` only for an effect clearly the wrong way; a small miss within noise is `null_result` with `unclear`.
  Noise is counted over the samples, not over repeated splits or seeds on the same samples: 100 repeats of cross-validation
  on 150 flowers are still 150 flowers. `yes` needs an interval over the samples that leaves the claimed effect out. If it holds
  the claimed effect, or was not measured, write `unclear` and say which.
  **Where a rule was fixed before the run, its answer decides:** "no" is `yes` here (it counts against the claim), "can't tell" is `unclear`. A side check changes that only as the rule itself
  says. A rule that measured no noise over the samples cannot give `yes`. One other fair way of counting, thought of after the result, does not change the answer: say in the outcome how narrow it
  is and what flips it, with both numbers, and call it "only just" (also when the interval's edge lies on the bar). A check added or changed after the result was seen is named as such, and
  never makes a `yes`. If the plan says two things that disagree, it is `unclear`, and the summary says what each gave. If no rule was fixed before the result, say so in the outcome.
- `transferability.scope`: `broad`, `setup_bound` (tied to this setup: model, dose, protocol, software), `sample_bound`
  (tied to this sample or dataset) or `unknown`. When only one dataset and one setup were tried, both hold: choose
  `sample_bound`, and name the setup in `does_not_apply_when`, so that attempts of one plan are labelled alike.
- `draft` is this plugin's own part, not DeepFind's format, and is taken out when the attempt is submitted:
  - `why`: one sentence of reason for each of the four judgement calls: what in the files made it that answer, with its
    numbers. For `unclear`, say what stopped the run from settling it. Give no lean: never "leans negative", "probably no" or
    "likely fails". A reason is what the files show, not a guess at what more data would say.
  - `files_read`: every file the curator opened, so the person can see it kept to the run's own files.
  - `curator`: this plugin and its version, as shown.
- Give no `advice`: what to try next is not the curator's to say.
- The outcome ends with two lines, until format 0.2 has fields for them: `Failure layer:` one of `implementation` (the
  attempt broke down in the code), `communication` (the task was misread), `method` (carried out, did not work),
  `hypothesis` (the idea itself is contradicted) or `measurement` (the measure could not tell: a result that could be
  noise is always `measurement`, not `method`); and `Reproducibility:`
  the runs and seeds behind the result, and whether it was seen more than once. (Hanchun Wang's failure layers,
  arXiv:2606.21024.)

## Rules

- Report what happened, not a verdict on the idea: "validation loss was 1.005 against a baseline of 0.998, in one
  5-minute run", not "this idea is useless".
- Say how sure the result is: one run, one seed, one dataset. A single run that missed is a weak record; say so in the
  outcome.
- Keep it to what the run shows. Do not add results from elsewhere.
- No keys, tokens, passwords, personal data, or anything the person may not share. Name no person in `depositor`
  unless the person asks to be named.
- Leave out any field you cannot fill; never write a placeholder.
- `links.code` is an https link another person can open, to the commit that holds the change. Never a path on this machine
  (`/tmp/...`). If the code is not published, leave `links` out and say in the method that the code is not published.
- If a DeepFind record bore on an attempt that was run anyway, name that record's ID and link in the outcome.

## Show the draft to the person

Put the failed attempt on the plan's map (the check-deepfind-first skill says how) and show the plan's card again, by itself, without
asking. The new attempt is at its top, marked new, for the person to read and check (submitting is not open yet). Do not write the draft out in the
chat, and do not make a page of its own for it. Say in one or two sentences that a new failed attempt is waiting for their check:
their own AI agent wrote it from the run's files, and DeepFind has not seen or checked it.

Never hand over the draft's JSON, as a file or in the chat, unless they ask for the file: the card is the draft.

If they ask for it in words, put this above it, with the curator's model named as it names itself:

> **Draft, not a DeepFind record.** Written by <model>, your own AI agent, from this run's files. DeepFind has not seen or
> checked it. Whether the result counts against the claim is the agent's reading: yours to check and change.

Say anything else about the draft as the agent's own view ("your agent marked this unclear because ..."), never as
DeepFind's, and never offer your agreement with the curator as a second check: you are both the person's AI.
