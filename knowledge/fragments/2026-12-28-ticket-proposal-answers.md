---
type: Knowledge Fragment
title: 2026-12-28 · Tickets proposed from a handoff, the owner's answers
description: The structured questions of 2026-12-28 in the router session on proposing tracker tickets from a delivery's handoff, which concepts become work, what happens after approval, what the delivery keeps, the skill's form and name, open questions as blockers, a later version of the handoff and the Microsoft 365 agent, with every option offered and the owner's answers, distilled into ADR-0046.
tags: [fragment, skills, tracker, projections, distillation]
status: draft
occurred_at: 2026-12-28
origin: Claude Code session okf-router-session in this repository, on 2026-12-28; the tracker records okf-jel and okf-zvn.6
participants: [human:jisequilla, okf-builder/claude-fable-5-2]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-28T18:04:30Z }
---

# Record

The router asked these questions in the router session on 2026-12-28, in two rounds, and copied them into tracker record okf-zvn.6; the text below is copied from it. "(Recommended)" is part of the label as shown.

Q1. "okf-jel (propose tracker tickets from a delivery's handoff, approved by a person). okf-builder ships no Requirement or Acceptance Criterion type; on 2026-11-10 the stance was that the method stays in the bundle that defines it. How should the skill know which concepts of a delivery become ticketed work?"
- The handoff's own-bundle refs (Recommended): The skill reads one deliverable projection of the instance (the handoff). The concepts it cites from the instance's own base are the work; its parent refs (SDR-0031) are what to respect and never become tickets. It proposes one epic for the delivery and children from those concepts, each ticket citing the concept's path and the handoff version. No change to the standard or the Domain Profile, and no type is assumed; the model groups concepts into tickets and you approve, as in a change set.
- A mark in the Domain Profile: The Domain Profile gains a key that marks a type as ticketed work (kdd-knowledge would mark its Requirement type). The skill proposes one ticket per concept of a marked type in the instance's base. Precise and checkable by lint, and it works without a handoff. It changes the standard (a new profile key, a new SDR) and adds a layer of code to the release.
- Built-in Requirement and Acceptance Criterion types: okf-builder's built-in profile gains the two types with fixed fields, and the skill reads them. Every bundle gets the same model and the skill can map criteria to ticket acceptance text exactly. It moves the delivery method into okf-builder, against the 2026-11-10 stance, and is the largest change.

Answer: "The handoff's own-bundle refs (Recommended)".

Q2. "okf-distill today lists action items 'To the tracker' and calls no tracker: the person files them. For okf-jel, what happens after you approve a proposed epic and its children?"
- The session creates them, naming no tracker (Recommended): After approval the skill has the session create the epic, the children and their dependencies in the team's tracker with whatever tool the session has (beads, Jira), and reports each id. The skill text names no tracker (AGENTS.md rule 5). Where the session has no tracker tool, it hands you the approved list to file. Nothing is created before your approval.
- List only, as okf-distill does: The skill stops at the approved list: title, text, links and dependencies per ticket. You or another tool file them. Same rule as 'To the tracker' today and nothing new to trust. You retype or paste each ticket, and the dependencies are easy to lose.
- An import file in the delivery: The approved proposal is written as a transient projection in the instance (for example projections/tickets/), in a neutral format a tracker import can read. Reproducible and reviewable in git. It puts a copy of the tickets into knowledge/, which the 2026-11-10 discussion ruled out ('the knowledge never copies tickets'), and each tracker needs its own importer.

Answer: "The session creates them, naming no tracker (Recommended)".

Q3. "What should the delivery bundle keep once the tickets exist? The 2026-11-10 discussion said links point from tracker to knowledge and the knowledge never copies tickets."
- A link and a log entry (Recommended): The instance's project.md links the epic (one link), and its log.md gets one entry saying tickets were proposed from handoff version N and approved by whom. No ticket text, ids of children or states are written in knowledge/. Ticket states are never synced: the delivery closes by distilling.
- Also a fragment with the approved proposal: As above, plus a fragment in the instance holding the proposal you approved (the list of tickets and what each cites). It records exactly what was approved, as a change set's ledger does. It is a copy of the tickets in knowledge/, which goes stale as soon as a ticket is edited in the tracker.
- Nothing in the bundle: The skill writes nothing under knowledge/: the tracker's epic cites the handoff and that is the only link. Simplest, and the knowledge cannot go stale. From the delivery bundle nobody can find its epic.

Answer: "Also a fragment with the approved proposal".

Q4. "Where should this live in the plugin? okf-live was given a skill of its own on 2026-12-01 rather than a section in okf-fragment."
- A mode of okf-projection (Recommended): okf-projection already owns handoffs (deliverable projections and their versions). It gains a step: after a version of a deliverable projection in an operational instance is recorded, or when you ask, propose tickets from it. One skill text changes; the exporters, the READMEs, the agent's skill list and the counts stay as they are, so the release gets a small layer. It is harder to find than a skill with its own name.
- A new skill: A thirteenth skill (for example okf-tickets) with its own triggers. Easy to find and consistent with the okf-live choice. It adds a layer like pull request #176: the Claude agent's list, both exporters, the READMEs, the checks and the knowledge concepts that count the skills, all before 0.11.0.
- A mode of okf-distill: The 'To the tracker' list of okf-distill grows into this when the fragment distilled belongs to a delivery. No new skill. It ties ticket proposals to distilling a fragment, when the source here is a handoff, not a fragment, and okf-distill's SKILL.md is already 21 KB.

