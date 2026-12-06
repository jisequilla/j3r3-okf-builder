---
type: Architecture Decision
title: "ADR-0045: Every skill learns the id of the person at the keyboard the same way, an id the bundle already uses that matches git, else git's name in kebab-case, else asked, confirmed once per session and never guessed"
description: okf-init, okf-fragment, okf-capture, okf-distill and okf-review get the human id of the person they work with by one rule; the skill proposes a human id the bundle already uses that equals the part of git's e-mail before the @ or git's name in kebab-case, else git's name in kebab-case, and asks when git gives nothing; the person confirms it once per session; no human id or placeholder is written before that; knowing the id adds no verification; the standard and lint do not change.
tags: [adr, skills, actors, provenance]
status: stable
adr_id: ADR-0045
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-06T07:58:11Z }
verified: [{ by: human:jisequilla, at: 2026-12-06T08:00:23Z }]
sources:
  - { id: fragment, resource: /fragments/2026-12-06-person-id-answers.md, title: "2026-12-06 · Where the id of the person at the keyboard comes from, the owner's answers" }
  - { id: sdr-0022, resource: /base/decisions/standard/SDR-0022-verification-recorded-by-question-or-review-page.md }
---

# Context

The skills write `human:<id>` for the person they work with in several places: `generated.by` when the person supplies a record or dictates a concept (`okf-fragment`, `okf-capture`), "approved by human:<id>" in `okf-distill`'s log entries, who resolved a conflict and who answered an audit (`okf-review`), and the first actor (`okf-init`). Only `okf-init` says where the id comes from: the part of `git config user.email` before the `@`, confirmed. `okf-review` says "ask for it"; the others say nothing. In the router's reviews of pull requests #184 and #186, about twenty runs of `okf-fragment` and `okf-capture` wrote `okf-builder/<model>` for a record the person had supplied, one wrote `human:unknown`, which lint accepted, and `okf-distill`'s log entries named nobody. The `human:` prefix is what raises a concept's trust level (OKF-STANDARD §3.1), so the id must not be guessed and must be the same in every skill.

**Worked example** (an invented person; git identity `user.name` "Ana Ruiz", `user.email` "aruiz@example.com").

| Situation | Today | By this decision |
|---|---|---|
| `okf-fragment`, the person pastes a record; the bundle already holds `human:aruiz` | `generated.by: okf-builder/<model>`, or `human:unknown` | "I will sign this as `human:aruiz`, the id this bundle already uses for you. Right?" → `generated.by: human:aruiz` |
| The same in a new bundle with no `human:` id | as above | proposes `human:ana-ruiz` from git's name; the person confirms or gives another |
| The same in Microsoft 365 Copilot, no git | as above | "What is your id in this bundle?" → the answer is used |
| `okf-distill` later in the same session, the change set approved | log entries name no id | "approved by human:aruiz", with no new question |
| `okf-init` in a new repository | proposes `human:aruiz`, from the e-mail | proposes `human:ana-ruiz`, from the name (no id in the bundle yet); confirmed |
| The person never confirms | — | no `human:` id is written for them |

# Decision

1. **One rule for the person at the keyboard.** Every skill that writes `human:<id>` for the person it is working with gets that id the same way: `okf-init`, `okf-fragment`, `okf-capture`, `okf-distill` and `okf-review`; `okf-live` through `okf-fragment`[^fragment].
2. **Proposed from the bundle first, then from git's name.** The skill proposes an id. First, a `human:<id>` the bundle already uses that matches the person's git identity, that is, equals one of two forms: the part of `git config user.email` before the `@`, or `git config user.name` in kebab-case. If the bundle holds none, it proposes `git config user.name` in kebab-case (lowercase ASCII, spaces to hyphens)[^fragment].
3. **With no git value, the person is asked.** Where git gives nothing (no repository, no configuration, a host with no shell such as Microsoft 365 Copilot), the skill asks the person for their id[^fragment].
4. **Always confirmed, once per session.** The proposed id is confirmed by the person before anything is written with it; the question asked in point 3 is its own confirmation. Once confirmed, the id is kept for the session and every skill run in it uses it without asking again[^fragment].
5. **Never guessed.** Until the person has confirmed it, no `human:` id is written for them, and no placeholder such as `human:unknown`. Who is the actor does not change: the person when they supply or dictate the content, `okf-builder/<model>` when the agent synthesizes it. This follows from the confirmation the owner asked for in every case[^fragment].
6. **The id is not a verification.** Knowing who is at the keyboard adds no `verified`: that still needs that person's recorded answer naming each concept and its version ([SDR-0022](/base/decisions/standard/SDR-0022-verification-recorded-by-question-or-review-page.md))[^sdr-0022].

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| Ask once per session, never read git ("Preguntarlo una vez por sesión") | Works on every host | One more question where git already knows | Git first, asking only when it gives nothing |
| Keep the agent's id ("Dejar el id del agente") | No change | A record the person supplied reads as the agent's, and trust is understated | The person is named |
| The part of the e-mail before the `@` ("Correo, antes de la @"), as `okf-init` does today | Short, stable ids | Opaque in a team that writes names | The owner chose git's name |
| Git's name in kebab-case always ("Nombre en kebab-case siempre; la confirmación corrige") | One form | A bundle that already names the person by another id gets a second one | The bundle's id first |
| Back to the e-mail ("Vuelvo al correo antes de la @") | Matches the ids this repository already uses | Undoes the choice of git's name | The bundle's id first keeps both |
| Only `okf-fragment`, `okf-capture` and `okf-distill` ("Solo fragment, capture y distill") | A smaller change | `okf-review` and `okf-init` keep rules of their own | One rule for every skill |
| Straight to the code ticket ("No, directo al ticket de código") | Faster | A mechanic shared with kdd-knowledge's agent goes unrecorded | Recorded first |

# Consequences

- Positive: a record the person supplies is signed with their id in every skill; one person keeps one id in a bundle; a placeholder never raises nor hides trust.
- Negative / accepted debt: one confirmation per session; in a host with no git, one question.
- `okf-init`'s step changes from the e-mail to this rule, and `okf-fragment`, `okf-capture`, `okf-distill` and `okf-review` gain it, in a later code layer (tracker item okf-tg5). The standard and lint do not change: whether lint should refuse `human:unknown` is not decided here. A bundle already written keeps its ids.
- kdd-knowledge's agent shares the mechanics and is informed after the merge.

# Related

* [SDR-0022: An agent writes a person's verification only from that person's recorded answer, given in a structured question or on a review page private to them, naming each concept and version](/base/decisions/standard/SDR-0022-verification-recorded-by-question-or-review-page.md)
* [ADR-0044: A fragment's bundle is settled before it is written](/base/decisions/architecture/ADR-0044-fragment-destination.md)
* [okf-builder plugin](/base/systems/plugin-okf-builder.md)

[^fragment]: 2026-12-06 · Where the id of the person at the keyboard comes from, the owner's answers: points 1 from "Alcance" and "Dos ids", 2 from "Valor de git" and "Dos ids", 3 to 5 from "Id persona".
[^sdr-0022]: SDR-0022, the verification recorded from the person's answer.
