# DeepFind for Claude Code

DeepFind keeps records of research attempts that failed: what was tried, on what, and what happened. This plugin makes a
researcher's agent check DeepFind before it runs an experiment, cite any record that bears on the plan, and draft a record
when a run of its own fails.

It adds:

- the DeepFind connector, `https://deepfind.com/mcp`: two read-only tools, `deepfind_search` (records listed for a
  treatment or condition) and `deepfind_get_record` (one record in full, with its known problems);
- the skill `check-deepfind-first`: before each experiment, search, read every record that may bear on the plan, tell the
  person with each record's ID and link, and drop or change an idea that a record shows already failed under the same
  setup, logging the record's ID;
- the skill `record-failed-attempt`: when a run fails, draft a record in DeepFind's format in `deepfind-drafts/`.

DeepFind's records today are mostly clinical trials that stopped early, from ClinicalTrials.gov. A search that lists
nothing says nothing about whether an idea was tried. DeepFind does not take deposits from outside yet: drafts stay in
your project.

## Install

    /plugin marketplace add webspider999/deepfind-plugin
    /plugin install deepfind@deepfind

## Licence

DeepFind's records are CC BY 4.0: share and adapt them, commercial use included, crediting each record by its ID and link,
linking the licence, and saying if you changed it. This plugin's code and text: all rights reserved, DeepFind.
