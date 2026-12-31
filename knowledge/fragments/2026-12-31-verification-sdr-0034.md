---
type: Knowledge Fragment
title: 2026-12-31 · Verification of SDR-0034 in a structured question
description: The structured question that asked the owner to verify SDR-0034, the decision port (tracker item okf-3u5.2), with the two readings the router flagged, and the owner's answer, which confirms it at its version.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-31T07:06:28Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "6eb6cccea3ab27ca6c5ffe827d98736f93260ba4" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-31T07:06:28Z }
---

# Record

On main at commit 6eb6ccc, the change not yet committed. One structured question, single-select, with the options "Yes, verified" (described as: "Adds verified by human:jisequilla at the time of this answer, sets status: stable, and records this question and answer in a verification fragment (SDR-0022). Both flagged readings stand as written.") and "Needs a change" (described as: "Say what to change, including either flagged reading; I edit it, take a new generated.at and ask again.").

Header "SDR-0034", answered by 2026-12-31T07:06:28Z:

> Verify SDR-0034 (knowledge/base/decisions/standard/SDR-0034-decision-port.md) at generated.at 2026-12-30T22:17:06Z (okf-3u5.2)? Each decision has a worked example. (1) One contract for every channel. In: the decision, its mode and its options. Out: one Knowledge Fragment with the question and the person's literal answer. (2) decision_mode is an optional fragment field, ask or return; without it, a fragment is not a decision fragment. (3) The built-in Domain Profile declares it, so PROFILE_UNKNOWN_KEY goes away, and another value is a warning, like occurred_at. (4) The body under # Record is always ## Question, ## Options and ## Answer; in return mode the options are the alternatives considered, or 'None'. (5) When an agent took the decision, the person's accept or correct is the literal answer. (6) One fragment per decision. (7) The channel goes in origin, with no field of its own. (8) The fragment goes in the fragments/ of the delivery it is about. (9) okf-standard publishes a template, a test checks one example per mode, and lint reads only the frontmatter. (10) okf-fragment carries the structured-question and pending-decisions-page channels; the page is a documented step for ask only. (11) okf-tickets carries the tracker step: ask in a ticket, block the dependent work, close the ticket when the fragment exists. (12) The contract is a section of OKF-STANDARD. (13) It is not breaking; the one failing case, a local type that declares its own decision_mode, is named (your answer just now). The router flags two readings for you. A: the template's headings are in English, and a bundle may write them in its own language, since lint does not read them (decision 9). B: 'structured question' and 'pending-decisions page' are a convention the skill writes, not a closed list (decision 7). The decision cites the kdd-knowledge handoff (REQ-003, AC-008 to AC-011) for 1, 2, 4, 5, 6, 7, 10 and 11, and the new fragment with your four answers. The code is okf-3u5.6. Is it right?

The owner's answer: "Yes, verified".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| SDR-0034 at 2026-12-30T22:17:06Z, with readings A and B as written | — | verified | [SDR-0034](/base/decisions/standard/SDR-0034-decision-port.md) |
