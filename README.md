# DeepFind for Claude Code

DeepFind keeps records of research attempts that failed: what was tried, on what, and what happened. This plugin makes a
researcher's agent check DeepFind before it runs an experiment, cite any record that bears on the plan, and draft a record
when a run of its own fails.

## Three read-only tools

They come from DeepFind's connector, `https://deepfind.com/mcp`. They only read: none of them changes anything, in your
project or on DeepFind.

| Tool | What it does |
|---|---|
| `deepfind_search` | Lists the records for the names in a question: a treatment, a condition, or an approach's own words. |
| `deepfind_get_record` | Opens one record in full, with its known problems. |
| `deepfind_check_answer` | The hallucination checker. Checks a report's IDs, quotations and claims against the records, by code. |

## Two skills and one agent

| Part | When it runs | What it does |
|---|---|---|
| `check-deepfind-first` (skill) | Before each experiment | Reads your project's own failed attempts, then DeepFind's. Adopts or rejects each record that bears on the plan, with the reason, and reports them with their IDs. |
| `record-failed-attempt` (skill) | When a run fails | Hands the run's own files to the curator, and shows you the draft. |
| `failure-curator` (agent) | Started by `record-failed-attempt` | Drafts the record in `deepfind-drafts/`, at the top of your project. It is not the agent that ran the experiment. |

## What DeepFind holds

Clinical trials that stopped early, from ClinicalTrials.gov, and a few software and machine-learning dead ends from the
Null Registry. [Browse the library](https://deepfind.com/r). A search that lists nothing says nothing about whether an
idea was tried. DeepFind does not take deposits from outside yet: drafts stay in your project.

More: [DeepFind](https://deepfind.com) and [using it with other AI apps](https://deepfind.com/ai).

## What leaves your computer

The names your agent searches, the record IDs it opens, and the full text of any report it sends to the hallucination
checker go to deepfind.com. The plugin sends no draft. If a report holds something you may not share, tell your agent
not to send it to the checker. See the [privacy page](https://deepfind.com/privacy).

## Install

    /plugin marketplace add webspider999/deepfind-plugin
    /plugin install deepfind@deepfind

### Claude Code on the web

A cloud session reaches only the hosts its environment allows. Add `deepfind.com` to the environment's allowed network
(the environment's network settings), or connect DeepFind in Claude's connectors: the skill uses that connector's tools
when the plugin's own cannot reach deepfind.com. Claude Code on your own computer needs neither.

## Licence

DeepFind's records are CC BY 4.0: share and adapt them, commercial use included, crediting each record by its ID and link,
linking the licence, and saying if you changed it. This plugin's code and text: all rights reserved, DeepFind.
