---
type: Knowledge Fragment
title: 2026-12-01 · Where an Open Question names its origin, the owner's answer
description: The structured question of 2026-12-01 on the standard's two rules for an Open Question without asked_in, the type table that allows it when sources cites the origin and the lint section that warns QUESTION_NO_FIELD whenever it is missing, with every option offered and the owner's answer, distilled into SDR-0030.
tags: [fragment, standard, lint, questions]
status: draft
occurred_at: 2026-12-01T02:24:14Z
origin: Claude Code session okf-router-session in this repository (session 6f949404), on 2026-12-01; the tracker records okf-j3r (point 3) and okf-oa2
participants: [human:jisequilla, okf-builder/claude-fable-5-2]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "5994b0284ca85d43d2b27d259af648fe477e873b" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-01T02:35:29Z }
---

# Record

Tracker item okf-j3r, point 3, found that the standard gives two rules for an Open Question with no `asked_in`. On main 5994b02:

- The type table of OKF-STANDARD.md (line 306) says `asked_in` is "absent when it arose outside any fragment, whose origin `sources` then cites", and line 480 says the same. okf-capture's SKILL.md (line 26) and the open-question template (line 9) tell the writer to leave `asked_in` out and cite the origin in `sources`.
- The lint section of OKF-STANDARD.md (line 522) and the built-in profile `profiles/knowledge-3.0.md` (lines 101 and 193) make a missing `asked_in` a warning, `QUESTION_NO_FIELD`, with no exception.

The router reproduced it on a 3.0 bundle: an Open Question with `owner`, `question_status` and one `sources` entry, and no `asked_in`, draws `QUESTION_NO_FIELD Open Question has no 'asked_in' (§4)`.

One dialog in the router session, asked 2026-12-01T02:09:55Z, answered 02:24:14Z. It held three questions, each single-select; the first, header "Pointer line" (okf-eb5.12), and the second, header "Dates" (okf-j3r points 1 and 2), are not part of this record. "(Recommended)" is part of the label as shown. The text below is copied from the session's transcript. The owner added no notes.

Q3, header "asked_in":

> okf-j3r point 3 (reproduced): the standard contradicts itself. Its type table says an Open Question's asked_in is absent when the question arose outside any fragment, and sources cites the origin; okf-capture and the template say the same. Its lint section and the built-in profile warn QUESTION_NO_FIELD whenever asked_in is missing. Which rule holds?

- "Absent is fine with a source (Recommended)": "Lint warns QUESTION_NO_FIELD for asked_in only when the question has neither asked_in nor a sources entry. The standard's lint section and the built-in profile follow the type table. Recorded as a short SDR you verify (kind c), then a kind b ticket."
- "asked_in is always required": "Lint stays. The type table, okf-capture and the template change: a question raised outside a fragment is first captured as a fragment, and asked_in names it. Also a short SDR, then a kind b ticket for the texts."
- "Leave the warning, say so": "No rule changes: okf-capture and the template tell the writer the warning is expected for such a question. A small text fix, no decision."

The owner's answer: "Absent is fine with a source (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Q3: an Open Question names its origin by asked_in or by a sources entry, and lint warns only when it has neither | — | added | [SDR-0030](/base/decisions/standard/SDR-0030-open-question-origin.md) |
| Q3: lint, the built-in profile and the standard's lint section follow the decision | action item | tracker item okf-9rj | [SDR-0030](/base/decisions/standard/SDR-0030-open-question-origin.md) |
