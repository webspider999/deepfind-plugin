---
name: add-failed-attempt
description: Use when the person wants to add a failed attempt that did not come from this session, such as an old experiment, a lab result, work done with another AI, or a failure they read about. Asks a few questions, mostly choices, and writes it into the plan's own folder, where it limits later proposals.
---

# Add a failed attempt from elsewhere

The person knows of a failure this project should learn from. Put it in the folder of the plan it bears on. Nothing is sent
to DeepFind.

**Offer the card first:** `deepfind_cards.py add`, live or as a page, as the check-deepfind-first skill says. It asks everything
below, makes the new plan if they want one, and writes the attempt. Ask here instead if they would rather answer in words.

**When they give you notes,** in the chat or through the live card:

1. Notes from the chat: put them in a file, word for word, and run the folder script's `keep-notes <file>`, which prints the
   notes ID. Notes from the live card: `answers` shows where they are.
2. Know the plan. If they told you which, or asked a new question, use it or make it now; otherwise leave it for the card.
3. Read the notes and write `{"plan": <its number, if you know it>, "found": [...]}` to a JSON file, one entry for each failed
   attempt of their own or their team's, with `name`, `claim`, `tested_on`, `method`, `outcome`, `field`, `year`, `failure_type`,
   `counts_against_claim`, `failure_layer`, `transferability` and `performed_by`, each empty when the notes do not say. Give it to
   the folder script's `found <notes ID> <file>`.
4. Show `deepfind_cards.py notes <notes ID>`, by itself. Beside it say in two or three sentences what you found, what you had to
   read into the notes, and how many answers are empty. Do not list the empty answers in the chat and do not suggest any: they
   are theirs to give, on the card.
5. When they are done, update the plan's map and show the plan's card.

To ask here, start with two questions, each with choices to pick from (use `AskUserQuestion` where you have it):

1. **Which plan is this for?** Offer the plans the script's `list` shows, by number and question, and "a new plan". (The
   check-deepfind-first skill says where the script is.) **If they pick a new plan, make it before anything else:** ask what
   the plan wants to find out, in their words, make it with the script's `new-plan`, and tell them its number. Never make up
   the question for them, and never write a failed attempt until its plan exists.
2. **Whose work is it?** Their own or their team's, or somebody else's.

## Their own or their team's

Two ways; let them choose. **Answering:** ask the questions below. **Let their AI fill it in from their notes:** they paste
notes or name a file (a lab notebook page, a results file, an old report). You read it, fill in the answers for every failed
attempt it holds, and leave an answer empty when the notes do not say. Then show them all of it, ask only for what is empty,
and add nothing until they have checked it and every answer is filled in.

| Ask | How | Field |
|---|---|---|
| What did you expect to work? | their words, as something that could be true or false | `claim` |
| What did you test it on, and how many? | their words and a number | `tested_on` |
| How did you test it? | their words | `method` |
| What happened? How many times did you see it? | their words, with numbers if they have them | `outcome` |
| What kind of failure was it? | **choose:** no effect found; the opposite effect; did not replicate; did not reproduce; stopped early; method dead end; dropped before a real test | `failure_type` |
| Does it count against the idea? | **choose:** yes; no; unclear | `counts_against_claim` |
| Where did it fail? | **choose:** the code broke down; the task was misread; the method did not work; the idea is contradicted; the measure could not tell | `Failure layer:` |
| Would it fail elsewhere too? | **choose:** expected to; not necessarily, tied to this setup; not necessarily, tied to this sample; I can't say | `transferability` |
| Who did the work? | **choose:** people; an AI; both | `performed_by`: `humans`, `ai_agent`, `mixed` |
| What field, and when did you get the result? | the field and at least the year | `field`, `dates.result` |
| Is it written up or shared anywhere? | links; optional | `links` |

- Where the table says **choose**, offer exactly those choices and write the format's own value for the one they pick, as the
  record-failed-attempt skill lists them. Never put their own words in such a field, and never pick for them: if you
  suggest one, say it is your suggestion.
- Ask two to four at a time, and skip what they have already told you.
- Use their words for what happened. Leave out what they do not know; never fill a gap yourself. If they cannot say what was
  tested or what happened, it is a note, not a failed attempt: put it in the plan's `plan.md`.
- No patient information, and nothing they may not share.

Get the ID and path from the script's `new-draft`, and write the attempt as the record-failed-attempt skill's template and
rules say, with these differences: `origin` is `deposit`; `depositor` is `{"kind": "person"}`, with a name only if they ask
to be named. Read it back to them and correct it until they say it is right.

Then ask whether they have another. They can add as many as they like: keep the plan, the field and who did the work from
the last one unless they say otherwise. If they give you many at once, write them all, then show them together, one line
each with its four choices, to correct in one go.

## Somebody else's

A failure from a paper, a registry or another person is not theirs to deposit, so do not write a draft. Search DeepFind for
it first: if it is listed, adopt or reject that record. Otherwise add a line to the plan's `from-elsewhere.md`: what was
tried, on what, what happened, the link you read it at, and used or rejected for this plan and why. If neither you nor the
person has the source, say so on the line, and do not let it rule a route out.

## Then

Update the plan's map, as the check-deepfind-first skill says, and tell the person which proposals it changes.
