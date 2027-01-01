---
name: check-deepfind-first
description: Use when someone asks to test, check, count, analyse, compare, model, simulate, review, audit, pool, tune or plan something in research, data analysis or machine learning, or whether a hunch, a claim or what a colleague says is right ("can you check something for me?", "is it true that ...?"), even in one casual sentence and without naming DeepFind, and when they ask whether an idea, treatment or method was tried, failed or is a known problem. Open it before the first count or query, beside any other analysis skill. That one does the sums, this one fixes the rule first and keeps the result. Use it before any experiment, training run or trial, and before proposing one, also when they say to start clean or use no memory, because DeepFind's records are public trials and studies, not their past work. Reads this project's own failed attempts, then DeepFind's records, reports every record that bears on it with its ID, and keeps the plan, its results and the next experiment on one card.
---

# Check before you try something, then plan the next

DeepFind keeps records of attempts that failed: what was tried, on what, and what happened, each from its source. Its
records today are clinical trials from ClinicalTrials.gov, stopped early or run to a result, and a few software and machine-learning dead
ends logged by their authors in the Null Registry. A search that lists nothing says nothing about whether an idea was
tried, works or is safe.

The `deepfind` connector in this plugin has four tools:

- `deepfind_search(names)`: give the names in question (a treatment, a condition, or for another field the approach's own
  words: "sorafenib breast cancer", "ancrod acute ischemic stroke", "SQLite NFS"). It finds the names DeepFind holds in
  what you give, says which words it did not read, and lists the records that hold every name it read, each with how it
  matched: as the treatment tested, as one given beside it, as a condition, or as a tag.
- `deepfind_get_record(id)`: one record in full, with any known problem DeepFind lists for it and, for a trial, its arms
  as the registry lists them.
- `deepfind_read_field(field)`: every record in one field in one read, a line each. A long list comes in parts: read them all.
  Fields so far: `alzheimers-disease`, and `software-and-methods` (software, data analysis and machine learning: about 25 lines).
- `deepfind_check_answer(answer)`: the hallucination checker; see "Before you report".

## What the person asked for decides how much of this you do

Most people have never heard of DeepFind and ask in one sentence. They do not have to name it, and you do not explain it to them.

- **They asked a question** ("has this been tried?", "is this a known problem or folklore?", "is it worth writing up?"): read the
  list of its field, or search; open what bears on it; then answer, with DeepFind's records beside the published papers. No folder, no
  plan, no card. "I'm thinking about a study on X, what's been tried?" is a question too, until they ask you to plan or run it. Open with
  "Answer:" and what the papers and your own knowledge say, each paper with its link; the records come after it. For a question you need
  only this, steps 3, 4 and 6 of "Before each experiment", and "How to say what a record says"; skip the rest of this file.
- **They asked in a line or two for one thing to be run, on data at hand** ("can you check whether X beats Y?"): the short path, next. About five
  minutes in all.
- **They asked one question that has to be tested, on data you must gather first** ("have placebo groups been declining more slowly?", "does this
  hold in public data?"), **or on figures you pool, count or simulate yourself** ("do the trials together show an effect?", "how many of these papers leak?",
  "how often would this rule stop a good drug?"): the short path too, whatever its length, each of its seven steps. The run takes the time it takes; the test in step 3 is then your
  own analysis with its rule fixed first, not a comparison of models.
- **They asked for more than that: several ideas, a loop, or a study to plan:** everything from "The project's `deepfind/` folder" on, without asking whether they want it. Say in one line
  that you are checking what already failed. The plan and its card are made as you go: that is where a result
  that goes against their idea is kept.
- **They asked for a plan of work on people, animals or in a lab** (a trial, a study, what to do with a half-finished project)**:** the same, with its plan and its card, but
  nothing is run: the proposal is what they asked for, and the failures it rests on are its records.

"Start clean", "no memory" or "don't use earlier work" is about old material. It never means that this result is not to be kept: make the plan, keep the
result and show the card all the same. So with "don't keep this in memory" or "don't remember this": that is about what you remember of them between chats. Save nothing
there, and still make the plan and its card, which are files of this work. The one reason not to is that they asked for no files, no card, or nothing saved anywhere.

A saved preference of the person's for short answers, no extras, or not bringing up their own projects decides how much you say, never whether the
result is kept. DeepFind is a library you looked things up in: naming a record you used is citing a source, not bringing up a project, whoever the
person is. Keep the words beside the card to a line or two. If they asked not to have this plugin's plan or card, or not to save anything, do as they
asked, and say in one line that the result was not kept.

## The short path, for one quick run

