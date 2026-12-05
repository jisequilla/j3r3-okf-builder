---
type: Architecture Decision
title: "ADR-0044: A fragment's bundle is settled before it is written, from the record or by asking, when open operational instances exist; a record about both lives in the instance, okf-distill lists the pending fragments by bundle, and a closed instance is never a destination"
description: When the bundle in reach declares operational kinds and holds an open instance, okf-fragment settles the destination before writing, the instance the record names by id or title, else the person's choice among the domain bundle and each open instance; a record about a unit of work and about how such work is done is one fragment in the instance, its lasting part promoted when the instance closes; okf-distill distills a fragment into the bundle that holds it and lists the pending ones by bundle; a closed instance is never a destination; okf-capture follows the same rule; the standard and lint do not change.
tags: [adr, skills, capture, distillation, operational-bundles]
status: stable
adr_id: ADR-0044
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-05T22:41:43Z }
verified: [{ by: human:jisequilla, at: 2026-12-05T22:45:03Z }]
sources:
  - { id: fragment, resource: /fragments/2026-12-05-fragment-destination-answers.md, title: "2026-12-05 · Where a fragment's bundle is chosen, the owner's answers" }
  - { id: sdr-0024, resource: /base/decisions/standard/SDR-0024-closing-operational-bundles.md }
---

# Context

A bundle is a domain bundle or an operational bundle, and an instance of a kind (a request, an incident) is a bundle of its own in its kind's directory next to the domain bundle's layers ([SDR-0024](/base/decisions/standard/SDR-0024-closing-operational-bundles.md) decisions 1 and 3, as first decided in SDR-0023)[^sdr-0024]. A record about one unit of work belongs in that instance; a record about how such work is done belongs in the domain bundle.

Nothing decides this today. `okf-fragment`, `okf-capture` and `okf-distill` each find the bundle in their step 1 as `knowledge/index.md`, searching upwards from the cwd. None reads the kinds the Domain Profile declares, lists the open instances or asks. So the destination follows from where the session runs, and a session at the repository root writes every record to the domain bundle.

**Worked example** (on `examples/knowledge`, the Demo Payments bundle, as on main: req-0001 "Refund status webhook" open, req-0002 "Refund dispute export" closed).

| Record | Today, session at the repository root | By this decision |
|---|---|---|
| 'Kickoff of the refund status webhook' | `/fragments/…` of Demo Payments | `/requests/req-0001/fragments/…`, said before writing: the record names the request by its title |
| 'How we size requests from now on' | `/fragments/…` | the person is asked: Demo Payments, or req-0001; they pick Demo Payments; `/fragments/…` |
| 'req-0001 review; we also agreed every request gets a security check' | `/fragments/…` | one fragment in `/requests/req-0001/fragments/…`; the security-check rule reaches Demo Payments when req-0001 closes, as a promoted concept |
| 'A note about the dispute export of req-0002' (closed) | `/fragments/…` | `/fragments/…` of Demo Payments, linking `/requests/req-0002/`; req-0002 is not offered |
| 'Process the pending fragments', one pending in Demo Payments and one in req-0001 | only the bundle found from the cwd | both listed, each under its bundle; the person picks; each is distilled into the bundle that holds it |

# Decision

1. **The destination is settled before a fragment is written.** When the bundle in reach declares operational kinds and holds at least one open instance, `okf-fragment` settles which bundle the fragment goes to before it writes: the domain bundle or one open instance. With no kinds or no open instance, nothing changes: the bundle found from the cwd[^fragment].
2. **From the record first, else the person.** When the record names the unit of work, by an instance's id or its title, the fragment goes to that instance, and the skill says so before writing. When it names none, the skill asks the person, with the domain bundle and each open instance as the choices[^fragment].
3. **A record about both lives in the instance, and what lasts goes up at closing.** A meeting of a request that also changes how requests are done is one fragment, in the instance. Its lasting part reaches the domain bundle when the instance closes, by the promote outcome of SDR-0024 decision 7. The record is never written twice[^fragment][^sdr-0024].
4. **`okf-distill` distills a fragment into the bundle that holds it, and lists the pending ones by bundle.** Asked for the pending fragments from the domain bundle, it shows those of the domain bundle and of each open instance and asks which to distill[^fragment].
5. **A closed instance is never a destination.** It is frozen (SDR-0024 decision 9). A record about a closed instance goes to the domain bundle and may link the instance[^fragment][^sdr-0024].
6. **`okf-capture` follows the same rule** for a concept written outside a fragment: the destination is settled before writing, from what the person asks or by asking. This point comes from the tracker record's acceptance criteria, written by the owner on 2026-11-13 ("okf-distill and okf-capture follow the same rule"), not from a question of the fragment.

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| Always ask the person ("Pregunta siempre") | Never guesses | Asks even when the record names the request | The record decides when it names the unit of work |
| Where the session runs, but saying so ("Donde corre la sesión, pero lo dice") | No change to the skills' step 1 | A session at the root still writes every record to the domain bundle | The destination is settled, not inherited from the cwd |
| A record about both in the instance, its lasting part promoted at once ("lo duradero sube ya") | The domain bundle learns sooner | A second path up besides the closing of SDR-0024 decision 7 | One path up, at closing |
| A record about both in the domain bundle ("En el dominio") | The lasting part is where it lasts | The instance loses the record of its own work, and the closing reads nothing about it | The record lives in the instance |
| `okf-distill` reads only the current bundle ("Solo el bundle actual") | No change to `okf-distill` | Pending fragments of open instances go unseen from the root | Listed by bundle |
| A closed instance is not offered, and the skill suggests reopening it ("y se avisa de reabrir") | Points to a way back | Reopening is not defined; a closed instance is frozen | The record goes to the domain bundle and links it |

# Consequences

- Positive: a record about a unit of work lands in its instance wherever the session runs; nothing is written twice; the pending fragments of every open instance are seen from the domain bundle.
- Negative / accepted debt: one more question when a record names no unit of work and open instances exist.
- `okf-fragment`, `okf-distill`, `okf-capture` and the knowledge-architect agent change in a later layer (tracker item okf-84w), exercised on the example bundle's Request instances; the standard and lint do not change, so a bundle that passed lint keeps passing.
- `okf_close.py`'s `PENDING_FRAGMENT` blocker already assumes an instance's fragments are captured inside it: a pending fragment of the instance stops its closing.
- Not decided here: an instance nested in another instance (a request inside a release) follows the same rule one level down, untested; defining domains or bounded contexts stays a person's decision.

# Related

* [SDR-0024: A domain bundle defines its operational kinds and holds their instances next to its layers; a closing instance distills into its parent](/base/decisions/standard/SDR-0024-closing-operational-bundles.md)
* [SDR-0023: A domain bundle defines its operational kinds in base and holds their instances as bundles next to its layers](/base/decisions/standard/SDR-0023-domain-and-operational-bundles.md) (superseded by SDR-0024)
* [ADR-0043: A new skill, okf-live](/base/decisions/architecture/ADR-0043-live-capture.md)
* [okf-builder plugin](/base/systems/plugin-okf-builder.md)

[^fragment]: 2026-12-05 · Where a fragment's bundle is chosen, the owner's answers, the questions Destino, Mixto, Pendientes and Cerradas.
[^sdr-0024]: SDR-0024, decisions 1, 3, 7 and 9.
