---
name: add-failed-attempt
description: Use when the person wants to add a failed attempt that did not come from this session, such as an old experiment, a lab result, work done with another AI, or a failure they read about. Asks a few questions and writes it into the plan's own folder, where it limits later proposals.
---

# Add a failed attempt from elsewhere

The person knows of a failure this project should learn from. Put it in the folder of the plan it bears on. Nothing is sent
to DeepFind.

First ask which plan it is for (list the plans in `deepfind/README.md`; the check-deepfind-first skill says how the folder
is laid out), and whether it is their own or their team's work, or somebody else's.

## Their own or their team's

Ask only what they have not told you, a few questions at a time, in plain words. If they give you files, read those first.

1. What did you expect to work? (`claim`, written so it could be true or false)
2. What did you test it on, and how many? (`tested_on`)
3. How did you test it? (`method`)
4. What happened, with the numbers if you have them, and how many times did you see it? (`outcome`)
5. What kind of failure was it? (`failure_type`)
6. Does it count against the idea: yes, no, or unclear? (`counts_against_claim`)
7. Would it fail elsewhere too, or only in this setup or sample? (`transferability`)
8. What field is it in, when did you get the result, and who did the work: people, an AI, or both? (`field`,
   `dates.result`, `performed_by`: `humans`, `ai_agent` or `mixed`)
9. Is it written up or shared anywhere? (`links`; optional)

Write it as the record-failed-attempt skill's template and rules say, in the plan's `failed-attempts/`, with a new draft ID
in the file's name, and with these differences: `origin` is `deposit`; `depositor` is `{"kind": "person"}`, with a name only
if they ask to be named. Use their words for what happened and their answer for what it counts against. Leave out what they
do not know; never fill a gap yourself. If they cannot say what was tested or what happened, it is a note, not a failed
attempt: put it in `plan.md`.

Read it back to them and correct it until they say it is right. No patient information, and nothing they may not share.

## Somebody else's

A failure from a paper, a registry or another person is not theirs to deposit, so do not write a draft. Search DeepFind for
it first: if it is listed, adopt or reject that record. Otherwise add a line to the plan's `from-elsewhere.md`: what was
tried, on what, what happened, the link you read it at, and used or rejected for this plan and why. If neither you nor the
person has the source, say so on the line, and do not let it rule a route out.

## Then

Update the plan's map in `plan.md`, as the check-deepfind-first skill says, and tell the person which proposals it changes.