It keeps everything that protects the result (what failed before is read, the test is fixed before the run, a failure is kept, the
report is checked) and nothing else. Follow it as it stands. From the rest of this file you need only "How to say what a record says" and,
when something goes wrong, the part it belongs to. Do in one message whatever does not wait for something else. Say in one line that you are
checking what already failed, then nothing until the answer.

1. **Together, in one message:** the folder script's `list` (no folder yet is no fault); `deepfind_read_field` for the field, once, instead of
   searches (a search only for a named treatment outside those fields), every part of it, read line by line: a keyword filter misses the record that says it in other words; and a look at the data, as "Check the data" says.
2. **Together:** every record on the list that bears on this run, with `deepfind_get_record`, and any failed attempt of this project that does.
   A trap in the method (choosing a model on the test set, accuracy where one class is rare) bears on the run only when this run could fall into it:
   avoid it, and open the record only if you will cite it. None bears on it: go on. If one shows the same idea already failed under the same setup, stop and do step 7 of "Before each experiment".
3. **Write two files, then run both in one command:** `start`, `&&`, the test. So the test is fixed before it runs.
   - The plan, for the script's `start`: `{"question": "...", "name": "three-to-six-plain-words", "records": [...], "map": {...}}`, with `records` as in
     step 5 of "Before each experiment" (`[]` for none) and `map` as in step 3 of "The next experiment": one route, open and
     next, the proposal, and in `fails_if` what each outcome means and how the interval is worked out. No target given: name the smallest gain that matters, as your choice.
   - The test, as one script that writes `result.json` and prints it. Compare on the same folds, all copies of one sample in one
     fold, scaling and choices of settings inside the folds. For the interval, resample the samples and refit in each resample, on one pass of
     the folds. The script times one refit and then does as many as fit in 90 seconds, 200 at most, and prints how many; under 100, it says the
     interval is rough. It holds the rule as one `verdict` function, runs that on made-up numbers first and stops if one comes out wrong. Try few settings inside the folds (three or four), so that more refits fit. Use every core. Never run it once to look and again to report.
4. **Read the result by `fails_if`.** A goal to reach ("raise accuracy by 1 point"): the gain reaches the target and the whole interval is above 0: met, and `only_just` when the interval also holds
   values below the target. A claim with a size in it ("at least 10 points more often"): yes only when the whole interval is at or beyond that size, and say in either case whether there is any
   gap at all. That is a second answer: it has its own line in the rule, with the same side checks, and is told before the result too. The reply opens with the answer to what they asked, and
   calls the second one firm only when every side check, missing rows counted both ways included, keeps it. For both, the whole interval below the target: failed. Anything else: not settled, which is kept as a failed attempt marked `unclear`. The script's `verdict` function says which ("One rule, written as code"),
   and nobody changes its answer afterwards.
   A yes-or-no question tested by a rule fixed before is an attempt, also when it is about the world and not a way to a goal, and when nobody hoped for
   either answer: "no" is failed, "can't tell" is not settled. It is never "fact-finding".
   - **Failed or not settled:** `new-draft`, then the `failure-curator` agent, with the paths of the plan, the test script and `result.json`, and the
     path for the draft. The draft's claim names the target ("by 1 point or more"), so that `yes` means that much and no more. Where you
     cannot start an agent, write it yourself as that skill says, and tell the person so. While it writes, do step 5.
   - **Met:** one search of the published papers for `known`, and no draft.
5. **Send the report** to `deepfind_check_answer`, with the person's question in `question`: only the records that bear on the run, a line each. No record bears on it: say in the reply that the list named none
   that bears on this, and skip the checker.
6. **In one command:** `set-map` with the route's new state, `finding` and `next` (null when the question is answered), `&&` `check`, `&&` the card (`deepfind_cards.py plan <number>`, with
   `--page` in a cloud session). Then show the card as "The next experiment" says, and publish it once, here, not before the run.
7. **Reply:** "Answer:" and what the run found, in two or three sentences with its numbers, how many refits the interval rests on, and what it does
   not show, any choice you made for them (a cut-off, a measure), how many rows were left out and why (a number for each reason), and for another measure that points the other way its number with its interval; the checked report; one line that the failed attempt is on the card, waiting for their check. Offer the longer run only
   when the interval left the question open.

**Check the data before the question,** on every path, before any outcome is looked at:
- **Is a row one person** (or one sample, one trial)? Count rows, people and repeats, and look for rows that mix several. Do the counts match the paper or page the data came from?
- **Do the labels fit the data?** Where both can be seen, compare them: recorded sex against the sex genes, age against birth year, a group's size against the paper's.
- What stands for missing, refused or too low to measure, and is a zero really zero?
- **Get one real file of each source before you write the plan,** and try a lookup on something with a weak result as well as a strong one: some services leave every weak result
  blank, and that looks like missing data.
