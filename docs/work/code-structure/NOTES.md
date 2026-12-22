# NOTES: code structure (phase 4 of the 2026-12-22 audit)
Status: not started. The user tested phases 1 to 3 on the server successfully on 2026-12-22, so this can start once their pull request is merged (ADR 0008).
This is input for `/align`, not an approved spec. Ask the user for the tier first.
Line numbers and counts are from commit 9dedc18, before phases 1 to 3. Check them again before planning.

## Goal
The code is easier to read and change, with no change in behaviour, page content or scientific results.

## Proposed work
1. **One data module.** Data is loaded in two places, `domain/Process/load_data.py` and `domain/nease/load.py`. The NEASE loader has a fixed species list, while the other one scans `domain/data/`. SQL on `exons_to_domains_data_<organism>` is written out in ten places in `Process/`, and six files define their own `engine`. Put loading, ID lookups and queries behind one module. Phases 1 to 3 already share the graph and add lookup dictionaries, so build on those.
2. **Thin views.** `domain/views.py` has 1,055 lines.
   - `setup_nease` and `set_previous_analysis` build almost the same result context; merge them.
   - `exon` and `transcript` repeat the code that merges domain nodes and edges, three times in total.
   - `isoform_level` and `exon_level` repeat the gene symbol lookup and ID clean-up.
   - `Process/` functions return tuples of up to 19 values; use named results.
3. **Shared templates.** `nease_result.html` (1,066 lines) and `nease_result_example.html` (1,360) differ by 326 lines; use one base template. `exon.html` (992) and `transcript.html` (1,035) differ by 709 lines, so share only the network-view parts.
4. **Graph data as JSON.** Python builds JavaScript text such as `{from: "...", to: "..."}` by joining strings in `transcript.py`, `exonstodomain.py`, `network_analysis.py` and `mutliple_query.py`. Return dictionaries and pass them with `json_script`. This also removes a class of injection bugs.
5. **Logging.** Replace 126 `print` calls with `logging`. No module uses logging today.
6. **Dead code.** No callers were found for these; search again before deleting:
   - `process_data.py`: `entrez_to_name_online`, `protein_to_transcript`, `domain_search`, `gene_to_all_transcripts_online`, `tranID_convert_online`, `unitpr_to_Ensemble`, and `req`, which only those use
   - `proteininfo.py`: `get_protein_info2`; `nease_output.py`: `nease_domains`
   - `setup/network_example_unused.html`, `code2.js`, `sigma.min.js`, and the commented-out code in `Process/`
7. **Continuous integration.** There are no GitHub Actions. The page and NEASE tests need the data files and `run/dev.sqlite3`, which are not in git, so either run only the tests that need no data or provide a small data set. The user decides.
8. **Pinned browser libraries.** `vis-network` and `feather-icons` load from unpkg without a version, so a new release can break pages or run changed code. Pin versions with integrity hashes, or serve them ourselves.

## Related findings that change scientific results
These came up in phase 3 and are not part of the restructuring. Handle them as separate changes, and only if the user decides so.
- Pathways are looked up by name. 102 human pathways and 1 mouse pathway share a name with another one, so both rows show the result of the first. For example, "Apoptosis" from Reactome shows the Wikipathways result.
- The mouse list of non-coding exons is a copy of the human one, so "remove non-in-frame exons" has no effect for mouse. A real mouse list needs a source.
- `process_spycone` returns variables that it never sets, so the input type `Spycone` always fails. This was read in the code, not run.

## Out of scope
- `preprocess/`, a new frontend framework, moving the graphs into a database, and a NEASE job queue.
- Renaming `mutliple_query.py`; CLAUDE.md says to keep the misspelling.

## How to prove that nothing changed
Reuse the page snapshots, golden NEASE snapshot, full enrichment table and acceptance tests from `docs/work/audit-improvements/`. Make one small commit per item.

## Questions for the user
- Should all items be done, or only some? Suggested order: 6, 5, 1, 2, 4, 3, then 8 and 7.
- How should tests in GitHub Actions get their data?
