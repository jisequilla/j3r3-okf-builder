---
type: Knowledge Fragment
title: 2026-12-30 · The decision port, the owner's answers
description: The structured questions of 2026-12-30 in the router and worker sessions on what lint does with a decision_mode value other than ask or return, whether lint checks a decision fragment's body, which skills carry the decision port's steps, and whether declaring decision_mode in the built-in Domain Profile is breaking (tracker item okf-3u5.2), with the options offered and the owner's answers, distilled into SDR-0034.
tags: [fragment, decision, fragments]
status: draft
occurred_at: 2026-12-30
origin: Claude Code sessions in this repository (okf-router-session and okf-worker-session); the tracker records okf-3u5.2
participants: [human:jisequilla, okf-builder/claude-fable-5-2, okf-builder/claude-opus-5-5]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T22:15:44Z }
---

# Record

Q1 to Q3 were asked by the router in the router session; their text is copied from the description of tracker item okf-3u5.2. Q4 was asked by the worker in the worker session and is copied from that session. All are single-select. "(Recommended)" is part of the label as shown.

The request behind them is kdd-knowledge's handoff of its delivery 1, version 2, which asks okf-builder for a decision port (its REQ-003 and AC-008 to AC-011). Before the questions the router stated to the owner, who did not object, that the contract is a section of the plugin's standard and that the two channels name themselves in `origin` by plain convention.

Q1 (2026-12-30).
Question: "decision_mode becomes an optional field of a Knowledge Fragment with two values, ask and return. What does lint do with another value, such as 'decision_mode: pending'?"

Options: "Warning (Recommended)", "Error".

Answer: "Warning (Recommended)".

Q2 (2026-12-30).
Question: "A decision fragment's body always holds the question, the options and the literal answer. Should lint check that structure when a fragment has decision_mode?"

Options: "Template and test only (Recommended)", "Lint warns on a missing heading".

Answer: "Template and test only (Recommended)".

Q3 (2026-12-30).
Question: "Three documented steps are needed: recording a decision through a structured question, building a page of pending decisions and turning its answers into fragments, and holding work in a tracker until the answer's fragment exists. Which skills carry them?"

Options: "okf-fragment and okf-tickets (Recommended)", "A new skill for decisions", "All in okf-fragment".

Answer: "okf-fragment and okf-tickets (Recommended)".

Q4 (2026-12-30). Header "Breaking?".
Question: "okf-3u5.2's decision 13 says that declaring decision_mode in the built-in Domain Profile is not breaking (DEC-0005 decision 3: an optional key and a new warning). The code shows one case the ticket leaves open. A bundle whose base/profile.md has a local type that extends Knowledge Fragment and declares its own decision_mode field would get PROFILE_REDEFINED, an error, once the built-in profile declares the key (okf_profile.py:746). DEC-0005 also lists 'a changed built-in Domain Profile' as an example of a breaking change. The precedent, SDR-0021, added material and repository to the built-in profile with no '!'. What should decision 13 say?"

- "Not breaking, name the case (Recommended)": "Decision 13 stays 'not breaking', because no bundle known to pass lint declares decision_mode itself (kdd-knowledge got PROFILE_UNKNOWN_KEY, so it doesn't). It names the one case that would fail and how to fix it: remove the field from the local type. The code ticket okf-3u5.6 ships as feat: with no '!', as SDR-0021 did."
- "Breaking: feat! for okf-3u5.6": "Decision 13 says the change is breaking under DEC-0005 decision 3. okf-3u5.6 ships as feat! with a BREAKING CHANGE footer telling a bundle to remove its own decision_mode field."

Answer: "Not breaking, name the case (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Stated and not objected: the contract is a section of the standard; the channels name themselves in `origin` by convention | — | applied | [SDR-0034](/base/decisions/standard/SDR-0034-decision-port.md) |
| Q1: another `decision_mode` value is a warning | — | applied | [SDR-0034](/base/decisions/standard/SDR-0034-decision-port.md) |
| Q2: the body's three parts are carried by the template and a test only | — | applied | [SDR-0034](/base/decisions/standard/SDR-0034-decision-port.md) |
| Q3: okf-fragment and okf-tickets carry the steps | — | applied | [SDR-0034](/base/decisions/standard/SDR-0034-decision-port.md) |
| Q4: not breaking, and the one failing case is named | — | applied | [SDR-0034](/base/decisions/standard/SDR-0034-decision-port.md) |
