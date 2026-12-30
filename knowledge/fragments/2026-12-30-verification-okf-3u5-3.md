---
type: Knowledge Fragment
title: 2026-12-30 · Verification of SDR-0033 and DEC-0007 in structured questions
description: The two structured questions that asked the owner to verify SDR-0033, the knowledge impact levels 0, 1 and 2, and DEC-0007, okf-builder's pull requests stating them (tracker item okf-3u5.3), and the owner's answers, which confirm each at its version.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-30T17:15:54Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "c7d7a3a8331af4bf6a148a8f195d637e50d2d42b" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T17:15:54Z }
---

# Record

On main at commit c7d7a3a, the change not yet committed. Two structured questions in one dialog, each single-select, each with the options "Yes, verified" (described as: "Adds verified by human:jisequilla at the time of this answer, sets status: stable, and records this question and answer in a verification fragment (SDR-0022)." for the first, "... in the same verification fragment (SDR-0022)." for the second) and "Needs a change" (described as: "Say what to change; I edit it, take a new generated.at and ask again.").

1. Header "SDR-0033", answered by 2026-12-30T17:15:54Z:

   > Verify SDR-0033 (knowledge/base/decisions/standard/SDR-0033-knowledge-impact-levels.md) at generated.at 2026-12-30T17:15:28Z (okf-3u5.3)? Each decision carries a worked example. (1) Knowledge impact is a level given to a change by what it does to the bundle's concepts: 0 touches no concept (fragments only is 0); 1 applies existing concepts, or creates or edits concepts without changing a rule; 2 creates or changes a rule or decision. (2) Creating a decision, policy, requirement or acceptance criterion, or changing what one says, is always 2; a typo, link or path fix in one is 1. (3) Any other concept is 2 only when what it states as a rule changes, otherwise 1. (4) A skill proposes the level with its reason; a person confirms or corrects it. (5) The PR description records level, reason and confirmer in one line outside any override block: `Knowledge impact: 1. Reason: implements SDR-0032. Confirmed by: human:jisequilla`. (6) The proposing skill is a mode of okf-review. (7) Knowledge impact is not change risk (damage and who may merge), which is defined where changes are built and merged; the two can disagree, and a PR may show both. (8) The definition lives in okf-builder's standard and is cited by version; what a team does at each level is that team's rule. It cites the handoff (REQ-004, AC-012) for 1 to 5 and the new fragment of your answers for 6 to 8; the code is okf-3u5.7. Is it right?

   The owner's answer: "Yes, verified".

2. Header "DEC-0007", answered by 2026-12-30T17:15:54Z:

   > Verify DEC-0007 (knowledge/base/decisions/DEC-0007-pull-requests-state-knowledge-impact.md) at generated.at 2026-12-30T17:15:28Z (okf-3u5.3)? Each decision carries a worked example. (1) Every okf-builder PR states its knowledge impact in SDR-0033's line, from the release that ships the okf-review mode; until then nothing changes (#210 and #208 would have been 0). (2) The kind (a, b, c of DEC-0006) and the level are separate, both stated; a ticket keeps its kind, and its PR adds its level. (3) What is settled as kind c is level 2 (#212 would carry 2). (4) The owner confirms the level; the worker proposes it with the skill and writes the line only after your answer in the worker session. (5) Your answer just now: a change to OKF-STANDARD.md or a skill's text that builds a recorded decision is level 1, and a rule no decision records is stopped first by AGENTS.md rule 1 (okf-3u5.4 changing §2.1 for SDR-0032 is level 1). It does not supersede DEC-0006. Follow-up: once the mode ships, the Build a change in layers runbook gains the step. Is it right?

   The owner's answer: "Yes, verified".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| SDR-0033 at 2026-12-30T17:15:28Z | — | verified | [SDR-0033](/base/decisions/standard/SDR-0033-knowledge-impact-levels.md) |
| DEC-0007 at 2026-12-30T17:15:28Z | — | verified | [DEC-0007](/base/decisions/DEC-0007-pull-requests-state-knowledge-impact.md) |
