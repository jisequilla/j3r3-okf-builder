---
type: Knowledge Fragment
title: 2026-12-29 · Verification of OKF scripts after okf-zvn.1, in a structured question
description: The structured question that asked the owner to verify the OKF scripts concept after its okf_obsidian.py row was brought in line with what okf-zvn.1 built (tracker item okf-zvn.7), and the owner's answer confirming it at the version named.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-29T13:54:28Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "1b59fa84cd7cf50dc9beeecfe78102edf66a0d10" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-29T13:54:28Z }
---

# Record

On main at commit 1b59fa8, the change not yet committed. One structured question, single-select, with the options "Yes, verified" (described as: "Adds verified by human:jisequilla at the time of this answer, keeps status: stable, and records this question and answer as a verification fragment (SDR-0022).") and "Needs a change" (described as: "Say what to change; I edit the row, take a new generated.at and ask again.").

1. Header "scripts-okf", answered by 2026-12-29T13:54:28Z:

   > Verify OKF scripts (knowledge/base/systems/scripts-okf.md) at generated.at 2026-12-29T13:52:51Z (okf-zvn.7). Its okf_obsidian.py row now says that the views test a value alias's from with each key read through its local names and by the kind of its value: text, number or boolean with ==; a date by its text (== on dates is also true for a datetime of that day); a datetime by its instant, with its offset, whatever the viewer's zone; a list of texts, numbers and booleans with == against a list; a null on each name of the key, true when all are null or absent, so also for a note with none of them (lint asks for the key) and false for a note with the declared key null and a local name with a value (lint matches); a datetime a note writes without offset is read in the viewer's zone. In a to the views read: null as null, a date or datetime through date(), such a list as a list. An alias holding a map, or a list holding a list, a map, a null or a date, is written into no formula and named by its resolved from in one stderr line; exit 0, the 'Rename vault' line last. It cites the new fragment of your three answers and says the expressions were read in Obsidian 1.16.2. Is it right?

   The owner's answer: "Yes, verified".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| OKF scripts at 2026-12-29T13:52:51Z | — | verified | [OKF scripts](/base/systems/scripts-okf.md) |
