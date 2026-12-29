---
type: Architecture Decision
title: "ADR-0046: A new skill, okf-tickets, proposes an epic and its tickets from a delivery's handoff, creates them in the team's tracker only after a person approves, and keeps the approved proposal as a fragment of the delivery"
description: A new skill, okf-tickets, reads one deliverable projection of an operational instance, proposes one epic and its tickets from the concepts it cites from the instance's own base, with its parent refs and its own projections named as what to respect and read, an open question it cites as a ticket the others depend on, creates them through the session's tracker tool only after a person approves, keeps a link, a log entry and a fragment of the approved proposal, never syncs states, proposes only the difference for a later version, and ships as okf-live does.
tags: [adr, skills, tracker, projections]
status: stable
adr_id: ADR-0046
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-28T18:05:33Z }
verified: [{ by: human:jisequilla, at: 2026-12-28T18:06:13Z }]
sources:
  - { id: fragment, resource: /fragments/2026-12-28-ticket-proposal-answers.md, title: "2026-12-28 · Tickets proposed from a handoff, the owner's answers" }
  - { id: projections, resource: /fragments/2026-12-28-handoff-projection-refs-answer.md, title: "2026-12-28 · Handoff refs to the instance's own projections, the owner's answer" }
  - { id: handoff, resource: /fragments/2026-11-10-handoff-as-delivery-bundle.md, title: "2026-11-10 · A delivery is an operational bundle, its handoff a deliverable projection, and tickets are proposed from it like a distillation" }
  - { id: sdr-0031, resource: /base/decisions/standard/SDR-0031-projection-parent-refs.md }
  - { id: sdr-0023, resource: /base/decisions/standard/SDR-0023-domain-and-operational-bundles.md }
  - { id: sdr-0024, resource: /base/decisions/standard/SDR-0024-closing-operational-bundles.md }
  - { id: adr-0017, resource: /base/decisions/architecture/ADR-0017-agent-skills-per-platform.md }
---

# Context

A delivery is an operational instance whose handoff is a deliverable projection: it holds the specs in its `base/`, and the handoff cites them and, with a `bundle` key, the domain's decisions it must respect ([SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md))[^handoff][^sdr-0031]. The tracker sits beside the knowledge: the knowledge holds what and why, the tracker who does what and its status, and the base never copies a ticket[^handoff]. Today the implementer reads the handoff and types the tickets by hand. `okf-distill` lists action items "To the tracker" and calls no tracker. On 2026-11-10 the owner asked that tickets be "proposed and approved, like distillation"[^handoff].

**Worked example** (an illustration on the shape of the example bundle, not something that happened).

- Before: req-0001 has a handoff, version 1, citing three concepts of its own base (two specs and one open question that one spec links) and, with `bundle: ../..`, the domain's ADR-0001. The implementer reads the handoff and types an epic and tickets by hand. One ticket forgets the open question, and nothing in the delivery says which epic is its work.
- After: `okf-tickets` proposes an epic "req-0001: Refund status webhook" and two tickets, one per spec, each citing its concept's path and "handoff v1" and naming ADR-0001 to respect. A third ticket is for the open question, and the linking spec's ticket depends on it. The person approves; the session creates four items and reports their ids. `project.md` links the epic, `log.md` has one entry, and a fragment holds the proposal as approved. When version 2 adds a spec, a second run proposes one new ticket and lists none to change.

# Decision

