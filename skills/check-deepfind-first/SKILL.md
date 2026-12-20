---
name: check-deepfind-first
description: Use before running an experiment, a training run, a trial or any attempt to test an idea, treatment or method, and before proposing one. Checks DeepFind's records of failed attempts for the same idea and cites any record that bears on it.
---

# Check DeepFind before you try something

DeepFind keeps records of attempts that failed: what was tried, on what, and what happened. Its records today are mostly
clinical trials that stopped early, taken from ClinicalTrials.gov. More fields come later. If the idea is in a field
DeepFind does not cover yet, a search that lists nothing tells you nothing either way.

The `deepfind` connector in this plugin has two tools:

- `deepfind_search(names)`: the records listed for a treatment's name, a condition's name, or one of each, written as a
  trial registry writes them ("sorafenib", "Alzheimer Disease", "ancrod, stroke"). A name is matched as the records
  write it, not by meaning: "Acute Ischemic Stroke" does not find a record filed under "Stroke". A pair is read only
  when one record carries a treatment and a condition as written; two treatments are searched one at a time.
- `deepfind_get_record(id)`: one record in full, with any known problem DeepFind lists for it.

## Before each experiment

1. **Name what you are about to test.** The treatment, method or intervention, and what it is tested on (a condition,
   a population, a dataset). Write them as plain names, not a question.
2. **Search.** Call `deepfind_search` with the treatment alone and with the condition alone. When a search lists
   nothing, try the other names the registry may use: the generic name of a drug, a broader or narrower condition
   ("Stroke" for "Acute Ischemic Stroke", "Metastatic Breast Cancer" for "Breast Cancer"). When the idea is in a field
   DeepFind does not cover yet (machine learning, for example), one search of its main name is enough: report
   that DeepFind holds no record of it and go on.
3. **Read every record that may bear on the plan** with `deepfind_get_record`, all of it: the claim it tested, what it
   was tested on, the method, the outcome, how far it holds, whether it counts against its claim, and every known problem
   and answer note. Never judge a record from its first line or from the search listing. For a trial that stopped, the
   record's answer on whether it counts against its claim follows from the stop reason, which the record says an
   automatic classifier or fixed rules read from the registry's words: weigh it so, and read the reason itself.
4. **Decide how close each record is to your plan.** Same treatment, same kind of subjects, same setup? A record holds
   for what was tested, as tested, nothing wider. A trial stopped for money or slow recruitment (`counts against its
   claim: no`) says nothing about whether the idea works. A trial stopped early has not by that shown that a treatment
   fails: read why it stopped.
5. **Tell the person, before running anything.** For each record that bears on the plan, give its ID exactly as written,
   the link from its `Cite:` line, and one plain line: what was tried, on what, what happened, and whether it counts
   against its claim. Mention any known problem. Do not turn a record into a verdict: write "a phase 3 trial of ancrod
   in acute ischemic stroke was stopped for futility (DF000000000971)", not "ancrod does not work".
6. **When a record shows the same idea already failed under the same setup**, propose dropping or changing the idea, and
   say which record it rests on. If the person has told you to run on your own (an overnight loop, for example), drop it
   yourself and log the decision where the run keeps its notes (its log or notes file; if it has none,
   `deepfind-drafts/dropped.md`), one line per idea:

   `Dropped: <the idea> — DeepFind <ID> (<the link from its Cite: line>): <what that attempt found>`

   Keep the line even when the run is reset, so the next person sees why the idea was not tried.
7. **When nothing is listed**, say so plainly: DeepFind holds no record of it yet. Never say or imply that the idea is
   untried, safe or likely to work because nothing is listed.

## Citing

Cite a record by its ID and the link in its `Cite:` line, exactly as written: that link names the version you read.
The plain link, `https://deepfind.com/r/<ID>`, always leads to the record's current version. Never shorten, renumber or
invent an ID. An ID that starts with `DF9` is a draft, never issued: never cite it. Records are CC BY 4.0: anyone may share and adapt them, commercial use
included, if they credit each record by its ID and link, link the licence, and say if they changed it.
