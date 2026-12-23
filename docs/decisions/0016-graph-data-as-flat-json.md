# 0016: Graph data as flat lists in JSON scripts
Date: 2026-12-23 · Status: accepted · Task: docs/work/code-structure

## Context
Python wrote the nodes and edges as JavaScript text, grouped by confidence in a dictionary. SPEC.md asks for lists of dictionaries that pass through `json_script`, and `test_A14` finds only plain lists.

## Decision
Each graph is one list of nodes and one list of edges. Every item names its `confidence`; a node appears once for every confidence among its edges. The user chose this on 2026-12-23.

Python names colours and lengths, such as `GREEN` or `PR_LENGTH`, and gives `width` as a multiple of `WIDTH_SCALE`. `visualization/graph_data.html` replaces them with the values of the page and groups the items for `createNetwork.js`. The function is part of the page and not of `createNetwork.js`, so that a cached copy of that file cannot break the pages after an update.

## Alternatives considered
- Keep the dictionary of confidences and fill it with dictionaries – `test_A14` would have to change.
- Send the final colours and lengths from Python – they differ between the pages and belong to the design.

## Consequences
A new confidence label needs an entry in `readGraph`. Labels with quotes or tags no longer break the script of a page.
