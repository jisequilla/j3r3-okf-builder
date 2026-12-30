---
type: Knowledge Fragment
title: 2026-12-30 · Draft refs, the template key and an empty versions list in projection.yaml, the owner's answers
description: The structured questions of 2026-12-30 in the router and worker sessions on how okf_projection.py treats a deliverable projection not yet delivered, the example projection that cites draft runbooks, the template key and a template value that is not text (tracker items okf-3u5.1 and okf-nf3), with the options offered and the owner's answers, distilled into SDR-0032.
tags: [fragment, projections, decision]
status: draft
occurred_at: 2026-12-30
origin: Claude Code sessions in this repository (okf-router-session and okf-worker-session); the tracker records okf-3u5.1 and okf-nf3
participants: [human:jisequilla, okf-builder/claude-fable-5-2, okf-builder/claude-opus-5-5]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T17:00:52Z }
---

# Record

Q1 to Q5 were asked by the router in the router session; their text is copied from the description of tracker item okf-3u5.1. Q6 was asked by the worker in the worker session and is copied from that session. All are single-select. "(Recommended)" is part of the label as shown.

The request behind them is kdd-knowledge's handoff of its delivery 1, version 1, which asks for a warning when a projection cites draft concepts (its REQ-001 and AC-001 to AC-003) and for a key that marks a handoff (its AC-007), and kdd-knowledge's report, filed here as tracker item okf-nf3, that a deliverable projection with `versions: []` fails the check.

Q1 (2026-12-30).
Question: "A deliverable projection that has not been delivered yet (for example a handoff still under review) fails okf_projection.py today because it has no versions entry. What should the rule be?"

Options: "Empty list is valid before delivery (Recommended)", "Key may be absent before delivery", "Keep the script, change the skill".

Answer: "Empty list is valid before delivery (Recommended)".

Q2 (2026-12-30).
Question: "Our example projection onboarding-brief is canonical and cites two runbooks in draft, so PROJ_REF_DRAFT will warn twice on it. What should the example do?"

Options: "Keep it, show the two warnings (Recommended)", "Make it clean".

Answer, in the owner's words: "add a new example for this specific use case".

Q3 (2026-12-30).
Question: "You asked for a new example for the draft-ref warning. The existing onboarding-brief example still cites two draft runbooks, so it will warn twice whatever we add. What happens to onboarding-brief?"

Options: "Leave it, it warns twice too (Recommended)", "Make it clean, new example warns", "New example is a handoff".

Answer: "Leave it, it warns twice too (Recommended)".

Q4 (2026-12-30).
Question: "A handoff is recognised by 'template: handoff' in projection.yaml. What should okf_projection.py do with another value of template, such as 'template: brief'?"

Options: "Accept any text, know only handoff (Recommended)", "Closed list, error on unknown", "Any text, warn on unknown".

Answer: "Accept any text, know only handoff (Recommended)".

Q5 (2026-12-30).
Question: "kdd-knowledge's bug okf-nf3 (a deliverable projection with 'versions: []' fails the check, so a handoff cannot validate before it is delivered) touches the same decision (SDR-0015) as the draft-ref warning and the template key. Where does it go?"

Options: "Into this epic's projection decision (Recommended)", "Its own fix first", "Leave it for later".

Answer: "Into this epic's projection decision (Recommended)".

Q6 (2026-12-30). Header "Template".
Question: "okf-3u5.1 adds a new decision, SDR-0032, on projection.yaml: a warning when a ref names a draft concept, an optional `template` key, and `versions: []` being valid before delivery. Its decision 7 says `template` is free text, and `template: handoff` is the only value with a meaning. The router flags a case your answers didn't cover: a `template` value that is not text, such as `template: 3` or a list. Its reading is that the code ticket makes that PROJ_BAD_VALUE, as for a `render` that is not a string. Should the decision say so?"

- "Say it: PROJ_BAD_VALUE (Recommended)": "Decision 7 adds: a value that is not text is PROJ_BAD_VALUE, as for render. The code ticket okf-3u5.4 then has a written rule to follow."
- "Leave it out": "The decision says nothing on non-text values; the code ticket decides, and the router asks you again then."

Answer: "Say it: PROJ_BAD_VALUE (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Q1: `versions: []` is valid on a deliverable projection before its first delivery | — | applied | [SDR-0032](/base/decisions/standard/SDR-0032-projection-draft-refs-template-empty-versions.md) |
| Q2 and Q3: onboarding-brief stays as it is and warns twice; a new example shows the warning | — | applied | [SDR-0032](/base/decisions/standard/SDR-0032-projection-draft-refs-template-empty-versions.md) |
| Q4: `template` is free text, and only `handoff` has a meaning | — | applied | [SDR-0032](/base/decisions/standard/SDR-0032-projection-draft-refs-template-empty-versions.md) |
| Q5: okf-nf3 is decided with the draft-ref warning and the template key | — | applied | [SDR-0032](/base/decisions/standard/SDR-0032-projection-draft-refs-template-empty-versions.md) |
| Q6: a `template` value that is not text is PROJ_BAD_VALUE | — | applied | [SDR-0032](/base/decisions/standard/SDR-0032-projection-draft-refs-template-empty-versions.md) |