1. **A new skill, `okf-tickets`, proposes tracker work from a delivery's handoff** and creates nothing before a person approves, as `okf-distill` does with a change set[^fragment].
2. **Its input is one deliverable projection of an operational instance, the handoff,** at a version the person names, the latest by default. The concepts it cites from the instance's own base (refs without `bundle`) are the work. Its parent refs (refs with `bundle`, SDR-0031) are what the work must respect, and they never become tickets[^fragment]. Its refs to the instance's own projections are material the tickets name to read: never a ticket, and not opened to find more concepts[^projections]. No type is assumed: okf-builder ships no Requirement or Acceptance Criterion type, and the Domain Profile does not change[^fragment].
3. **The proposal is one epic for the delivery and its children with their dependencies.** The skill groups the cited concepts into tickets. Each ticket cites the bundle path of every concept it covers and the handoff's version, and names the parent concepts to respect by path. Links point from the tracker to the knowledge[^fragment].
4. **An Open Question of the instance that the handoff cites, with `question_status: open`, is a ticket of its own**, marked as needing a person's answer, and the tickets of the concepts that link that question depend on it. Its answer is captured with `okf-fragment` in the instance, as today[^fragment].
5. **After the person approves, the session creates the epic, the children and the dependencies in the team's tracker** with whatever tool it has, and reports each id. The skill names no tracker (AGENTS.md rule 5). Where the session has no tracker tool, it hands the person the approved list to file. A person may approve part of the proposal[^fragment].
6. **The instance keeps three things.** `project.md` links the epic. `log.md` gets one entry naming the handoff version and who approved. One fragment holds the proposal as approved: each ticket's title and what it cites, the epic's id or link, and the ids the tracker returned. The fragment records an approval at one moment: nothing updates it afterwards, and the base never copies a ticket[^fragment].
7. **States are never synced.** The skill never closes, reopens or unblocks a ticket. A delivery closes by distilling ([SDR-0023](/base/decisions/standard/SDR-0023-domain-and-operational-bundles.md) decision 7, [SDR-0024](/base/decisions/standard/SDR-0024-closing-operational-bundles.md)), not because its tickets are done[^sdr-0023][^fragment].
8. **Run again after a later version of the handoff, it proposes only the difference.** It reads the fragment of the earlier approved proposal. It proposes new tickets for the concepts the version adds, and lists the existing tickets whose cited concept changed or left the handoff, for the person to update or close in the tracker. After approval it creates only the new ones and writes a new fragment[^fragment].
9. **`okf-tickets` joins the Claude plugin, the Claude agent's skills, the Copilot pack and the Microsoft 365 packages, and is not one of the Microsoft 365 agent's 8.** [ADR-0017](/base/decisions/architecture/ADR-0017-agent-skills-per-platform.md) decisions 3 and 5 allow it, so ADR-0017 is not superseded[^adr-0017][^fragment].
10. **Out of scope**: a tracker adapter or an import format; requirement and acceptance-criterion types; reading the tracker's states; proposing from anything other than a deliverable projection of an operational instance.

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| A mark in the Domain Profile for the types that are ticketed work | Precise and checkable by lint; works without a handoff | A new profile key, a new SDR and a layer of code | The handoff's own-base refs are the work |
| Built-in Requirement and Acceptance Criterion types | One model for every bundle; criteria map to acceptance text exactly | Moves the delivery method into okf-builder, the largest change | Same reason |
| The approved list only, as `okf-distill` does | Nothing new to trust | Each ticket retyped; dependencies easy to lose | The session creates them, naming no tracker |
| An import file in the delivery | Reproducible and reviewable in git | A copy of the tickets in `knowledge/`; one importer per tracker | Same reason |
| A link and a log entry only | No ticket text in `knowledge/` | No record of what was approved, so a later run cannot propose the difference | A fragment of the approved proposal as well |
| Nothing in the bundle | Nothing goes stale | From the delivery nobody can find its epic | Same reason |
| A mode of `okf-projection` | One skill text changes; a small layer | Harder to find than a skill with its own name | A new skill, as for `okf-live` |
| A mode of `okf-distill` | No new skill | Ties proposals to a fragment when the source is a handoff; okf-distill is already long | Same reason |
| The name `okf-handoff` | Reads naturally next to `okf-projection` | Suggests it writes the handoff | `okf-tickets` says what comes out |
| The name `okf-plan` | Short | The vaguest, and "plan" means other things in agent tools | Same reason |
| Open questions mentioned in the epic, blocking nothing | Simplest | The tracker shows work as ready that cannot be finished | Each open question cited blocks |
| Blockers left out of the first version | The smallest layer | The blocking-decision part stays unbuilt | Same reason |
| Propose everything again on each version | Nothing to compare | The same triage each time; duplicates easy to create | Only what changed |
| One run per delivery | Simplest and safest | A handoff that changes gets no help | Same reason |
| Claude and Copilot only | Less export work | The Microsoft 365 packages would lack one skill the others have, a first | As `okf-live` |
| A place among the Microsoft 365 agent's 8 | The agent proposes tickets | One current skill leaves; nothing shows deliveries run from Microsoft 365 | Same reason |
| Follow the refs of a cited own projection, one level deep | More complete when a handoff cites a summary | The work is no longer what the handoff names; the depth needs a rule | Context, no ticket |
| Ignore refs to own projections | Simplest | A ticket loses material the handoff pointed to | Same reason |

# Consequences

- Positive: an epic and its tickets come from what the handoff cites, approved once; an open question blocks the work it holds up; a later version of the handoff proposes only the difference.
- Negative / accepted debt: a thirteenth skill and the layer that names it (the Claude agent's list, both exporters, the READMEs, the checks), as pull request #176 did for `okf-live`. The fragment of decision 6 is a copy of ticket titles that goes stale when a ticket is edited in the tracker, accepted so that a later run can propose only the difference.
- The standard and lint do not change: a bundle that passed lint keeps passing, and the code is a `feat:` with no `!`.
- Follow-up actions: tracker item okf-jel builds the skill and its layer; kdd-knowledge is informed after the merge; tracker item okf-zvn.2 brings the knowledge concepts that describe what was built in line.

# Related

* [SDR-0031: A projection ref in an operational instance may name a concept in the base of a bundle up its parent chain, with a bundle key](/base/decisions/standard/SDR-0031-projection-parent-refs.md)
* [SDR-0023: A domain bundle defines its operational kinds in base and holds their instances as bundles next to its layers, each naming its parent](/base/decisions/standard/SDR-0023-domain-and-operational-bundles.md)
* [SDR-0024: A domain bundle defines its operational kinds and holds their instances next to its layers; a closing instance distills into its parent, which keeps the closing fragment, through okf_close.py](/base/decisions/standard/SDR-0024-closing-operational-bundles.md)
* [ADR-0017: The Claude agent preloads every skill it needs; the Microsoft 365 agent takes a configured subset](/base/decisions/architecture/ADR-0017-agent-skills-per-platform.md)
* [ADR-0043: A new skill, okf-live](/base/decisions/architecture/ADR-0043-live-capture.md)
* [okf-builder plugin](/base/systems/plugin-okf-builder.md)

[^fragment]: 2026-12-28 · Tickets proposed from a handoff, the owner's answers, Q1 to Q8.
[^projections]: 2026-12-28 · Handoff refs to the instance's own projections, the owner's answer.
[^handoff]: 2026-11-10 · A delivery is an operational bundle, its handoff a deliverable projection, and tickets are proposed from it like a distillation, the discussion.
[^sdr-0031]: SDR-0031, decisions 1 and 2.
[^sdr-0023]: SDR-0023, decision 7.
[^adr-0017]: ADR-0017, decisions 3 and 5.
