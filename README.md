# DeepFind for Claude Code

DeepFind keeps records of research attempts that failed: what was tried, on what, and what happened. This plugin makes a
researcher's agent check DeepFind before it runs an experiment, cite any record that bears on the plan, and draft a record
when a run of its own fails.

It adds:

- the DeepFind connector, `https://deepfind.com/mcp`: three read-only tools, `deepfind_search` (records listed for the
  names in a question: a treatment, a condition, or an approach's own words), `deepfind_get_record` (one record in full,
  with its known problems) and `deepfind_check_answer` (the hallucination checker: it checks a report's IDs, quotations
  and claims against the records, by code);
- the skill `check-deepfind-first`: before each experiment, read the project's own failed attempts, then DeepFind's; adopt
  or reject each record that bears on the plan, in a table, with the reason; report the records under four headings
  (ruled out, as tested; started, never tested; outside a failure's limits; no record), each with its ID; and drop an idea
  that a record shows already failed under the same setup, logging the record's ID;
- the skill `record-failed-attempt` and the agent `failure-curator`: when a run fails, a separate agent that reads only
  the run's own files drafts a record in DeepFind's format in `deepfind-drafts/`.

DeepFind's records today are clinical trials that stopped early, from ClinicalTrials.gov, and a few software and
machine-learning dead ends from the Null Registry. A search that lists nothing says nothing about whether an idea was
tried. DeepFind does not take deposits from outside yet: drafts stay in
your project.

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
