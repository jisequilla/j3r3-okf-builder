---
type: Knowledge Fragment
title: 2026-12-28 · Handoff refs to the instance's own projections, the owner's answer
description: The structured question of 2026-12-28 in the worker session on what okf-tickets does with a handoff ref to a projection of its own instance, a case the router's ticket for ADR-0046 left open, with every option offered and the owner's answer, distilled into ADR-0046.
tags: [fragment, skills, tracker, projections, distillation]
status: draft
occurred_at: 2026-12-28T18:04:12Z
origin: Claude Code session in this repository (okf-worker-session); the tracker records okf-zvn.6
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-28T18:04:30Z }
---

# Record

On main at commit 8e30d1a, before anything was written. One structured question, single-select, header "Proj refs"; "(Recommended)" is part of the label as shown.

> okf-zvn.6 (okf-tickets). By the dependency rule of SDR-0015 decision 3, a deliverable handoff may also cite projections of its own instance (refs without `bundle` whose path is /projections/<slug>, canonical or deliverable). The ticket's decision 2 covers only own-base concepts (the work) and parent refs (to respect), so it says nothing about these. What does okf-tickets do with a handoff ref to one of its instance's own projections? I'll keep your answer as a fragment of this session, cited by the decision as a second source; that fragment is one file beyond the ticket's list.

- "Context, no ticket (Recommended)": "Treated like a parent ref: named in the tickets as material to read, never a ticket of its own, and the skill does not open it to find more concepts. A projection is derived from the base, which the handoff can cite directly, and the work stays exactly the handoff's own-base refs."
- "Follow its refs": "The skill reads the cited projection's projection.yaml and adds its own-base refs to the work, one level deep. More complete when a handoff cites a canonical summary instead of the concepts. The work is no longer what the handoff names, and a deliverable may cite a deliverable, so the depth needs a rule."
- "Ignore them": "The skill leaves such refs out of the proposal altogether, saying so in the proposal. Simplest, but a ticket loses material the handoff pointed to."

The owner's answer: "Context, no ticket (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| A handoff ref to a projection of its own instance is context named in the tickets, never a ticket, and is not opened | — | added | [ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md) |