- **Trust no source's own tag or filter until you have read a few of its hits and searched for something you know should be there** (ClinicalTrials.gov files phone-app trials under the
  gene APP, and "Alzheimer" misses entries that write "Alzheimer's").

If something does not fit, stop and tell the person before any result: say what, in how many rows, and what it would spoil. Do not repair it by guessing. A fault you
could not check is named in the answer.

**The rule comes first, and stays.** Write it down before the result, with how the interval is worked out (the method, and whether models are refitted): two usual ways can
give two answers. A result that was already there before the rule (a published figure, a file you had read) is said to be so. A check you add or change after seeing the
result is marked "added after the result" wherever it is named, and decides nothing. Five more things are settled in it:
- **Can each answer come out at all?** Try the rule on made-up data, or work it out: with no effect, how often would it say "no", and with the smallest effect that matters, how often "yes"? If an
  answer is almost out of reach, say so to the person before the run and change the rule or the data, not after. **Tell the person both, before the result:** the rule, in two or three sentences, with every
  side check that can turn the answer, and how often a clear no and a clear yes would each come out, for each question they asked. Under 80 in 100, say that the run may well not settle it; never that the data are enough.
- **One thing whose answer is already known** goes through the same steps first (a planted effect, shuffled labels, a link nobody doubts). If it does not come out right, the result is not used.
- **What a side check may do:** for each one, whether its middle figure or its whole interval is read, and what then turns the main result into "can't tell". It works the same way on a yes
  as on a no. "If a check leaves room, it is can't tell" is not enough: say what leaving room is, in figures.
- **Which measure answers their words.** Where a claim can be measured in more than one usual way (the average or the typical size, a share or a count, by trial or by sponsor), say which one the rule
  reads and why it fits what they said, and make the other a side check now. A real run read "fewer people" by typical size, found no drop, and saw only afterwards that the average had fallen by 30%.
- **One rule, written as code.** Put all of it in one function, `verdict(...)`, that takes the run's numbers and returns yes, no or can't tell, and run it before the data are opened on made-up numbers:
  a clear yes, a clear no, one in between, and for each side check a yes and a no that it should turn. If an answer is not what the plan's words say, the plan holds two rules: mend it now. A real
  plan judged a small group by its middle figure in a table and by its interval in the sentence below, and only the result showed it.

**The rule's answer is the answer,** and the answer, the card and the draft all give it: yes, no or can't tell. Nobody changes it afterwards, not you, not the agent that writes the draft; only the person can, and it is noted as their decision. One other
fair way of counting, thought of after the result, turns neither a yes nor a no: say it beside the answer, with its number, and call the answer "only just". What you think of the rule is a sentence of
its own, for the person. An answer is also "only just" when an edge of the interval, in the main result or in a side check, lies closer to the line it had to clear than a tenth of that interval's
width: a no up to 14.5 where 15 was claimed. Say so in the reply, on the card and in the draft. Two things alone undo a verdict: a fault in the data or the code (mend it, say so, run again, or drop the run), and a plan that turns out to say two things. Then it is
"can't tell", and the first line says what each would have given. A rule that measures no noise over the samples never gives a no. With no rule before the result, say so in the answer: one written
afterwards is no rule.

**A second run of the same question** (a blind repeat, a stricter baseline with a bar of its own) has its own rule and its own answer, and the first answer stays as given. When the two differ, the
question is not settled, whichever way the first one went: the route becomes `tried`, and both are named.

**Say what DeepFind gave,** in one line, also when it gave nothing: which records you used, or that its list named none that bears on this. For Alzheimer's disease and dementia that means its own list was
read, every part of it, not only the one on methods.

**When the failed attempt is theirs** ("our trial found nothing, how do we write it up?"), answer first, then offer once to keep it as a failed attempt (the add-failed-attempt skill).

**Before you send the reply, see that all four are there:** the plan, the result kept in it (or the route met), the report checked or the line that no listed
record bears on this, and the card. In a long run these are what gets lost. If one is missing, do it now. If it cannot be done, say in the reply which one
and why; never leave it out in silence.

## When this plugin is out of date

This is version 0.2.25 of the plugin. A search answer may name the plugin's current version (`plugin_current`). If it is newer,
tell the person once, in one line, then carry on. In Claude Code on their own computer: "A newer DeepFind plugin is out. To get
it: `/plugin`, Marketplaces, deepfind-plugins, Update marketplace." In the Claude app or on the web: "A newer DeepFind plugin is
out. To get it: open Plugins in Claude and check the DeepFind marketplace for updates, then start a new chat."

