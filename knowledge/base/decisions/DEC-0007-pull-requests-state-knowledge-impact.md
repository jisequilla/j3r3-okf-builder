---
type: Decision
title: "DEC-0007: Every okf-builder pull request states its knowledge impact, apart from its kind of change, once the okf-review mode ships"
description: From the release that ships okf-review's knowledge impact mode, every pull request of this repository states its level in SDR-0033's line; the kind of change of DEC-0006 and the level are two separate things, both stated; what is settled as kind c is level 2; the owner confirms the level the worker proposes; and a change to the standard's or a skill's text that builds a recorded decision is level 1. It does not supersede DEC-0006.
tags: [adr, process, review]
status: stable
decision_id: DEC-0007
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T17:15:28Z }
verified: [{ by: human:jisequilla, at: 2026-12-30T17:15:54Z }]
sources:
  - { id: fragment, resource: /fragments/2026-12-30-knowledge-impact-answers.md, title: "2026-12-30 · Knowledge impact levels 0, 1 and 2, the owner's answers" }
  - { id: sdr-0033, resource: /base/decisions/standard/SDR-0033-knowledge-impact-levels.md }
  - { id: dec-0006, resource: /base/decisions/DEC-0006-two-sessions-three-kinds-of-change.md }
---

# Context

[SDR-0033](/base/decisions/standard/SDR-0033-knowledge-impact-levels.md) defines knowledge impact for any team that uses the plugin and leaves to each team what it does at each level[^sdr-0033]. This decision is okf-builder's own rule for its pull requests. Its changes are already sorted by kind, a, b or c, which says how each is built and reviewed ([DEC-0006](/base/decisions/DEC-0006-two-sessions-three-kinds-of-change.md) decision 3)[^dec-0006]; the owner chose to state the level beside the kind on every pull request[^fragment].

**Worked example** (pull requests of this repository, as they would have read).

- Before: pull request #210 says it adds test rows to the `harness` step of `just test`; its kind, b, is in its ticket; nothing says it changed no recorded rule.
- After: its description also holds `Knowledge impact: 0. Reason: touches no concept. Confirmed by: human:jisequilla`, and #212, which added SDR-0032, holds `Knowledge impact: 2. Reason: a new Standard Decision. Confirmed by: human:jisequilla`.

# Decision

1. **Every okf-builder pull request states its knowledge impact**, in the line SDR-0033 decision 5 gives, from the release that ships the `okf-review` mode; until then nothing changes[^fragment]. Example lines for past pull requests, as they would have read: #210 (the harness checks) `0`, it touches no concept; #208 (tests in a shipped script) `0`; a pull request that builds a recorded SDR in code `1`; the pull request that adds that SDR `2`.
2. **Kinds and levels are two separate things, both stated.** The kind (a, b or c of DEC-0006) says how a change is built and reviewed; the level says what it does to what is recorded. A ticket keeps its kind; its pull request adds its level[^fragment]. Example: a kind b ticket may be level 0 (a bug fix) or level 1 (it builds a recorded decision).
3. **What is settled as kind c is recorded at level 2**: the pull request that writes the decision carries 2[^fragment]. Example: okf-3u5.1 was settled as kind c and built as kind a; its pull request, #212, carries `Knowledge impact: 2`.
4. **The owner confirms the level**, as the person of SDR-0033 decision 4; the worker proposes it with the skill and writes the line only after the owner's answer in the worker session[^sdr-0033]. Example: the worker asks "Knowledge impact 1, it implements SDR-0032?", the owner answers "1", and only then the line goes into the pull request's description.
5. **A change to `OKF-STANDARD.md` or to a skill's text that builds a recorded decision is level 1.** These files are not bundle concepts. A change that would make them state a rule no decision records is stopped before any level is given by AGENTS.md rule 1, which asks for the decision first[^fragment]. Example: okf-3u5.4 changing §2.1 of the standard to build SDR-0032 is level 1.

DEC-0006 is not superseded: its kinds, its sessions and its reviews stay as they are.

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| Levels replace kinds | One label per change | A level says nothing about how a change is built or reviewed | Two separate things, both stated |
| The level only as a label, not a rule | No new step | Nothing makes it stated, so it is left off | Same reason |
| Only pull requests that touch `knowledge/` state it | Fewer lines to write | A code change that builds a decision is level 1 and would say nothing | Every pull request |
| Not required here | No change to this repository's pull requests | The plugin would define a measure its own repository does not use | Same reason |
| Changes to the standard's text are level 2 | The standard is read like a decision | A change that only builds a recorded decision would count as a new rule | Level 1, with AGENTS.md rule 1 stopping an unrecorded rule |

# Consequences

- Positive: each pull request says in one line whether it changed a recorded rule, beside the kind that says how it was reviewed.
- Negative / accepted debt: one more line per pull request, and one more question to the owner before it is written.
- Follow-up actions: once okf-3u5.7 ships the `okf-review` mode, the runbook [Build a change in layers](/base/runbooks/build-in-layers.md) gains the step of proposing the level and writing the line.

# Related

* [SDR-0033: A change has a knowledge impact of 0, 1 or 2 by what it does to the bundle's concepts, proposed with its reason by a mode of okf-review and confirmed by a person, recorded in the pull request, kept apart from change risk and cited by the plugin's version](/base/decisions/standard/SDR-0033-knowledge-impact-levels.md)
* [DEC-0006: Two sessions maintain this repository, a router that plans and reviews and a worker that builds, and each of three kinds of change has its own review](/base/decisions/DEC-0006-two-sessions-three-kinds-of-change.md)

[^fragment]: 2026-12-30 · Knowledge impact levels 0, 1 and 2, the owner's answers, Q1, Q6 and Q8.
[^sdr-0033]: SDR-0033, decisions 4 and 5.
[^dec-0006]: DEC-0006, decision 3.
