---
type: Knowledge Fragment
title: 2026-12-28 · Verification of SDR-0031 in a structured question
description: The structured question that asked the owner to verify SDR-0031, how a projection ref in an operational instance names a concept of its parent chain and how it is checked open, closed and extracted (tracker item okf-zvn.5), and the owner's answer, which confirms it at its version.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-28T17:22:09Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "7fd8f5256f4f1bb113334b99f80cb445c2268012" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-28T17:22:09Z }
---

# Record

On main at commit 7fd8f52, the change not yet committed. SDR-0031's `generated.at` was 2026-12-28T17:20:43Z when the question was asked and when the answer was applied. One structured question, single-select, header "SDR-0031":

> okf-zvn.5: do you verify SDR-0031 (decisions/standard/SDR-0031-projection-parent-refs.md) at generated.at 2026-12-28T17:20:43Z? (1) A projection ref in an instance may name a concept up its parent chain with `bundle`: { bundle: ../.., path: /base/…, sha256 }. `bundle` is relative to the instance root, as `parent` is. (2) `bundle` must be the parent or an ancestor via `parent`. Anything else is PROJ_BAD_VALUE, and so is any `bundle` on a bundle with no `parent` that is not closed. (3) /base/ only; /projections/ with `bundle` is PROJ_BAD_VALUE. (4) A ref without `bundle` is unchanged; a bundle that passed keeps passing. (5) Open instance: PROJ_REF_MISSING, the sha256 required when composed, PROJ_DRIFT and --record-hashes, as for any ref. (6) Closed: shape and hash presence only, with no DRIFT and no REF_MISSING. Extracted (no parent): shape only, never resolved (your answer). Own refs unchanged. (7) The check runs on one bundle only; recursion is okf-zf8. (8) Out of scope: siblings, depends_on bundles, other repositories. (9) It supersedes neither SDR-0015 nor SDR-0023; it adds to SDR-0015 decision 2 and is not breaking.

- "Yes, verified": "Adds verified { by: human:jisequilla, at: date -u at your answer }, sets status: stable, and keeps the question as a fragment. Also in the concept: the worked example (a req-0001 handoff citing ADR-0001 is PROJ_REF_MISSING today; with bundle: ../.. it passes, drifts while open, is silent once closed); the okf-jel decision comes later (Q3); 10 rejected alternatives; follow-up okf-waq as feat: with no !."
- "Not yet": "Say what to change in the notes; I change it and ask again with the new generated.at."

The owner's answer: "Yes, verified". No notes.

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| SDR-0031 at its version | — | verified | [SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md) |