## When DeepFind cannot be reached

If the plugin's `deepfind` tools are missing or every call fails, use the DeepFind connector of the app you run in if it has
one: the same tools under another prefix. In Claude Code on the web that is the usual way: the session's own network refuses
deepfind.com unless the person allowed it, while a connector goes through Anthropic's servers. If there is no connector,
tell the person once: "Add DeepFind in Claude's connectors (https://deepfind.com/mcp), then start a new session." If a call answers "try again" or a gateway error, retry it once: the tools only read. If DeepFind still cannot be
reached, say so in the report, under "No record", as "DeepFind could not be reached; nothing was checked", and do not
drop or keep an idea on DeepFind's account. Never answer as if a search had listed nothing.

## The project's `deepfind/` folder

Everything this plugin keeps is in one folder, always named `deepfind/`, at the top of the project, also when the
experiment runs in a subfolder, a scratch folder or `/tmp`. One project, one folder. Each plan has its own folder inside
it, holding only what was used and made for that plan, so nothing kept for one plan misleads another:

```
deepfind/
  README.md                       every plan in order: number, question, folder (the script writes it)
  plans/
    plan-001-l2-normalise-knn/
      plan.md                     the question, each proposal, the map of the research space
      from-deepfind.md            the records used for this plan, and those rejected, each with why
      failed-attempts/            this plan's own failed attempts, one file each
      dropped.md                  ideas dropped before running, and the record each rests on
    plan-002-...
  earlier-projects/               failed attempts brought in from another project, when the person asks
```

