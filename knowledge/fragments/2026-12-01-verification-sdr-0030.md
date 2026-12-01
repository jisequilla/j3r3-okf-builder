---
type: Knowledge Fragment
title: 2026-12-01 · Verification of SDR-0030 in a structured question
description: The structured question that asked the owner to verify SDR-0030, where an Open Question names its origin and when lint warns for a missing asked_in (tracker item okf-oa2), and the owner's answer, which confirms it at its version.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-01T02:38:09Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "5994b0284ca85d43d2b27d259af648fe477e873b" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-01T02:38:09Z }
---

# Record

On main at commit 5994b02, before any branch or commit. SDR-0030's `generated.at` was 2026-12-01T02:35:29Z when the question was asked and when the answer was applied. One structured question, single-select:

> Do you verify knowledge/base/decisions/standard/SDR-0030-open-question-origin.md at generated.at 2026-12-01T02:35:29Z (okf-oa2)? Its five decision points: (1) An Open Question names where it arose, by asked_in when it arose in a fragment, or by a sources entry when it arose outside any fragment. (2) Lint reports QUESTION_NO_FIELD for asked_in only when the question has neither. (3) The standard's lint section and the built-in profile follow the type table; the type table, okf-capture and the template stay as they are. (4) SDR-0014 is not superseded; its decision 6 stands. (5) The change is not breaking under DEC-0005. Worked example, reproduced on a demo bundle: export-retention.md cites issue 7 in sources and export-deletion.md has no sources; today both warn, and after the change only export-deletion.md does. Rejected alternatives: asked_in always required; leave the warning and say so. Follow-up: okf-9rj.

- "Yes, verified": "I add verified: human:jisequilla at your answer's time, set status: stable, and keep this question and your answer as a fragment."
- "Not yet": "Say what to change in the notes; I change it and ask again with the new generated.at."

The owner's answer: "Yes, verified". No notes.

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| SDR-0030 at its version | — | verified | [SDR-0030](/base/decisions/standard/SDR-0030-open-question-origin.md) |
