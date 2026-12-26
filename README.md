# DeepFind for Claude Code

DeepFind keeps records of research attempts that failed: what was tried, on what, and what happened. This plugin makes a
researcher's agent check DeepFind before it runs an experiment, cite any record that bears on the plan, draft a record
when a run of its own fails, and propose the next experiment inside those limits.

## Four read-only tools

They come from DeepFind's connector, `https://deepfind.com/mcp`. They only read: none of them changes anything, in your
project or on DeepFind.

| Tool | What it does |
|---|---|
| `deepfind_search` | Lists the records for the names in a question: a treatment, a condition, or an approach's own words. |
| `deepfind_get_record` | Opens one record in full, with its known problems. |
| `deepfind_read_field` | Every record in one field in one read, a line each. So far: Alzheimer's disease. |
| `deepfind_check_answer` | The hallucination checker. Checks a report's IDs, quotations and claims against the records, by code. |

## Three skills and one agent

| Part | When it runs | What it does |
|---|---|---|
| `check-deepfind-first` (skill) | Before each experiment | Reads your project's own failed attempts, then DeepFind's. Adopts or rejects each record that bears on the plan, with the reason, and reports them with their IDs. Then your agent proposes the next experiment, in a part marked as its own and not from DeepFind. |
| `record-failed-attempt` (skill) | When a run fails | Hands the run's own files to the curator, keeps the draft with its plan, and shows it to you. |
| `add-failed-attempt` (skill) | When you ask | For a failure from elsewhere. Asks a few questions, or fills in the answers from your notes for you to check, and keeps it with the plan it bears on. |
| `failure-curator` (agent) | Started by `record-failed-attempt` | Drafts the record. It is not the agent that ran the experiment. |

## Your project's `deepfind/` folder

Your agent keeps one folder at the top of your project, with a folder inside it for each plan. Plans are numbered in the
order they are made (`plan-001`, `plan-002`), and a small script keeps the numbers, names and files from ever being mixed
up. It needs Python 3 and sends nothing anywhere. A plan's folder holds only what belongs to that plan: the DeepFind
records used and rejected, with why; its own failed attempts; the ideas dropped; each proposal; and a map of what met its
bar, what is ruled out, tried but not settled, open and unexplored. You can change any of it, by asking or in the file.
The files are plain text, so any AI model can read them, and you can copy the folder to another tool.

Starting a new project? Ask your agent to use the failed attempts from an earlier one: they come from all its plans.

A failed attempt goes into the folder by itself, with its own ID. It goes to DeepFind only if you submit it, and then keeps
both IDs. Kept only in the folder, it can be lost with your computer or session; on DeepFind it has a permanent ID and all
your projects can find it. DeepFind does not take deposits yet. Whether a proposed experiment is a good idea is yours to
judge.

## Cards

Your agent can show a plan or a failed attempt as a card: the plan's map, the next
experiment with Run it, Change it and Not this one, each failed attempt to read and correct, and a form to add one from
elsewhere. A small program in the plugin draws them from the files in your `deepfind/` folder. It needs Python 3.

| Where you use Claude Code | What you get |
|---|---|
| Terminal, desktop app or VS Code, on your computer | The live card, in your browser. It saves by itself. Only your computer can open it, and it sends nothing anywhere. |
| On the web, or from your phone | The same card as a private page on your Claude account. You press "Copy for my AI" and paste the message in the chat, and your agent saves your answers. Nothing is sent before that. |
| Anywhere, or with a screen reader | The same thing in plain words, in the chat. Ask for it in words. |

A private page holds the plan or attempt it shows, unpublished work included, and is kept by Claude, not DeepFind. Your agent
makes it without asking. Only you can open it unless you share it. If you do not want pages, tell your agent to use words.

Everything you press on a card can be undone, one answer at a time, also after it was saved.

The cards are built to WCAG 2.2 AA: they work with a keyboard alone, at 400% zoom, in light and dark.

## What DeepFind holds

Clinical trials from ClinicalTrials.gov, stopped early or run to a result, and a few software and machine-learning dead ends from the
Null Registry. [Browse the library](https://deepfind.com/r). A search that lists nothing says nothing about whether an
idea was tried. DeepFind does not take deposits from outside yet: drafts stay in your project.

More: [DeepFind](https://deepfind.com) and [using it with other AI apps](https://deepfind.com/ai).

## What leaves your computer

The names your agent searches, the record IDs it opens, and the full text of any report it sends to the hallucination
checker go to deepfind.com. The plugin sends no draft and no proposal: your agent is told to leave its next experiment out
of what it sends to the checker. If a report holds something you may not share, tell your agent not to send it to the
checker. See the [privacy page](https://deepfind.com/privacy).

## Install

    /plugin install deepfind --marketplace webspider999/deepfind-plugin

On a Claude Code older than 2.1.275, use two lines:

    /plugin marketplace add webspider999/deepfind-plugin
    /plugin install deepfind@deepfind-plugins

### Turn on updates

Claude Code does not update plugins like this one by itself unless you tell it to. Run `/plugin`, open Marketplaces, choose
`deepfind-plugins` and turn on auto-update. To update by hand, choose Update marketplace in the same place.

### Claude Code on the web

The `/plugin` commands above are for your own computer. On the web, add DeepFind to your Claude account instead:

1. **The plugin.** In Claude, open Plugins, Add, Add marketplace, enter `webspider999/deepfind-plugin`, and add DeepFind. Turn on
   Sync automatically for that marketplace to get new versions by themselves.
2. **The connector.** In Plugins, Add, Add custom connector, enter `https://deepfind.com/mcp`. A connector does not need its host allowed in the
   environment's network settings.
3. Start a new session.

Without the connector, you would have to add
`deepfind.com` to the environment's allowed domains. The cards open there as private pages.

## Licence

DeepFind's records are CC BY 4.0: share and adapt them, commercial use included, crediting each record by its ID and link,
linking the licence, and saying if you changed it. This plugin's code and text:
all rights reserved, DeepFind. You may install and use it; you may not copy, change or republish it. See LICENSE.
