---
type: Architecture Decision
title: "ADR-0043: A new skill, okf-live, follows an event in progress in batches a person confirms, writes one fragment when it ends and hands the live answers to okf-distill"
description: A new skill, okf-live, follows an event in progress one batch per run, names no transcription tool and no cadence, offers no jokes as items, writes nothing in knowledge/ until the event ends, then writes one fragment with the final transcript and stops until the record is confirmed; okf-distill shows each live answer on its item and the person approves the change set once; consent and the repository's visibility are asked at the start and again before writing; okf-live joins the Claude agent's skills and stays out of the Microsoft 365 agent's 8.
tags: [adr, skills, capture, distillation]
status: stable
adr_id: ADR-0043
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-01T19:24:56Z }
verified: [{ by: human:jisequilla, at: 2026-12-01T22:06:45Z }]
sources:
  - { id: fragment, resource: /fragments/2026-12-01-live-capture-answers.md, title: "2026-12-01 · Live capture, the owner's answers" }
  - { id: sdr-0017, resource: /base/decisions/standard/SDR-0017-fragment-capture-field-backfill.md }
  - { id: sdr-0021, resource: /base/decisions/standard/SDR-0021-fragment-material-and-repository.md }
  - { id: adr-0017, resource: /base/decisions/architecture/ADR-0017-agent-skills-per-platform.md }
---

# Context

`okf-fragment` captures an event after it has happened, and `okf-distill` reads the fragment later. Nobody who was there is asked what was meant until the change set, when the event is over. A session that follows an event in progress can state what it understood while the people are still there to correct it.

[SDR-0017](/base/decisions/standard/SDR-0017-fragment-capture-field-backfill.md) decision 3 stays in force: a fragment's record never changes after capture[^sdr-0017]. It is the reason nothing is written while the event is in progress. The two other options offered would have frozen text mid-event, a fragment per batch that may differ from the final transcript, or reopened a record, an open fragment that grows and needs a decision superseding SDR-0017 and changes to lint[^fragment].

**Worked example** (an illustration, not something that happened).

- Before: a long working call is captured after it ends. The fragment is complete. The session that distills it reads that incoming projects are always empty and proposes one adoption model. Nobody who was there is asked until the change set.
- After: during the call a batch says it understood one adoption model, for empty projects. The person answers that there are two, empty projects and existing ones. Nothing is written. When the call ends, one fragment holds the final transcript; once the record is confirmed, the change set shows the item "two adoption models", corrected live at that minute, for the person to approve with the rest.

# Decision

1. **A new skill, `okf-live`, follows an event in progress**[^fragment].
2. **One run is one batch.** A run reads what is new since the previous batch, states what it understood and asks the person which items stand. The skill names no transcription tool and no cadence: how often it runs, and how listening is turned on and off, belong to the session that runs it[^fragment].
3. **Jokes and asides are not offered as items of a batch**[^fragment].
4. **While the event is in progress it writes nothing in `knowledge/`.** The answers are kept in the session[^fragment].
5. **When the event ends it writes one fragment** with the final transcript, by `okf-fragment`'s rules, **and stops there**: the record is confirmed with someone who was there before it is distilled, as `okf-fragment` step 9 and [SDR-0021](/base/decisions/standard/SDR-0021-fragment-material-and-repository.md) decision 6 already ask[^sdr-0021]. The live answers travel with the session until `okf-distill` runs[^fragment].
6. **`okf-distill` then proposes the change set with each live answer shown on its item**, "confirmed live HH:MM" or "corrected live HH:MM". A live answer is evidence, not approval: what is said later can overturn it, and the person approves the whole change set once[^fragment].
7. **What was said but not decided takes the routes `okf-distill` already has**: a decision with `decision_status: proposed`, or an Open Question[^fragment].
8. **Consent is asked twice.** Whether the participants agree to a verbatim record, and whether the repository is public, are asked before the first batch and again just before the fragment is written. Without a yes it does not start, or does not write[^fragment].
9. **`okf-live` joins the Claude agent's skills and is not one of the Microsoft 365 agent's 8.** [ADR-0017](/base/decisions/architecture/ADR-0017-agent-skills-per-platform.md) decisions 3 and 5 already allow both, so ADR-0017 is not superseded[^adr-0017].

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| A fragment per batch | Survives a session that dies; no change to the standard | About 40 files for a two-hour call; text frozen mid-event can differ from the final transcript | One fragment with the final transcript |
| One open fragment that grows (`capture_status: open`) | Survives a session that dies; one file | Supersedes SDR-0017 decision 3 and changes lint | The record stays immutable |
| What was confirmed live is already approved | Faster at the end | An item overturned later in the event can get in | Approval stays once, on the whole change set |
| Ask consent only before the first batch | One question | Someone who joins later, or changes their mind, is not asked | Asked again before writing |
| Ask consent only before writing | Nothing asked at the start | A no loses every confirmed batch | Asked at the start as well |
| A "Live capture" section in `okf-fragment` | No new skill for the exporters | Harder to find | The owner chose a skill of its own |
| The skill brings its cadence, or names a transcription tool | Ready to use today | Ties the skill to a host with a loop, or to a vendor (AGENTS.md rule 5) | One run is one batch |
| `okf-live` takes a place among the Microsoft 365 agent's 8 | The agent can follow an event | One of the current skills leaves | Kept out, as `okf-projection` and `okf-migrate` |
| Distill as soon as the event ends | One step less | The record is distilled before anyone who was there confirms it | It stops until the record is confirmed |
| Decide the "intuition" level first (okf-d69) | One model for what is not decided | This work waits on another decision | The existing routes are enough for now |

# Consequences

- Positive: a misunderstanding is corrected while the people are still there; the record stays immutable, written once from the final transcript; a host with no loop runs the skill by hand, one batch per run.
- Negative / accepted debt: a session that ends mid-event loses the live answers, not the transcript; one more skill for the Claude packages and the exporters' tables.
- The standard and lint do not change: a bundle that passed lint keeps passing, and the code is a `feat:` with no `!`.
- Follow-up actions: tracker item okf-a2y.2, the skill `okf-live`, a paragraph in `okf-distill` for the live answers, the Claude agent's skills list, the READMEs and the exporters' skill tables; then okf-a2y.3, the knowledge concepts describing what was built.

# Related

* [SDR-0017: A fragment's record is immutable](/base/decisions/standard/SDR-0017-fragment-capture-field-backfill.md)
* [SDR-0021: A fragment records its frozen material](/base/decisions/standard/SDR-0021-fragment-material-and-repository.md)
* [ADR-0017: The Claude agent preloads every skill it needs; the Microsoft 365 agent takes a configured subset](/base/decisions/architecture/ADR-0017-agent-skills-per-platform.md)
* [okf-builder plugin](/base/systems/plugin-okf-builder.md)

[^fragment]: 2026-12-01 · Live capture, the owner's answers, Q1 and Q4 to Q11.
[^sdr-0017]: SDR-0017, decision 3.
[^sdr-0021]: SDR-0021, decision 6.
[^adr-0017]: ADR-0017, decisions 3 and 5.
