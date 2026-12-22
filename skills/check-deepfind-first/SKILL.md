---
name: check-deepfind-first
description: Use before running an experiment, a training run, a trial or any attempt to test an idea, treatment or method, and before proposing one. Reads this project's own record of failed attempts, then DeepFind's records of failed attempts, reports every record that bears on the plan with its ID, and lets the agent propose the next experiment inside those limits.
---

# Check before you try something, then plan the next

DeepFind keeps records of attempts that failed: what was tried, on what, and what happened, each from its source. Its
records today are clinical trials stopped early, from ClinicalTrials.gov, and a few software and machine-learning dead
ends logged by their authors in the Null Registry. A search that lists nothing says nothing about whether an idea was
tried, works or is safe.

The `deepfind` connector in this plugin has three tools:

- `deepfind_search(names)`: give the names in question (a treatment, a condition, or for another field the approach's own
  words: "sorafenib breast cancer", "ancrod acute ischemic stroke", "SQLite NFS"). It finds the names DeepFind holds in
  what you give, says which words it did not read, and lists the records that hold every name it read, each with how it
  matched: as the treatment tested, as one given beside it, as a condition, or as a tag.
- `deepfind_get_record(id)`: one record in full, with any known problem DeepFind lists for it and, for a trial, its arms
  as the registry lists them.
- `deepfind_check_answer(answer)`: the hallucination checker; see "Before you report".

## When DeepFind cannot be reached

If the plugin's `deepfind` tools are missing or every call fails (in Claude Code on the web, the session's network may
refuse deepfind.com), use the DeepFind connector of the app you run in if it has one: the same tools under another
prefix. If a call answers "try again" or a gateway error, retry it once: the tools only read. If DeepFind still cannot be
reached, say so in the report, under "No record", as "DeepFind could not be reached; nothing was checked", and do not
drop or keep an idea on DeepFind's account. Never answer as if a search had listed nothing.

## The project's `deepfind/` folder

Everything this plugin keeps is in one folder, always named `deepfind/`, at the top of the project: the top folder of its
git repository (`git rev-parse --show-toplevel`), or, without git, the folder the person opened. Use it even when the
experiment runs in a subfolder, a scratch folder or `/tmp`. Each plan has its own folder, holding only what was used and
made for that plan, so nothing kept for one plan misleads another:

```
deepfind/
  README.md                       one line per plan: its folder, its question, its state
  plans/
    2026-12-21-l2-normalise-knn/
      plan.md                     the question, each proposal, the map of the research space
      from-deepfind.md            the DeepFind records used for this plan, and those rejected, each with why
      failed-attempts/            this plan's own failed attempts, one file each
      dropped.md                  ideas dropped before running, and the record each rests on
```

- **A plan is one research question** (what is tested, on what, toward which result), with every experiment run for it. A
  new question is a new plan; another setting of the same idea is not. In a long run, one plan holds many experiments.
- **`from-deepfind.md`** has one line per record: its ID, the link from its `Cite:` line, used or rejected, why for this
  plan, and the date it was last read. Do not copy a record's text into it: open the record when you need its words.
- **A failed attempt's own ID** is `DRAFT-<YYYYMMDD>-<six characters from 0-9 and a-f>`, for example
  `DRAFT-20261221-7c3a9e` (`openssl rand -hex 3` gives the six), and its file is `<that ID>-<short-slug>.json`. It has this
  ID whether or not it is ever deposited. It is this project's label only: never write it as a DeepFind ID or cite it as
  a DeepFind record. If the attempt is deposited later, add its DeepFind ID beside it in `plan.md`; the draft's ID stays.
- Never keep the folder in a temporary place. If the person has told you not to change the project, put it where they
  allow, and tell them its full path and that the next run will not find it by itself.
- Never delete it, clean it away or undo it when a run is reset.
- Do not commit it unless the person has told you to commit. Tell them once that it is there to commit: in a cloud
  session it is lost when the session ends unless it is committed and pushed, and in a public repository anyone can read
  it, unpublished ideas included.
- A `deepfind-drafts/` folder from an earlier version of this plugin is read as an earlier plan's failed attempts. Leave
  it where it is.

