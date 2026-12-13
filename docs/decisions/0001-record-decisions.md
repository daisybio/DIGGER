# 0001: Record decisions as ADRs
Date: <YYYY-MM-DD> · Status: accepted · Task: none

## Context
Design and scientific decisions get lost in chat sessions, and a paper's methods section needs them later.

## Decision
Every settled decision goes into docs/decisions/NNNN-<slug>.md, written by whoever made it (me, Claude or Codex).

## Alternatives considered
- Only SPEC.md per task – lost once the task is closed.

## Consequences
Agents read the ADRs during Align and Plan instead of re-asking settled questions.
