# HANDOFF: dependency-upgrade
Tier: M · Phase: 1 done, Phase 2 next · Branch: dependency-upgrade · Last work commit: d148b63

## Done so far (details in EVIDENCE.md)
- Phase 1 image and code port: web and verify images on Python 3.12.16 and Django 5.2.20, `pip check` clean, full pins in docker/web/requirements.txt (EVIDENCE.md "Phase 1 / Results").
- Acceptance tests A1, A2, A3, A7 and A8 pass. A3 and A2 were changed with the user's approval (EVIDENCE.md "Shortcuts").
- Pandas 2 fixes found by the fast suite: `.at[mask]` and three `DataFrame.append` calls; fast suite 21 passed (EVIDENCE.md "Early findings").
- Preprocess pipeline ported and smoke-tested, normal and strict (EVIDENCE.md "Preprocess pipeline"): `./tests/preprocess_smoke/run.sh --strict`.
- DIGGER_env.yml now installs the web requirements plus seaborn and PyYAML.

## Decisions
- ADR 0002 (Python 3.12, Django 5.2), 0003 (PostgreSQL 16), 0004 (pickles stay as published; updated: DataFrame pickles load through `pd.read_pickle`).
- dna_features_viewer stays, so biopython 1.88 stays installed; the user approved this.

## Open questions
- Which of the unrelated preprocess bugs listed in EVIDENCE.md should be fixed (graph_attributes.py output path, `backup_graph` yaml key, mygene fallback keyed by `_id`, one-row `squeeze`, circular `pdb_mouse.pkl`, `inplace=True` in the unused ddi_network.py)? The user decides.
- Does gseapy 1.3.2 accept KEGG_2019_Human, Reactome_2016 and WikiPathways_2019_Human? Settle in Phase 2.

## Notes
- The Docker daemon cannot see /tmp: run acceptance tests with `--basetemp=$PWD/.claude/.cache/<new name>` (a name not used before, because earlier dirs hold root-owned files).
- The Stop hook's fast.sh lists old CRAP violations because it runs without the baseline; compare with `crap.py --baseline .claude/skills/verify-repo/baseline/crap.json`.
- Old images are tagged digger-web:py37 and digger-verify:py37 for rollback.
- Codex CLI can hang; wrap calls in `timeout 540`.

## Next step
Phase 2 on the laptop (PLAN.md): run fast.sh and harness.sh, the NEASE golden test, test_pages, test_handoff and test_settings_guard, fix any remaining pandas 2 or numpy 2 breakage in container/domain (never the golden file or tests), run a NEASE classic_enrich with the three Enrichr libraries, then acceptance tests A4, A5 and A6. Known leftovers: `~elm_mapped.empty` in nease/process.py and nease/functions.py, `applymap` in domain/test_nease.py.
