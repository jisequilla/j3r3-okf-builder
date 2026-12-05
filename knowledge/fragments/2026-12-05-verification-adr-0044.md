---
type: Knowledge Fragment
title: 2026-12-05 · Verification of ADR-0044 in a structured question
description: The structured question that asked the owner to verify ADR-0044, on how a fragment's bundle is chosen when open operational instances exist (tracker item okf-rn6), and the owner's answer confirming it at the version named.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-05T22:45:03Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "3e676dec2a05975202646c2a064ed01b5ee0036c" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-05T22:45:03Z }
---

# Record

On main at commit 3e676de, the change not yet committed. One structured question, with the options "Yes, verified" (described as: "Record your verification at this version, keep the answer as a fragment, add the log.md entry; the ADR becomes status: stable.") and "No, change it" (described as: "It stays unverified. Say in the notes what to change; I rewrite it and ask again."), asked in the same dialog as a question on how the change reaches main, answered "One branch, one PR".

> Do you verify ADR-0044 (knowledge/base/decisions/architecture/ADR-0044-fragment-destination.md) at generated.at 2026-12-05T22:41:43Z, distilled from your four answers in the router session (okf-rn6)? The preview gives the decision; the full text is in the file.

The preview gave: the decision accepted, its sources the fragment of the owner's answers, kept in Spanish as asked, and SDR-0024, with SDR-0023 listed only as superseded; the six points (the destination settled before writing when the bundle declares kinds and holds an open instance, else unchanged; from the record, by an instance's id or title and said before writing, else by asking with the domain bundle and each open instance as the choices; a record about both one fragment in the instance, its lasting part reaching the domain bundle at closing by SDR-0024 decision 7's promote, never written twice; `okf-distill` distilling into the bundle that holds the fragment and listing the pending ones by bundle; a closed instance never a destination, the record going to the domain bundle and possibly linking it, SDR-0024 decision 9; `okf-capture` following the same rule, from the tracker record's acceptance criteria of 2026-11-13); the worked example on `examples/knowledge` row by row; the six rejected options as alternatives; and the consequences (the skills and the agent changing in okf-84w, the standard and lint unchanged, `okf_close.py`'s `PENDING_FRAGMENT` already fitting, nested instances and defining domains not decided).

The owner's answer: "Yes, verified".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| ADR-0044, how a fragment's bundle is chosen | — | verified | [ADR-0044](/base/decisions/architecture/ADR-0044-fragment-destination.md) |
