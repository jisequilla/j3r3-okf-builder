---
type: Knowledge Fragment
title: 2026-12-28 · Parent refs of an extracted instance, the owner's answer
description: The structured question of 2026-12-28 in the worker session on what the projection check reports for a parent ref in an extracted instance, which is closed and has no parent, asked because the router's ticket for SDR-0031 gave two rules for that case, with every option offered and the owner's answer, distilled into SDR-0031.
tags: [fragment, projections, bundles, distillation]
status: draft
occurred_at: 2026-12-28T17:19:19Z
origin: Claude Code session in this repository (okf-worker-session); the tracker records okf-zvn.5
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-28T17:20:12Z }
---

# Record

On main at commit 7fd8f52, before anything was written. One structured question, single-select, header "Extracted"; "(Recommended)" is part of the label as shown.

> okf-zvn.5 (parent refs) has a gap in what you settled with the router. By SDR-0023 decision 9 and OKF-STANDARD l.204, only a closed instance can be extracted, and extracting removes its `parent`. The ticket's decision 2 says any `bundle` key on a bundle with no `parent` is PROJ_BAD_VALUE, and it also names "an extracted instance that is still open", which cannot exist. Its Consequences line says instead that "an extracted closed instance keeps its parent refs unchecked, as decision 6 gives". None of your five answers covers extraction. For an extracted instance (state: closed, no parent), what does okf_projection.py report on a projection ref with `bundle`? I'll keep your answer as a fragment of this session, cited by the decision as a second source; that fragment is one file beyond the ticket's list.

- "Shape only (Recommended)": "Its parent refs are checked for shape only: `bundle` is a relative path of `..` segments, `path` is under /base/, and the sha256 is present on a composed projection. They are never resolved: no PROJ_BAD_VALUE for the missing parent, no PROJ_DRIFT, no PROJ_REF_MISSING. Decision 2's 'no parent means PROJ_BAD_VALUE' applies only to a bundle that is not closed (a domain bundle). It matches the ticket's Consequences line and decision 6, and an extracted handoff keeps passing."
- "PROJ_BAD_VALUE": "Decision 2 as written: with no `parent`, any `bundle` key is PROJ_BAD_VALUE, extracted instances included. Simpler rule. But a closed instance is never edited, so its handoff fails the projection check for good once it is extracted. A bundle that passed would stop passing."
- "Leave it out": "The decision names domain bundles only in decision 2, says nothing about extracted instances, and leaves them to okf-waq or a later decision. Smallest change, but the code in okf-waq then has no rule to follow for that case."

The owner's answer: "Shape only (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| An extracted instance's parent refs are checked for their shape only; a `bundle` key on a bundle with no `parent` is PROJ_BAD_VALUE only when that bundle is not closed | — | added | [SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md) |