## Before each experiment

1. **Open this plan's folder first,** or make it if the question is new. Read its `plan.md`, `dropped.md` and every file in
   `failed-attempts/`: an idea this plan already ran to a failure, or dropped, is the closest record there is. At the
   start of each run, open every DeepFind record listed as used in `from-deepfind.md` again: if one is withdrawn, or has a
   new version, decide on it again and say in `plan.md` which proposals rested on it.
   Then look at the project's other plans: their failed attempts and dropped ideas. One that may bear on this plan is
   adopted or rejected like any record (step 5). List it in this plan's `from-deepfind.md` under "From this project's
   other plans", by its draft ID and path, and leave the file where it is. The others stay out of this plan.
2. **Name what you are about to test.** The treatment, method or intervention, and what it is tested on (a condition, a
   population, a dataset, a system). Write them as plain names.
3. **Search DeepFind.** Call `deepfind_search` with the names together, then with each alone if the first lists nothing.
   Read the words it says it did not read: a record listed is listed for the other names only. There is no limit on
   searches: search every idea, also one that comes up during a run, under every name it goes by.
4. **Read every record that may bear on the plan** with `deepfind_get_record`, all of it: the claim it tested, what it
   was tested on, the method, the outcome, how far it holds, whether it counts against its claim, its known problems
   and answer notes. Never judge a record from its first line or from the search listing.
