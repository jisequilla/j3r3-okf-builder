---
type: Standard Decision
title: "SDR-0033: A change has a knowledge impact of 0, 1 or 2 by what it does to the bundle's concepts, proposed with its reason by a mode of okf-review and confirmed by a person, recorded in the pull request, kept apart from change risk and cited by the plugin's version"
description: Knowledge impact is a level given to a change, 0 when it touches no concept, 1 when it applies or edits concepts without changing a rule, 2 when it creates or changes a rule or decision; decisions, policies, requirements and acceptance criteria are level 2 whenever what they say changes; a mode of okf-review proposes the level with its reason and a person confirms it; the pull request records level, reason and confirmer in one line; it is a different measure from change risk; and the definition lives in okf-builder's standard, cited by version.
tags: [decision, standard, review]
status: stable
decision_id: SDR-0033
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T17:15:28Z }
verified: [{ by: human:jisequilla, at: 2026-12-30T17:15:54Z }]
sources:
  - { id: fragment, resource: /fragments/2026-12-30-knowledge-impact-answers.md, title: "2026-12-30 · Knowledge impact levels 0, 1 and 2, the owner's answers" }
  - { id: handoff, resource: https://github.com/jisequilla/kdd-knowledge/blob/225c19b/knowledge/deliveries/entrega-1/projections/handoff/content.md, title: "kdd-knowledge, delivery 1, version 1: the handoff, REQ-004 and AC-012" }
  - { id: sdr-0032, resource: /base/decisions/standard/SDR-0032-projection-draft-refs-template-empty-versions.md }
  - { id: dec-0007, resource: /base/decisions/DEC-0007-pull-requests-state-knowledge-impact.md }
---

# Context

A change to a repository can leave its recorded knowledge as it was, apply it, or change what it says. kdd-knowledge's handoff of its delivery 1 asks okf-builder to help a team classify each change by that impact, defined in okf-builder's own knowledge as a generic part of the plugin[^handoff]. The owner chose to keep this measure apart from the risk of a change, and to define it here, cited by version[^fragment]. Whether okf-builder's own pull requests state it is [DEC-0007](/base/decisions/DEC-0007-pull-requests-state-knowledge-impact.md)[^dec-0007]. The code is tracker item okf-3u5.7.

**Worked example** (pull requests of this repository, levelled after the fact).

- Before: a pull request's description says what it changes; nothing says whether it changed a recorded rule, so a reader of `log.md` or of the release notes cannot tell a new decision from a fixed typo without opening each change.
- After: the pull request that added [SDR-0032](/base/decisions/standard/SDR-0032-projection-draft-refs-template-empty-versions.md) reads `Knowledge impact: 2. Reason: a new Standard Decision. Confirmed by: human:jisequilla`; the one that builds it in `okf_projection.py` reads `Knowledge impact: 1. Reason: implements SDR-0032. Confirmed by: human:jisequilla`; one that only adds tests reads `Knowledge impact: 0. Reason: touches no concept. Confirmed by: human:jisequilla`[^sdr-0032].

# Decision

1. **Knowledge impact is a level, 0, 1 or 2, given to a change by what it does to the bundle's concepts**[^handoff].

   | Level | When | Example |
   |---|---|---|
   | 0 | The change touches no concept; adding only fragments is level 0 | A bug fix that changes no rule; a pull request that only adds a meeting's fragment |
   | 1 | It applies existing concepts, or creates or edits concepts without changing a rule or decision | Code that implements a decision already recorded; clarifying a term's wording |
   | 2 | It creates or changes a rule or decision | A new decision; a changed policy; a use case that now states a different rule |

2. **By type: creating a decision, a policy, a requirement or an acceptance criterion, or changing what one says, is always level 2. Correcting a typo, a link or a path in one is level 1**[^handoff]. Example: a new SDR is level 2; fixing a broken link in that SDR a week later is level 1.
3. **Any other concept is level 2 only when what it states as a rule changes; otherwise level 1**[^handoff]. Example: a runbook that gains a step everyone must now follow is level 2; the same runbook with a command's flag corrected is level 1.
4. **A skill proposes, a person confirms.** The skill reads the change and the concepts it touches and proposes the level with its reason; it never decides alone. The person confirms or corrects it[^handoff]. Example: proposed "1, it implements SDR-0032 and edits no concept's rule"; the person answers "2, the standard's text now states a rule no decision records", and 2 is what is recorded.
5. **The pull request's description records the level, the reason and who confirmed it**, in one line outside any commit override block[^handoff]. Example: `Knowledge impact: 1. Reason: implements SDR-0032. Confirmed by: human:jisequilla`. A pull request without the three is missing its confirmation.
6. **The proposing skill is a mode of `okf-review`**, which already lists what changed since a reference point and records a person's decision on each item[^fragment]. Example: run on a branch against `main`, the mode lists the concepts the branch touches, proposes "0, it touches no concept" for a branch that changes only `build/checks.py`, and writes nothing until the person answers.
7. **Knowledge impact is not change risk.** How much damage a wrong change could do, and who may merge it, is a different measure with its own name, defined where changes are built and merged, not in this standard. The two can disagree[^fragment]. Example: a migration of stored data that applies an existing rule is level 1 and may still be high risk; rewording a small policy is level 2 and easy to undo. A pull request may show both.
8. **The definition lives in okf-builder's standard and is cited by version.** A team that adopts the levels cites the plugin version it uses; what a team does at each level, who approves and what waits, is that team's own rule, not the standard's[^fragment]. Example: a team writes "knowledge impact as defined in okf-builder <version>", naming the release it read, in its contributing rules and decides there that a level 2 change needs two approvals; okf-builder's standard says nothing about approvals.

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| One merged scale for knowledge impact and change risk | One number per change | Whenever the two disagree, one of the answers is lost | Two measures, two names |
| The definition in a shared methodology outside any repository | One place for every project | No such place exists to cite or version | In okf-builder, cited by version |
| The definition in each project | Each team words it its own way | The copies drift apart | Same reason |
| A new small skill proposes the level | Easy to find | One more skill for a reading `okf-review` already does | A mode of `okf-review` |
| A step of `okf-distill` proposes the level | Runs when knowledge changes | A change that touches only code never passes through distill | Same reason |

# Consequences

- Positive: a reader sees from one line whether a change altered recorded rules; teams that use different tools share one definition, cited by version.
- Negative / accepted debt: until the `okf-review` mode ships, the level is proposed by hand; a team's own rules for each level are not checked by any tool.
- Follow-up actions: tracker item okf-3u5.7 adds the mode to `okf-review` and the definition to the standard, as a `feat:` with no `!`; kdd-knowledge is informed after the merge.

# Related

* [DEC-0007: Every okf-builder pull request states its knowledge impact, apart from its kind of change, once the okf-review mode ships](/base/decisions/DEC-0007-pull-requests-state-knowledge-impact.md)
* [SDR-0032: okf_projection.py warns PROJ_REF_DRAFT for each ref of a deliverable or canonical projection whose concept is in draft, projection.yaml gains an optional template key whose value handoff marks a handoff, and a deliverable projection's versions may be an empty list before its first delivery](/base/decisions/standard/SDR-0032-projection-draft-refs-template-empty-versions.md)

[^fragment]: 2026-12-30 · Knowledge impact levels 0, 1 and 2, the owner's answers, Q4, Q5 and Q7.
[^handoff]: kdd-knowledge's handoff of delivery 1, version 1, REQ-004 and AC-012 (decisions 1 to 5, verified by human:jisequilla in kdd-knowledge).
[^sdr-0032]: SDR-0032 and the pull requests that record and build it.
[^dec-0007]: DEC-0007, on okf-builder's own pull requests.
