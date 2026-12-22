# 0010: Scope and order of the restructuring
Date: 2026-12-22 · Status: accepted · Task: docs/work/code-structure

## Context
`docs/work/code-structure/NOTES.md` proposes eight items. They touch the same files, and the existing snapshots do not cover the NEASE result pages, reopened runs, the multiple-query page or the search forms.

## Decision
All eight items are done on one branch with one pull request. Each item has at least one commit of its own; a large item, such as the views or the graph data, is split into several small commits, and the snapshots are checked after each. The pull request is opened as a draft at the end of phase 1, because GitHub tests nothing without one, and stays a draft until the user has tested on the server. The order is: additional snapshots, continuous integration, dead code, logging, data access, views, graph data as JSON, shared templates, browser libraries. Exon and transcript pages share only their network-view parts.

The dead code to remove is:
- in `process_data.py`: `entrez_to_name_online`, `protein_to_transcript`, `domain_search`, `gene_to_all_transcripts_online`, `tranID_convert_online`, `unitpr_to_Ensemble` and `req`
- `get_protein_info2` in `proteininfo.py` and `nease_domains` in `nease_output.py`
- `setup/network_example_unused.html`
- the static files `code.js`, `code2.js`, `main.css`, `sigma.min.js`, `sigma.parsers.gexf.min.js` and `sigma.parsers.json.min.js`
- the folder `domain/database/`
- commented-out code in `Process/`
- `nease/file_equality_check.py`, an unused script with the path of another computer (added by the user on 2026-12-22)

## Alternatives considered
- Continuous integration last, as NOTES.md suggests – the restructuring itself would then not be tested on GitHub.
- Several pull requests – more server tests for the user.

## Consequences
Other websites that link to the removed static files would get HTTP 404. This cannot be seen from the repository. Findings that would change scientific results stay open and are handled separately.
