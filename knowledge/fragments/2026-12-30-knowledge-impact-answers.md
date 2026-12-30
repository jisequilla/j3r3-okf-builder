---
type: Knowledge Fragment
title: 2026-12-30 · Knowledge impact levels 0, 1 and 2, the owner's answers
description: The structured questions of 2026-12-30 in the router and worker sessions on how knowledge impact levels sit next to the kinds of change, whether okf-builder's pull requests state them, which skill proposes them, whether one scale serves every project, where the definition lives and how a change to the standard's text is levelled (tracker item okf-3u5.3), with the options offered and the owner's answers, distilled into SDR-0033 and DEC-0007.
tags: [fragment, decision, review, process]
status: draft
occurred_at: 2026-12-30
origin: Claude Code sessions in this repository (okf-router-session and okf-worker-session); the tracker records okf-3u5.3
participants: [human:jisequilla, okf-builder/claude-fable-5-2, okf-builder/claude-opus-5-5]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T17:14:00Z }
---

# Record

Q1 to Q7 were asked by the router in the router session; their text is copied from the description of tracker item okf-3u5.3. Q8 was asked by the worker in the worker session and is copied from that session. All are single-select. "(Recommended)" is part of the label as shown.

The request behind them is kdd-knowledge's handoff of its delivery 1, version 1, which asks okf-builder to help classify a change by its impact on knowledge (its REQ-004 and AC-012). Between Q3 and Q4 the owner had the router compare that request with what the anvil and gascity sessions use; what those sessions said is not recorded here.

Q1 (2026-12-30).
Question: "How do impact levels sit next to our kinds a, b and c (DEC-0006)?"

Options: "Two separate things, both stated (Recommended)", "Levels replace kinds", "Level only as a label".

Answer: "Two separate things, both stated (Recommended)".

Q2 (2026-12-30).
Question: "kdd-knowledge's criterion leaves it to us whether okf-builder's own pull requests must state an impact level (0, 1 or 2, with the reason and who confirmed it). Which do we adopt?"

Options: "Every pull request (Recommended)", "Only those touching knowledge/", "Not required here".

Answer, in the owner's words: "let´s take a step back and discuss the impact with the anvil session and gascity since we already have a definition for this, to see if it is the same we want to adopt everywhere".

Q3 (2026-12-30).
Question: "Which skill proposes the level? It reads the change and the concepts it touches, proposes 0, 1 or 2 with its reason, and never decides alone."

Options: "A step of okf-review (Recommended)", "A new small skill", "A step of okf-distill".

Answer, in the owner's words: "dependes we need to see if this definition should come from this repo or from every build we do with our methododolgy let´s discuss with anvil".

Q4 (2026-12-30, after the comparison).
Question: "anvil measures the risk of a change (low, medium, high: who may merge); kdd-knowledge asks us for the impact on knowledge (0, 1, 2: what the change does to recorded rules). gascity has neither. Do we adopt one scale everywhere, or two?"

Options: "Two measures, two names (Recommended)", "One merged scale", "Only knowledge impact for now".

Answer: "Two measures, two names (Recommended)".

Q5 (2026-12-30).
Question: "Where should the definition of knowledge impact (levels 0, 1, 2) live, so that okf-builder, anvil, gascity and kdd-knowledge can all use the same one?"

Options: "In okf-builder, cited by version (Recommended)", "In a shared methodology, outside any repo", "In each project".

Answer: "In okf-builder, cited by version (Recommended)".

Q6 (2026-12-30).
Question: "Knowledge impact (0, 1, 2) will be defined in okf-builder. Must okf-builder's own pull requests state it, with the reason and who confirmed?"

Options: "Every pull request (Recommended)", "Only those touching knowledge/", "Not required here".

Answer: "Every pull request (Recommended)".

Q7 (2026-12-30).
Question: "Which okf-builder skill proposes the knowledge impact of a change? It reads the change and the concepts it touches, gives 0, 1 or 2 with its reason, and a person confirms."

Options: "A mode of okf-review (Recommended)", "A new small skill".

Answer: "A mode of okf-review (Recommended)".

Q8 (2026-12-30). Header "Std text".
Question: "okf-3u5.3 adds SDR-0033, defining knowledge impact 0, 1 or 2 by what a change does to the bundle's concepts, and DEC-0007, saying every okf-builder PR states its level. The router flags one reading for you. OKF-STANDARD.md and the skills' text are not bundle concepts, so a PR that changes them to build an already-recorded decision would be level 1. A PR that makes the standard state a rule no decision records is already caught by AGENTS.md rule 1 (write the decision first), before any level is given. Should the decision say so?"

- "Say it in DEC-0007 (Recommended)": "DEC-0007 adds one decision: changing OKF-STANDARD.md or a skill's text to build a recorded decision is level 1, and a rule no decision records is stopped by AGENTS.md rule 1. Example: okf-3u5.4 changing §2.1 to build SDR-0032 is level 1."
- "Leave it out": "Neither record speaks of the standard's text; the confirming person decides case by case."
- "Standard text is level 2": "Treat OKF-STANDARD.md like a decision: any change to what it states is level 2, even when it builds a recorded decision."

Answer: "Say it in DEC-0007 (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Q1: kinds and levels are two separate things, both stated | — | applied | [DEC-0007](/base/decisions/DEC-0007-pull-requests-state-knowledge-impact.md) |
| Q2 and Q3, first answers: the decision waits on a comparison with the anvil and gascity sessions | — | applied | [SDR-0033](/base/decisions/standard/SDR-0033-knowledge-impact-levels.md) |
| Q4: knowledge impact and change risk are two measures with two names | — | applied | [SDR-0033](/base/decisions/standard/SDR-0033-knowledge-impact-levels.md) |
| Q5: the definition lives in okf-builder and is cited by version | — | applied | [SDR-0033](/base/decisions/standard/SDR-0033-knowledge-impact-levels.md) |
| Q6: every okf-builder pull request states its knowledge impact | — | applied | [DEC-0007](/base/decisions/DEC-0007-pull-requests-state-knowledge-impact.md) |
| Q7: the proposing skill is a mode of okf-review | — | applied | [SDR-0033](/base/decisions/standard/SDR-0033-knowledge-impact-levels.md) |
| Q8: a change to the standard's or a skill's text that builds a recorded decision is level 1 | — | applied | [DEC-0007](/base/decisions/DEC-0007-pull-requests-state-knowledge-impact.md) |