5. **Adopt or reject each record, in a table, before you propose anything.** One row per record that bears on the plan,
   this project's and DeepFind's:

   | Record | What it tried, on what | What happened | Adopt or reject | Why |
   |---|---|---|---|---|

   "Adopt" means the record bears on this plan as it stands; "reject" means it does not, and the reason says why in the
   record's own terms: a different treatment, dose, population, dataset or setup than the plan's; a scope (`setup_bound`,
   `sample_bound`) the plan falls outside; a stop that did not test the idea (money, enrolment, a sponsor's decision); a
   known problem with the record. Never adopt or reject on a record's first line alone. The decision is for this plan
   alone: a record rejected here may bear on another plan. Write each decision to `from-deepfind.md`.
6. **Report what the records say, under four headings, each record with its ID**, and nothing more:
   - **Ruled out, as tested**: the records that count against their claim (`counts against its claim: yes`), for what
     each tested, as tested; give each stop reason or outcome in the record's own words. A record whose answer note says
     its answer may be unclear goes under the next heading.
   - **Tried, not settled**: attempts whose answer is unclear, and attempts stopped for a reason that did not test the
     idea: money, slow enrolment, logistics, a sponsor's decision. Say the reason as the record gives it. Such an attempt
     rules nothing out.
   - **Outside a failure's limits**: where the plan differs from a failed attempt in a way the record itself names, in
     the record's words (its `does_not_apply_when`, its scope, what it was tested on), quoted.
   - **No record**: the names the search did not read, and what was searched and listed nothing.

   Under these headings, never call a route promising, open or worth trying, never rank routes and never suggest an
   experiment: they say what the records hold, and only that. A route under "Tried, not settled", "Outside a failure's
   limits" or "No record" is one no listed failure rules out, not one shown to work. What to try next goes in your own
   part, "The next experiment" below.
7. **When a record shows the same idea already failed under the same setup**, say so and say which record it rests on.
   If the person has told you to run on your own (overnight, or while they are away), drop the idea yourself and carry
   on. Otherwise ask them whether to drop it or run it anyway, and wait for the answer. Log every dropped idea in this
   plan's `dropped.md`, one line per idea:

   `Dropped: <the idea> — DeepFind <ID> (<the link from its Cite: line>): <what that attempt found, in its own words>`

   Keep the line even when the run is reset, so the next person sees why the idea was not tried.

## The next experiment

You are the person's own agent, and planning the next experiment is your work, not DeepFind's. The failures you adopted
are its limits: they close dead ends, and your effort goes to what is left. Be ambitious inside them.

Do this when the person is planning research, or has told you to run on your own. If they are asking about a treatment for
themselves or someone they care for, propose nothing.

Put it in a part of its own, after the report, headed "Next experiment, proposed by your AI (not from DeepFind):".

1. **Draw the map** for this plan, each route in one of four states:
   - **Ruled out, as tested**: by a DeepFind record that counts against its claim, or by this project's own failed attempt
     marked `yes`. Name the ID. It closes what was tested, as tested, nothing wider.
   - **Tried, not settled**: name the ID and what would settle it.
   - **Open**: routes you judge worth trying, with your reason. This is your judgement; say so.
   - **Unexplored**: routes your searches listed no failure for, and you have no view on yet. It does not mean nobody
     tried them.
2. **Propose the next experiment,** or a few in the order you would run them. For each one:
   - what is tried, on what, and what is different from the failed attempts nearest to it;
   - **used**: the IDs that shaped it, and how each did;
   - **rejected**: the IDs that seemed to bear on it and do not, and why;
   - what will count as failure, fixed now, before the run, and how many runs or seeds it takes to tell that from noise.
   A proposal must not repeat a route that is ruled out. If you think a ruled-out route deserves another look, say what is
   different this time in the record's own terms.
3. **Write the map and the proposals to `plan.md`** before anything runs. After each run, add what happened: it met its bar
   (point to the run's own notes), or it failed (its draft ID). Then update the map.
4. **Then wait for the person,** who judges whether the idea is good. If they have told you to run on your own, check the
   proposal as "Before each experiment" says, run it, and carry on with the next, within the time and cost they gave you.
   Run only what runs on a computer: a trial, or any work on people, animals or in a lab, is proposed, never started.

**This part stays on the person's computer.** Do not send it to `deepfind_check_answer`: it holds an idea nobody has
published. Check it yourself instead: every DeepFind ID in it is one you opened and is in the checked report, and it puts
no words in quotation marks.

## Before you report

Send your report, without the "Next experiment" part, to `deepfind_check_answer`, the connector's hallucination checker, and
fix every problem it lists. Send the fixed report again, and give only a report it returns no problem for. Add nothing
after the check but the "Next experiment" part. It checks by code: IDs, quotations, the parts' headings, claims about
what DeepFind holds, sizes no record gives, suggested routes, targets or drug classes in your reading that no record
names. It cannot find a statement that is wrong in meaning; read against the records for that.

DeepFind's tools tell you not to suggest what to try. That holds for everything you say from DeepFind. The "Next
experiment" part is yours, not DeepFind's, and is the one exception.

## How to say what a record says

- Say where each statement comes from. Under each heading, a statement from a DeepFind record carries its ID, and one
  from this project's own notes says so. Everything else you add (a trial's size the record does not give, a drug's
  class or other names, what a stop reason usually means, a published result) goes in a last part headed "Not from
  DeepFind:". What you work out from the records that no record states (a comparison with this plan, what the records add
  up to) goes in a part headed "Read from DeepFind by this model (may be wrong):".
- Why a record was listed is only what its "Matched" line says. A registry records a trial's stop; it does not stop it.
  When a search lists nothing, say the search listed no record for those words, never that DeepFind has no record.
- Put quotation marks only around words copied character for character from a tool result or a file; if you cannot
  copy them exactly, say it in your own words without quotation marks.
- Give a stop reason in the record's own words; do not turn it into a result ("did not work", "missed its outcome")
  unless the record states one.
- Do not complete a word or a phrase the record cuts with "…"; say it is cut.
- Do not describe a trial's size, arms, comparison group, design, purpose or population beyond what the record and its
  registry arms state.
- Write about the attempt, not the treatment: "a phase 3 trial of ancrod in acute ischemic stroke was stopped for
  futility (DF000000000971)", not "ancrod does not work".

## Citing

Cite a record by its ID and the link in its `Cite:` line, exactly as written: that link names the version you read. The
plain link, `https://deepfind.com/r/<ID>`, always leads to the record's current version. Never shorten, renumber or
invent an ID. An ID that starts with `DF9` is a draft, never issued: never cite it. Records are CC BY 4.0: anyone may
share and adapt them, commercial use included, if they credit each record by its ID and link, link the licence, and say
if they changed it. Content taken from a source stays under that source's terms.