**A script keeps it in order. Never number, name, move or rename these yourself.** It is `scripts/deepfind_folder.py` in
this skill's own folder; run it with Python 3 from anywhere in the project, or with `--root <the project's folder>` each time where the shell
goes back to another folder between commands:

| Command | What it does |
|---|---|
| `check` | Says what is missing, renamed, out of place or unreadable. Run it first, every time; before the first plan it says there is no folder yet, which is no fault. |
| `start <file.json>` | Makes a plan with its records and its map in one call; for the short path. A mistake in the file makes nothing. |
| `set-map <plan number> <file.json>` | Puts the plan's map and next experiment in its folder; see "The next experiment". |
| `records <plan number> <file.json>` | Notes in `from-deepfind.md` the records used and rejected; see step 5. |
| `drop <plan number> <file.json>` | Logs an idea a DeepFind record rules out; see step 7. |
| `answers` | What the person answered in a card, and notes they gave you. Run it when they say "go on". |
| `answer <plan number> <run\|change\|reject> "<note>"` | Notes what the person answered in the chat to the proposal. |
| `finish <plan number>` | Notes that the person is done with the plan; its card then asks for the failed attempts. |
| `keep-notes <file>` | Keeps notes the person gave you in the chat, and prints their notes ID. |
| `list` | Every plan, and every failed attempt with its ID, its file, and whether it is on DeepFind. |
| `new-plan "<question>" <three-to-six-plain-words>` | Makes the next plan's folder. The name is the card's title when the question is long: whole words a stranger understands ("cholesterol-genes-and-alzheimers", not "mr-ldl-t2d"). Plans are numbered 001, 002, ... in the order they are made; a number is never changed or used again. |
| `bring-in <plan number> <file.json>` | Takes in a failed attempt written elsewhere (another chat, a file, a document), so its card can be shown. |
| `new-draft <plan number> <short-slug>` | Gives a new failed attempt its ID and its file's path. `set-map` takes the ID only once the curator has written the file. |
| `use-project <path>` | Brings in every failed attempt from every plan of an earlier project. |
| `deposited <draft ID> <DeepFind ID> <version>` | Notes that the person submitted a draft. |

- If `check` finds a problem, tell the person what it says before you go on. Repair nothing by guessing, and never delete
  or renumber anything.
- **A plan is one research question:** the person's goal, not their first idea. Asked "I want 1 point more accuracy on iris; my
  first idea is to L2-normalise", the question is "What raises accuracy on iris by at least 1 point?", and L2-normalising is one
  route in it. It holds every experiment run toward that goal. A
  new question is a new plan; another setting of the same idea is not. In a long run, one plan holds many experiments.
- **A plan belongs to one project only.** Never copy one into another project. When the person starts a new project and
  asks to use an earlier one, run `use-project` with the earlier project's path: its failed attempts from all its plans
  come in, kept apart under `earlier-projects/`, and each is adopted or rejected for a plan like any record.
- **`from-deepfind.md`** has one line per record: its ID, the link from its `Cite:` line, used or rejected, why for this
  plan, and the date it was last read. Do not copy a record's text into it: open the record when you need its words.
- **A failed attempt always has its own ID,** `DRAFT-<date>-<six characters>`, deposited or not. It is the project's label
  only: never write it as a DeepFind ID or cite it as a DeepFind record. Once deposited it has both.
- **When deposited attempts change here,** `list` says which. Tell the person their copies on DeepFind are now out of date,
  show all of them together with what changed in each, and prepare the updates for the ones they choose, one or all. Only
  they can submit them, signed in with ORCID. Deposits are not open yet.
- If the person has told you not to change the project, use `--root` with a folder they allow, and tell them its full path
  and that the next run will not find it by itself. Never use a temporary folder otherwise.
- Never clean the folder away or undo it when a run is reset.
- Do not commit it unless the person has told you to commit. Tell them once that it is there to commit: in a cloud
  session it is lost when the session ends unless it is committed and pushed, and in a public repository anyone can read
  it, unpublished ideas included.
- Without Python 3, make the same folders by hand, with the next free number, and say that no script checked them.
- A `deepfind-drafts/` folder from an earlier version of this plugin is read as an earlier plan's failed attempts. Leave
  it where it is.

## Before each experiment

1. **Run the script's `check`, then `list`.** That is every plan and every failed attempt of this project: none is skipped.
   Open this plan's folder, or make it with `new-plan` if the question is new, and read its `plan.md`, `dropped.md` and
   every file in `failed-attempts/`: an idea this plan already ran to a failure, or dropped, is the closest record there
   is. At the start of each run, open every DeepFind record listed as used in `from-deepfind.md` again: if one is
   withdrawn, or has a new version, decide on it again and say in `plan.md` which proposals rested on it.
   Then go through the failed attempts of the project's other plans and of earlier projects, and their dropped ideas. One
   that may bear on this plan is adopted or rejected like any record (step 5), and listed in this plan's
   `from-deepfind.md` under "From this project's other plans" or "From earlier projects", by its draft ID. Leave the file
   where it is. The others stay out of this plan.
2. **Name what you are about to test.** The treatment, method or intervention, and what it is tested on (a condition, a
   population, a dataset, a system). Write them as plain names.
3. **Search DeepFind.** If any part of the plan is data analysis, statistics, machine learning or software, first call
   `deepfind_read_field("software-and-methods")`, once: it is short, and the words you use for a method are often not a record's
   tags. For a plan on Alzheimer's disease, call `deepfind_read_field("alzheimers-disease")` too, every part, once at the
   start of the run: read the whole list, pick out the drugs you know to be of the type or target you plan to test (which drugs
   those are is your knowledge, not DeepFind's), and open their records. Call it again only in a new session. For any other
   field, and for a name the list does not show, call `deepfind_search` with the names together, then with each alone if the first lists nothing.
   Read the words it says it did not read: a record listed is listed for the other names only. Search every idea, also one that comes up during a run, under every name it goes by. A record is listed only
   when it holds every name read, so give one or two names at a time ("test set", "model selection"). The search covers the
   trials and the software and machine-learning records alike: do not download DeepFind's library to look for more. Each search puts a card in the person's chat,
   so plan the names first and search each once: a name, never a topic word ("biomarker", "panel", "proteomics" are not names of a
   treatment, a condition or a method), and never a name the list of a field has already shown you.
4. **Read every record that may bear on the plan** with `deepfind_get_record`, all of it (from the second one on, give
   `rules_given: true`, if the tool has it: the rules come in short): the claim it tested, what it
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
   alone: a record rejected here may bear on another plan. Write each decision with the script's `records`, never by hand: a JSON
   file outside `deepfind/`, `{"records": [{"id": "DF...", "link": "the link from its Cite: line", "decision": "used | rejected", "why": "..."}]}`.
   A record given again replaces its line.
6. **Report what the records say, under four headings, each record with its ID**, and nothing more. The four go inside the
   connector's first part, "From DeepFind:"; its other two parts, "Read from DeepFind by this model (may be wrong):" and "Not from
   DeepFind:", follow them:
   - **Ruled out, as tested**: the records that count against their claim (`counts against its claim: yes`), for what
     each tested, as tested; give each stop reason or outcome in the record's own words. A record whose answer note says
     its answer may be unclear goes under the next heading.
   - **Tried, not settled**: attempts whose answer is unclear, and attempts stopped for a reason that did not test the
     idea: money, slow enrolment, logistics, a sponsor's decision. Say the reason as the record gives it. Such an attempt
     rules nothing out.
   - **Outside a failure's limits**: where the plan differs from a failed attempt in a way the record itself names, in
     the record's words (its `does_not_apply_when`, its scope, what it was tested on), quoted.
   - **No record**: the names the search did not read, and what was searched and listed nothing. Write searched
     words without quotation marks: those are for a record's own words.

   Under these headings, never call a route promising, open or worth trying, never rank routes and never suggest an
   experiment: they say what the records hold, and only that. A route under "Tried, not settled", "Outside a failure's
   limits" or "No record" is one no listed failure rules out, not one shown to work. What to try next goes in your own
   part, "The next experiment" below.
7. **When a record shows the same idea already failed under the same setup**, say so and say which record it rests on.
   If the person has told you to run on your own (overnight, or while they are away), drop the idea yourself and carry
   on. Otherwise ask them whether to drop it or run it anyway, and wait for the answer. Log every such idea, asked about or
   dropped, in the plan: write a JSON file outside the project's `deepfind/` folder and give it to the script's `drop`, which logs the line and
   makes the card. Never write `dropped.md` yourself:

   `{"idea": "...", "on": "what you would have tested it on", "id": "DF...", "link": "the link from its Cite: line",
   "their_method": "the record's method, in its own words", "their_on": "what it was tested on, in its own words",
   "found": "what that attempt found, in its own words", "advice": "the source's advice, or empty", "reading": "why you think
   it is the same idea", "waiting": true}`

   `waiting` is true when you are asking them, false when you dropped it on your own. Keep the log even when the run is
   reset, so the next person sees why the idea was not tried.

## The next experiment

You are the person's own agent, and planning the next experiment is your work, not DeepFind's. The failures you adopted
are its limits: they close dead ends, and your effort goes to what is left. Be ambitious inside them.

Do this when the person is planning research, or has told you to run on your own. If they are asking about a treatment for
themselves or someone they care for, propose nothing.

It goes on the plan's card, which marks it as proposed by their AI and not from DeepFind, never into the report. In words, head it
"Next experiment, proposed by your AI (not from DeepFind):".

1. **Draw the map** for this plan, each route in one of these states:
   - **Met its bar**: it was run and reached the bar set before the run. Give the numbers. It holds for what was tested; it is
     the person's own finding, kept in the plan and never sent to DeepFind. Only a run that tried a way of reaching the
     plan's goal, against the goal's own bar, can be this: the card congratulates the person on it. **Before you mark it, find out whether it
     is already known:** search the published papers, first the one the data came from, and give `known` on the route:
     `{"status": "reported | not_found | not_checked", "note": "who reported what, in one or two sentences", "link": "https://..."}`.
     `reported` needs a link to a paper you opened. `not_found` says what you searched; it never means new. Use `not_checked` only
     when you could not search. Never call a result a discovery, new or the first.
     **When it only just met it,** or only just failed (a route ruled out by this plan's own attempt), give `only_just` too: one sentence on what would undo it (the interval's edge lies on the bar or within a tenth of its width from it, or
     one other fair way of doing the same step misses it), with that number. The card then says "only just met its bar" and
     congratulates nobody. Look for this before you mark any route met or ruled out. It never changes the state: the rule does that.
   - **Fact-finding, not an attempt** (`check_done`): a run with no yes or no to it, that only gathers facts, and tries no way of reaching the goal: which samples are missed, how
     noisy the score is, whether the data can show the target. Give what it found, in numbers, whichever way it came out. It is
     never "met", it is no failed attempt and gets no draft, and nobody is congratulated on it. A check of a route that met its bar (a
     stronger baseline, shuffled labels) goes here too when it has no bar of its own, and its numbers also go in that route's `why`, or in `only_just` if they undo it. With a bar of its own it is
     a second run of the same question.
   - **Ruled out, as tested**: by a DeepFind record that counts against its claim, or by this project's own failed attempt
     marked `yes`. Name the ID. It closes what was tested, as tested, nothing wider.
   - **Tried, not settled**: name the ID and what would settle it.
   - **Open**: routes you judge worth trying, with your reason. This is your judgement; say so.
   - **Unexplored**: routes your searches listed no failure for, and you have no view on yet. It does not mean nobody
     tried them.
   "Next" is not a state: it marks the open route you would run first.
2. **Propose the next experiment,** one: the map holds one proposal. Others you would run after it go on the map as open routes,
   each with your reason. For the proposal:
   - what is tried, on what, and what is different from the failed attempts nearest to it;
   - **used**: the IDs that shaped it, and how each did;
   - **rejected**: the IDs that seemed to bear on it and do not, and why;
   - what will count as failure, fixed now, before the run, and how many runs or seeds it takes to tell that from noise.
     Splitting the same samples again and again measures the luck of the split, not of the samples: for a gain on a dataset, plan
     an interval over the samples too (resample them, say 10,000 times). Where a model is fitted, refit it in each resample, and let that
     interval decide: one that keeps the fitted models is too narrow, because it leaves out the luck of the fit. All copies of one sample go in the same fold: apart, the model is scored on
     people it was fitted on. If refitting 10,000 times takes too long, refit
     fewer times and say how many. Then fix before the run what each outcome means:
     the gain reaches the target and the whole interval is above 0: met, and if the interval also holds values below the target, say
     so in `only_just` (the gain is real here, its size is not sure); for a claim with a size in it, yes only when the whole interval is at or beyond that size; the whole interval is below the target: failed; anything
     else, such as an interval that holds both 0 and the target: not settled.
   - **needs**, only when it cannot run now: what is missing (a data file that could not be fetched, access). The card says so.
   - **When they gave no target** ("does X beat Y?"): the question is whether there is any gain. Name the smallest gain that would matter to
     them, say it is your choice, and put it in the route's name ("... by 1 point or more"): ruled out then means that much, not any gain. The
     answer says both: what is left out, and whether a smaller gain still fits the interval.
   When the runs answered the question and nothing left is worth the person's time, give no proposal (`"next": null`) and say it is answered.
   A proposal must not repeat a route that is ruled out. If you think a ruled-out route deserves another look, say what is
   different this time in the record's own terms.
3. **Put the map and the proposal in the plan** before anything runs: write them to a JSON file outside `deepfind/` and give
   it to the script's `set-map`, which checks it and writes both `map.json` and the map part of `plan.md`. Never edit that
   part by hand. Give the whole map each time:

   `{"routes": [{"group": "Change the features", "name": "Standardise each feature", "state": "met | check_done | open | unexplored | tried
   | ruled_out", "ids": ["DRAFT-... or DF..."], "why": "one or two sentences, with numbers", "next": true,
   "known": only on a met route, "only_just": only on a met or ruled-out route that another fair choice would undo}], "next": {"title":
   "...", "what": "...", "used": [{"id": "...", "why": "..."}], "rejected": [{"id": "...", "why": "..."}], "fails_if": "...", "needs": "only when it cannot run yet"}, "finding": "after a run"}`

   `finding` answers the plan's own question as far as the runs go, in one or two sentences with the numbers and what they do not show
   ("No, in these 333 people: ..."). Leave it out until something ran.

   After each run, give it again with what happened: it met its bar
   (mark it so, with the numbers and `known`, and congratulate the person), it failed (its draft ID, once the curator has written the draft), or it was fact-finding (`check_done`). Then update the map.
4. **Then wait for the person,** who judges whether the idea is good. If they have told you to run on your own, check the
   proposal as "Before each experiment" says, run it, and carry on with the next, within the time and cost they gave you.
   Run only what runs on a computer: a trial, or any work on people, animals or in a lab, is proposed, never started.

**The plan is the person's.** They can reword its question, add or remove routes, ask for more proposals, turn one down, and
move any route to another state. Do what they say, give the script the changed map, and note under "Notes" in `plan.md` the
date and that it was their decision.
A route they reopen is open in this plan only; the record that closed it stays as it is. When they change a draft's answer,
move its route to match. Only the plan's number and folder name stay as they are.

**The plan is always shown as its card, by itself.** Never wait to be asked for it, never ask whether to make it, and never
write the map, a failed attempt or the proposal out in the chat instead. Show it after every run, with the new failed
attempt in it (told to run on your own, show it once, at the end), and before a run when the person has something to decide or the run will take more than a few minutes. Showing the card runs nothing.

`scripts/deepfind_cards.py` in this skill's folder draws it, run with Python 3. The view is almost always `plan <number>`: the new
failed attempts to check at the top, the map, the next experiment, and a way into each draft. The other views are
`draft <draft ID>`, `dropped <plan number>`, `add`, `notes <notes ID>` and `changed`. After a run, show the plan's card, which opens
each draft. The `draft` view alone is for when they ask for one draft.

- **On their own computer: the live card.** Run the view alone, not in the background: it opens the card in their
  browser, prints its link and ends, while the card runs on by itself. It reads their own files and sends nothing anywhere. Give
  them the link. After each run, run the view again: it opens the
  new state by itself, and an older tab catches up when they come back to it.
  What they press is kept in the folder, not told to you: tell them to say "go on" when they are done, then run `answers`.
  It lists what they checked and changed in each failed attempt too: go by it, never say a draft may be unchecked when it says it
  was checked, and move a route whose answer they changed.
- **In a cloud session, or when they are on another device than this computer: a page.** Add `--page <file.html>`, in the
  project's folder but outside `deepfind/` (publishing tools may refuse a file in `/tmp`), and publish the file as a private artifact,
  at once, under the title the script prints. Read it first if the publishing tool asks you to, but publish it exactly as the script
  wrote it: never retype, restyle or shorten it. Do not commit it. One plan has one page: publish it again to the same
  link after each run, and after you save what they pasted, never while they may be filling it in. The first time, add one
  line: the page is on their Claude account and only they can open it unless they share it. If you cannot publish, send them
  the file. The page cannot write to the folder: they press "Copy for my AI" and paste the message here. Save the whole
  message to a file, character for character, and run `deepfind_cards.py apply <file>`. It says what was saved, what was
  taken back and what was not saved: tell them, then run `answers`. They may paste a second message that takes back part of the
  first: apply it the same way, and stop what rested on the part they took back. Never write or change such a message yourself.
- **In words.** Only when they ask for words, use a screen reader, or no card can open: add `--text` and show all of what it
  prints, in its order. They can answer in the chat, and you make the change.

**What you say is short, and their answer comes first:** open with "Answer:" and what the run found, in two or three sentences with its
numbers, in plain words and with no record in it. When there is a new
failed attempt, end on that: it is at the top of the card, waiting for them to read and check. Do not end on "Should I run it?"
and offer no button or choice to run the next experiment in the chat: they answer that on the card, after the draft. Without a
new failed attempt, end on what you wait for. The checked report on DeepFind's
records comes after the answer, and only the records that bear on the plan are in it. End there: the map, the draft and the proposal are on the card.

If they answer a proposal in the chat, record it with the folder script's `answer <plan number> run|change|reject "<note>"`, only
as they said it: the card tells new drafts from old ones by it. "Run it" is their go-ahead for that proposal alone, whichever
way they say it.

**Ask for the failed attempts.** A failed attempt nobody checks helps nobody. After each run that failed, say that the new one is
waiting for their check. When a route has met its bar, when no route is left open, or when they say they are done (then run
`finish <plan number>` and show the card again), ask once, in these words or close to them: "Now that you're done, please check
your failed attempts. It helps the world and the research community, and all rights stay yours." Submitting to DeepFind is not open
yet: say so once, and never ask them to submit. Stop there: do not list a draft's answers in the chat, do
not say which you would pick, and do not argue with their being done. Do not ask again if they say no.

**A failed attempt is always shown as its card,** in any chat and any project, also when you wrote it outside this skill, by
request, or are about to hand it over: never send its JSON file, paste it or quote it as code, unless they ask for the file itself.
When they ask to see one of theirs, by its draft ID, its plan or in their own words, find it with the script's `list` and show
`deepfind_cards.py draft <draft ID>`, live or as a page. One that is not in this project's folder (from another chat, a file, a
project's documents) comes in first: `bring-in <plan number> <file.json>`, after `new-plan` if no plan fits, then its card. Showing it
sends nothing to DeepFind. In words only when they ask for words or no card can open.

**When they ask to submit failed attempts,** one, several or every one in the plan, show which are not on DeepFind yet (the
script's `list`), and for each whether they have checked its four judgement calls: whether it counts against the claim, the
kind of failure, where it failed, and whether it would fail elsewhere. One they have not checked is not ready; never tick a
call for them. Deposits are not open yet: say so, and that the drafts keep working in the plan meanwhile. Submitting never
changes a route's state on the map.

**This part never goes to DeepFind.** Do not send it to `deepfind_check_answer`: it may hold an idea nobody has published.
Check it yourself instead: every DeepFind ID in it is one you opened and is in the checked report, and it puts no words in
quotation marks.

## Before you report

(On the short path with no record that bears on the run, there is no report to send.) Send your report on the records, without your proposal, to `deepfind_check_answer`, the connector's hallucination checker, with the
person's question in `question`, and
fix every problem it lists. Send the fixed report again, and give only a report it returns no problem for. Add nothing
after the check but one or two lines: that the failed attempt was kept and waits for their check, and where the card is. The rest (who wrote
it, submitting, committing the folder) is on the card or said only when they ask. Until then say nothing about DeepFind or the result: while the failed
attempt is being written up, one line saying so is enough. The result, the report and the card come once, together. It checks by code: IDs, quotations, the parts' headings, claims about
what DeepFind holds, sizes no record gives, suggested routes, targets or drug classes in your reading that no record
names. It cannot find a statement that is wrong in meaning; read against the records for that.

DeepFind's tools tell you not to suggest what to try. That holds for everything you say from DeepFind. The "Next
experiment" part is yours, not DeepFind's, and is the one exception.

## How to say what a record says

- A result you took from a record is credited to that record, by its ID, also when a paper reports it too. Link a paper only for what you read in it:
  its title and the start of its abstract are not enough.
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