Answer: "A new skill".

Q5. "The new skill for okf-jel needs a name. The others are okf-init, okf-capture, okf-fragment, okf-distill, okf-review, okf-lint, okf-index, okf-ask, okf-migrate, okf-projection, okf-live and okf-standard. Which name?"
- okf-tickets (Recommended): Says what comes out. Triggers such as 'propose tickets from this handoff', 'turn this delivery into tracker work', 'okf tickets'. Neutral about the tracker and about the method that produced the handoff.
- okf-handoff: Names the source rather than the result. It reads naturally next to okf-projection, but a reader may expect it to write the handoff itself, which stays okf-projection's work.
- okf-plan: Names the act: planning the work of a delivery. Short. It is the vaguest of the three, and 'plan' already means other things in agent tools.

Answer: "okf-tickets (Recommended)".

Q6. "The bead says a blocking decision the implementer must ask for becomes a blocked ticket, while its answer is captured as a fragment in the delivery. okf-builder has no 'blocking decision' type; it has Open Questions (base/questions/, question_status: open). How should the skill treat the delivery's open questions?"
- Each open question the handoff cites blocks (Recommended): An Open Question of the instance that the handoff cites, with question_status: open, is proposed as its own ticket marked as needing a person's answer, and the tickets of the concepts that link that question are proposed as depending on it. When answered, the answer is captured with okf-fragment in the delivery, as today. The skill never closes or unblocks a ticket: states are not synced.
- Mention them, block nothing: The proposal lists the instance's open questions in the epic's text, and no ticket or dependency is created for them. Simplest. The tracker then shows work as ready that cannot be finished until someone answers, which is the case the 2026-11-10 discussion wanted the tracker to stop.
- Leave blockers out of the first version: The first version proposes the epic and its children only and says nothing about open questions; blockers get their own bead after a real delivery has used the skill. Smallest decision and layer. The bead's blocking-decision sentence stays unbuilt in 0.11.0.

Answer: "Each open question the handoff cites blocks (Recommended)".

Q7. "A handoff is a deliverable projection with versions. When version 2 is recorded after tickets were created from version 1, what should the skill do when run again?"
- Propose only what changed (Recommended): It reads the fragment of the earlier approved proposal and proposes only the difference: new tickets for concepts the new version adds, and a list of existing tickets whose cited concept changed or left the handoff, for you to update or close yourself in the tracker. It creates only the new ones after approval, and writes a new fragment for this proposal. This is the use the proposal fragment you chose makes possible.
- Propose everything again: Each run proposes the whole epic from the version named and you strike what already exists. Nothing to compare, so the skill is simpler. You redo the same triage on every version, and duplicates are easy to create.
- One run per delivery: The skill refuses a second run for an instance that already has a proposal fragment and tells you to edit the tracker by hand. Simplest and safest. A handoff that changes, which the versions exist for, gets no help.

Answer: "Propose only what changed (Recommended)".

Q8. "okf-live joined the Claude agent's skills and stayed out of the Microsoft 365 agent's 8 (ADR-0043 decision 9); okf-projection ships in the M365 packages but not in the agent. Where does the new skill go?"
- As okf-live (Recommended): In the Claude plugin, the Claude agent's skills, the Copilot pack and the M365 packages; not one of the Microsoft 365 agent's 8. ADR-0017 already allows it, so nothing is superseded and no current skill leaves the M365 agent.
- Claude and Copilot only: Not built for Microsoft 365 at all: creating tickets needs a tracker tool, which a Microsoft 365 Copilot agent is unlikely to have. Smaller export work. The M365 packages would then lack one skill the others have, a first.
- Also in the Microsoft 365 agent: It takes a place among the agent's 8, so one of okf-init, okf-capture, okf-fragment, okf-distill, okf-review, okf-index, okf-lint or okf-ask leaves. Only worth it if deliveries are run from Microsoft 365, which nothing so far shows.

Answer: "As okf-live (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Q1: the work is the concepts the handoff cites from the instance's own base; its parent refs are what to respect | — | added | [ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md) |
| Q2: after approval the session creates the epic, the children and the dependencies, naming no tracker | — | added | [ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md) |
| Q3: the instance keeps a link to the epic, a log entry and a fragment with the approved proposal | — | added | [ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md) |
| Q4: a new skill | — | added | [ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md) |
| Q5: the skill is named okf-tickets | — | added | [ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md) |
| Q6: each open question the handoff cites is a ticket the others it links depend on | — | added | [ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md) |
| Q7: a later run proposes only what changed | — | added | [ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md) |
| Q8: okf-tickets ships as okf-live does, outside the Microsoft 365 agent's 8 | — | added | [ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md) |
| The code: the skill okf-tickets and the layer that names it | action item | tracker item okf-jel | [ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md) |
