---
type: Standard Decision
title: "SDR-0032: okf_projection.py warns PROJ_REF_DRAFT for each ref of a deliverable or canonical projection whose concept is in draft, projection.yaml gains an optional template key whose value handoff marks a handoff, and a deliverable projection's versions may be an empty list before its first delivery"
description: A deliverable or canonical projection gets one PROJ_REF_DRAFT warning for each ref whose concept has an explicit status draft, read from projection.yaml and the concepts and never from content.md; template is an optional free-text key of projection.yaml in which only handoff has a meaning; versions [] is valid on a deliverable projection before its first delivery; it adds to SDR-0015 decision 2 and its findings without superseding SDR-0015 or SDR-0031, and it is not breaking.
tags: [decision, standard, projections]
status: stable
decision_id: SDR-0032
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T17:02:19Z }
verified: [{ by: human:jisequilla, at: 2026-12-30T17:06:10Z }]
sources:
  - { id: fragment, resource: /fragments/2026-12-30-projection-draft-refs-answers.md, title: "2026-12-30 · Draft refs, the template key and an empty versions list in projection.yaml, the owner's answers" }
  - { id: handoff, resource: https://github.com/jisequilla/kdd-knowledge/blob/225c19b/knowledge/deliveries/entrega-1/projections/handoff/content.md, title: "kdd-knowledge, delivery 1, version 1: the handoff, REQ-001, AC-001 to AC-003 and AC-007" }
  - { id: standard, resource: standard/OKF-STANDARD.md, title: "OKF standard §2.1: the keys of projection.yaml and the findings of okf_projection.py" }
  - { id: sdr-0015, resource: /base/decisions/standard/SDR-0015-knowledge-projections-drift-by-nature.md }
  - { id: sdr-0031, resource: /base/decisions/standard/SDR-0031-projection-parent-refs.md }
  - { id: dec-0005, resource: /base/decisions/DEC-0005-release-please.md }
---

# Context

A projection cites base concepts in its refs ([SDR-0015](/base/decisions/standard/SDR-0015-knowledge-projections-drift-by-nature.md) decision 2), and nothing tells its reader that a ref names a concept no person has settled yet. kdd-knowledge's handoff of its delivery 1 asks for a warning when a projection cites draft concepts, and for a key that marks a projection as a handoff[^handoff]. A deliverable projection must hold `versions`, "One entry per delivered version" (SDR-0015 decision 2; OKF standard §2.1, the `versions` row)[^standard], and nothing says what it holds before the first delivery: today `versions: []` is PROJ_MISSING_KEY, and `--record-hashes` refuses to run, so a handoff under review cannot be checked (tracker item okf-nf3)[^fragment]. This decision covers the three; the code that applies it is tracker item okf-3u5.4.

**Worked example** (an illustration on the shape of the example bundle).

- Before: `projections/handoff/projection.yaml`, a deliverable composed projection under review, holds `versions: []` and refs to `/base/runbooks/a.md` (`status: draft`) and `/base/decisions/architecture/ADR-0001-x.md` (`status: stable`). The check reports PROJ_MISSING_KEY for `versions` and exits 1, `--record-hashes handoff` refuses to run, and nothing says that a ref is in draft.
- After: the same projection, with `template: handoff`, passes with one warning, PROJ_REF_DRAFT naming `/base/runbooks/a.md`, and exits 0 (1 with `--strict`); `--record-hashes handoff` records its hashes. When it is delivered, `versions` gains its first entry.

# Decision

1. **PROJ_REF_DRAFT is a warning**, one for each ref of a projection whose concept has an explicit `status: draft`. The exit code changes only with `--strict`, as for every warning of the script[^handoff][^standard]. Example: a deliverable projection with refs to `/base/runbooks/a.md` (`status: draft`) and `/base/decisions/architecture/ADR-0001-x.md` (`status: stable`) and no other finding prints one PROJ_REF_DRAFT naming `/base/runbooks/a.md` and exits 0; with `--strict` it exits 1.
2. **It applies to `deliverable` and `canonical` projections, never to `transient` ones**[^handoff]. Example: the same ref warns in a deliverable and in a canonical projection, and not in a transient one.
3. **Only an explicit `status: draft` warns.** A concept with no `status` (it counts as `stable`, OKF standard §3), a `deprecated` one, a ref to another projection, and any ref of a projection with `frozen: true` do not[^handoff][^standard]. Example: one case of each, none with a PROJ_REF_DRAFT.
4. **A ref to a directory warns once for each draft concept in it**[^handoff]. Example: a ref to `/base/runbooks/` holding two draft runbooks and one stable runbook gives two warnings, each naming its concept.
5. **A ref into a parent bundle ([SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md)) warns like any other while the instance is open. Once the instance is closed, its parent refs do not warn**, because the script no longer reads the parent (SDR-0031 decision 6); refs into the instance's own `base/` still do[^sdr-0031]. Example: an open delivery whose handoff cites `{ bundle: ../.., path: /base/usecases/uc-07.md }`, a concept in draft, gets the warning; the same delivery with `state: closed` does not, and a draft concept of its own base still does.
6. **The content never silences it.** The script reads projection.yaml and each ref's `status`, not `content.md`[^handoff]. Example: a handoff that lists its draft ref under "Pending verification" still gets the warning.
7. **`template` is an optional key of projection.yaml, free text.** `template: handoff` marks a handoff, the only value with a meaning today; any other text is left alone, so a team can name its own templates[^fragment]. A value that is not text, a number or a list, is PROJ_BAD_VALUE, as a `render` that is not a string already is in `okf_projection.py`[^fragment]. Example: `template: brief` passes with no finding; `template: 3` is PROJ_BAD_VALUE; a projection without the key is not a handoff.
8. **On a deliverable projection `versions` must be present, and an empty list is valid before the first delivery.** `versions: []` means nothing was delivered yet; a missing key is still PROJ_MISSING_KEY; `--record-hashes` runs on it. The first entry is added when the person delivers, as `okf-projection` already does[^fragment]. This adds to the `versions` row of SDR-0015 decision 2 and of OKF standard §2.1[^sdr-0015][^standard]. Example: a handoff under review has `versions: []`, passes the check and records its hashes; after delivery it holds `{ version: "1", date: …, commit: …, sent_to: … }`.
9. **The example `onboarding-brief` stays as it is** and gets the warning twice: it is canonical and cites two draft runbooks. A new small example projection shows the warning, with one draft ref and one stable ref side by side[^fragment]. Example: on `examples/knowledge`, the check prints two PROJ_REF_DRAFT for `onboarding-brief`, one for the new example, and exits 0.
10. **Not breaking** under DEC-0005 decision 3: a new warning is not breaking, `template` only adds a key, and `versions: []` only accepts what failed before[^dec-0005]. Example: a bundle that passed `okf_projection.py` without `--strict` still passes it.

SDR-0015 and SDR-0031 are not superseded. This decision adds to the keys of projection.yaml (SDR-0015 decision 2) and to the findings of `okf_projection.py` (OKF standard §2.1, the table of codes)[^sdr-0015][^standard].

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| `versions` may be absent before the first delivery | No key to write until there is something to record | A forgotten key and an undelivered projection look the same | An empty list says "not delivered yet" in the file |
| The first `versions` entry is written when the projection is created | The key is never empty | A "delivered version" would stop meaning delivered | Same reason |
| `onboarding-brief` cites no draft concept | The example bundle passes `--strict` on projections | The example would no longer show what a canonical projection citing draft runbooks looks like | The owner asked for a new example and kept `onboarding-brief` as it is |
| `template` is a closed list, an unknown value an error | A typo is caught | Each new template needs a release of the plugin | Free text, only `handoff` known |
| `template` is free text, an unknown value a warning | A typo is seen | A team's own template names warn for good | Same reason |

# Consequences

- Positive: a reader of a handoff or a canonical projection sees which refs are not settled; a handoff is marked in its manifest; a handoff under review can be checked and its hashes recorded before its first delivery.
- Negative / accepted debt: `onboarding-brief` warns twice in the example bundle; a draft concept cited from a closed instance's parent is not reported.
- Follow-up actions: tracker item okf-3u5.4 changes the standard's §2.1 (the `template` and `versions` rows, the PROJ_REF_DRAFT and PROJ_BAD_VALUE codes), `okf_projection.py`, the `okf-projection` skill and the example bundle, as a `feat:` with no `!`; kdd-knowledge is informed after the merge.

# Related

* [SDR-0015: Knowledge projections are declared in a projection.yaml, and their drift is checked according to their nature](/base/decisions/standard/SDR-0015-knowledge-projections-drift-by-nature.md)
* [SDR-0031: A projection ref in an operational instance may name a concept in the base of a bundle up its parent chain, with a bundle key, checked like any ref while the instance is open and for its shape once it is closed](/base/decisions/standard/SDR-0031-projection-parent-refs.md)
* [DEC-0005: Releases are proposed by release-please from squash-merged pull requests with Conventional Commit titles, and a workflow attaches the platform packages](/base/decisions/DEC-0005-release-please.md)

[^fragment]: 2026-12-30 · Draft refs, the template key and an empty versions list in projection.yaml, the owner's answers, Q1 to Q6.
[^handoff]: kdd-knowledge's handoff of delivery 1, version 1, REQ-001, AC-001 to AC-003 (decisions 1 to 6, verified by human:jisequilla in kdd-knowledge) and AC-007 (the template key).
[^standard]: OKF standard §2.1, the `versions` row of the keys of projection.yaml and the table of codes of `okf_projection.py`; §3, `status` absent counts as `stable`.
[^sdr-0015]: SDR-0015, decision 2, the `versions` row.
[^sdr-0031]: SDR-0031, decision 6.
[^dec-0005]: DEC-0005, decision 3, on what a breaking change is.
