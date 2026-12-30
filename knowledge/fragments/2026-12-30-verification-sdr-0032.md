---
type: Knowledge Fragment
title: 2026-12-30 · Verification of SDR-0032 in a structured question
description: The structured question that asked the owner to verify SDR-0032, the PROJ_REF_DRAFT warning, the template key and an empty versions list before delivery (tracker item okf-3u5.1), and the owner's answer, which confirms it at its version.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-30T17:06:10Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "36d5419c5d8d79b0cc954e8de17f9ed41e965382" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T17:06:10Z }
---

# Record

On main at commit 36d5419, the change not yet committed. One structured question, single-select, with the options "Yes, verified" (described as: "Adds verified by human:jisequilla at the time of this answer, sets status: stable, and records this question and answer as a verification fragment (SDR-0022).") and "Needs a change" (described as: "Say what to change; I edit the decision, take a new generated.at and ask again.").

1. Header "SDR-0032", answered by 2026-12-30T17:06:10Z:

   > Verify SDR-0032 (knowledge/base/decisions/standard/SDR-0032-projection-draft-refs-template-empty-versions.md) at generated.at 2026-12-30T17:02:19Z (okf-3u5.1)? Each decision carries a worked example. (1) PROJ_REF_DRAFT is a warning, one for each ref whose concept has an explicit status: draft; the exit code changes only with --strict. (2) It applies to deliverable and canonical projections, never transient. (3) No warning for a concept with no status (counts as stable), a deprecated one, a ref to another projection, or any ref of a frozen projection. (4) A ref to a directory warns once per draft concept in it. (5) A parent ref (SDR-0031) warns while the instance is open, not once it is closed; own-base refs still warn. (6) content.md never silences it. (7) template is an optional free-text key; only template: handoff has a meaning; a value that is not text is PROJ_BAD_VALUE, as render already is (your answer just now). (8) On a deliverable projection, versions must be present; versions: [] is valid before the first delivery and --record-hashes runs on it; a missing key is still PROJ_MISSING_KEY. (9) onboarding-brief stays and warns twice; a new small example shows one draft and one stable ref. (10) Not breaking under DEC-0005 decision 3. It supersedes neither SDR-0015 nor SDR-0031; it adds to SDR-0015 decision 2 and OKF standard §2.1. It cites the handoff for decisions 1 to 6 and a new fragment of your six answers. The code is okf-3u5.4. Is it right?

   The owner's answer: "Yes, verified".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| SDR-0032 at 2026-12-30T17:02:19Z | — | verified | [SDR-0032](/base/decisions/standard/SDR-0032-projection-draft-refs-template-empty-versions.md) |
