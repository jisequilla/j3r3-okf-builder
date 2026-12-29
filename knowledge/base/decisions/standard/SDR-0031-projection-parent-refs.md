---
type: Standard Decision
title: "SDR-0031: A projection ref in an operational instance may name a concept in the base of a bundle up its parent chain, with a bundle key, checked like any ref while the instance is open and for its shape once it is closed"
description: A projection ref in an operational instance may name a concept under /base/ of its parent or an ancestor with a bundle key, a path relative to the instance's root as parent is; okf_projection.py checks it like any ref while the instance is open and only for its shape once it is closed or extracted, a ref without bundle keeps its meaning, the check still runs on one bundle, and it adds to SDR-0015 decision 2 without superseding SDR-0015 or SDR-0023.
tags: [decision, standard, projections, bundles]
status: stable
decision_id: SDR-0031
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-29T10:22:35Z }
verified: [{ by: human:jisequilla, at: 2026-12-28T17:22:09Z }, { by: human:jisequilla, at: 2026-12-29T10:27:26Z }]
sources:
  - { id: fragment, resource: /fragments/2026-12-28-parent-refs-answers.md, title: "2026-12-28 · Projection refs into the parent bundle, the owner's answers" }
  - { id: extracted, resource: /fragments/2026-12-28-parent-refs-extracted-answer.md, title: "2026-12-28 · Parent refs of an extracted instance, the owner's answer" }
  - { id: sdr-0015, resource: /base/decisions/standard/SDR-0015-knowledge-projections-drift-by-nature.md }
  - { id: sdr-0023, resource: /base/decisions/standard/SDR-0023-domain-and-operational-bundles.md }
  - { id: dec-0005, resource: /base/decisions/DEC-0005-release-please.md }
---

# Context

A ref of a projection is a bundle path under `/base/` or `/projections/` of the bundle that holds the projection ([SDR-0015](/base/decisions/standard/SDR-0015-knowledge-projections-drift-by-nature.md) decision 2), and `okf_projection.py` rejects any `..` in it[^sdr-0015]. An operational instance is a bundle of its own that names its parent ([SDR-0023](/base/decisions/standard/SDR-0023-domain-and-operational-bundles.md) decisions 4 and 5)[^sdr-0023]. So a handoff in a delivery instance cannot cite the domain's decisions, policies and use cases it must respect. This decision covers the parent refs only. The decision on ticket proposals from a delivery (tracker item okf-jel) is recorded on its own, later[^fragment].

**Worked example** (an illustration on the shape of the example bundle).

- Before: `knowledge/requests/req-0001/projections/handoff/projection.yaml`, a deliverable composed projection, wants to cite the domain's ADR-0001. `refs: [{ path: /base/decisions/architecture/ADR-0001-adopt-kafka.md, sha256: … }]` is PROJ_REF_MISSING, because the path is read in req-0001, which has no such file. `../../base/…` is PROJ_BAD_VALUE. The handoff cannot cite the decision it must respect.
- After: `refs: [{ bundle: ../.., path: /base/decisions/architecture/ADR-0001-adopt-kafka.md, sha256: … }]` passes. When ADR-0001 is edited while req-0001 is open, the check warns PROJ_DRIFT naming the ref. After req-0001 closes, a later edit of ADR-0001 reports nothing.

# Decision

1. **A ref of a projection in an operational instance may name a concept of a bundle up its parent chain, with the key `bundle`**: `{ bundle: ../.., path: /base/decisions/architecture/ADR-0001-adopt-kafka.md, sha256: <hash> }`. `bundle` is a path relative to the instance's root, as `parent` and `depends_on[].bundle` are in its `index.md`. `path` stays a bundle path, read in the bundle named[^fragment][^sdr-0023].
2. **`bundle` is accepted only when it names the instance's parent, or an ancestor reached by following `parent` from it.** Any other value is PROJ_BAD_VALUE. So is any `bundle` on a projection of a bundle that has no `parent` and is not closed, a domain bundle[^fragment][^extracted].
3. **A parent ref names the parent's base only**: `path` under `/base/`. A `path` under `/projections/` with `bundle` is PROJ_BAD_VALUE. The dependency rule of SDR-0015 decision 3 does not change[^fragment].
4. **A ref without `bundle` means what it means today.** No existing projection changes, and a bundle that passed the check keeps passing[^fragment].
5. **While the instance is open, a parent ref is checked like any other ref.** PROJ_REF_MISSING when the path does not exist in the bundle named. The sha256 is required on a composed projection, PROJ_DRIFT warns when the file's bytes differ from the recorded hash, and `--record-hashes` records it[^fragment].
6. **Once the instance is closed (`state: closed`), a parent ref is checked for its shape** and, on a composed projection, for its recorded hash being present. Neither PROJ_DRIFT nor PROJ_REF_MISSING is reported for it: the projection records what the parent said when the work was done[^fragment]. An extracted instance has no `parent`: its parent refs are checked for their shape only, `bundle` a relative path of `..` segments and `path` under `/base/`, and they are never resolved[^extracted]. Refs into the instance's own bundle are checked as before.
7. **`okf_projection.py` keeps checking the one bundle it is run on.** A delivery's handoff is checked by running it on the instance's directory. It does not recurse into instances as lint does; that is tracker item okf-zf8, outside this decision[^fragment].
8. **Out of scope**: refs into a sibling instance, into a `depends_on` bundle or into another repository.
9. **SDR-0015 and SDR-0023 are not superseded.** This decision adds to what SDR-0015 decision 2 lets a ref be. The change only adds, so it is not breaking under DEC-0005[^dec-0005].

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| A `parent:` prefix on the path (`parent:/base/…`, `parent:parent:/base/…`) | Shortest to write; it cannot name anything outside the parent chain | A new path form no other part of the standard uses, which every tool reading a ref must learn | A `bundle` key reuses the shape `depends_on` already has |
| A relative path (`../../base/…`) | Looks like a Markdown link | Breaks the rule that a ref is a bundle path starting with `/`; the check must work out which bundle it lands in; nothing stops it pointing at a sibling or outside `knowledge/` | Same reason |
| Keep the drift check on a closed instance, as a warning | Tells a reader the handoff no longer matches the domain | The warning can never be cleared in a frozen instance, so a bundle with closed deliveries fails `--strict` for good | No drift check once closed |
| Keep it as a notice that never changes the exit code | A reader still sees it | A new severity rule for one case, in the check and in the standard's code table | Same reason |
| Base and projections of the parent | Symmetrical with own-bundle refs | The check must load the parent's manifests and apply the dependency rule across bundles; the tests roughly double | Only the parent's base; a later decision can widen it |
| `okf_projection.py` recurses into instances, like lint | One command covers every handoff | Changes the JSON shape and the exit code for every bundle with instances that have projections; a second layer of code in the release | Tracker item okf-zf8, outside this decision |
| One decision for the whole delivery model | Decided as a whole; kdd-knowledge informed once | Nothing is built until every part is settled, including the items open since 2026-11-10 | Two decisions, the parent refs first |
| Parent refs only, okf-jel out of release 0.11.0 | A sooner, smaller release | Reverses part of the 2026-12-24 scope answer | Same reason |
| An extracted instance's parent refs are PROJ_BAD_VALUE | One rule for every bundle with no `parent` | A closed instance is never edited, so its handoff fails the check for good once extracted | Checked for shape only |
| Leave extracted instances out of this decision | The smallest decision | The code has no rule to follow for that case | Same reason |

# Consequences

- Positive: a handoff in a delivery cites the domain decisions it must respect; drift is caught while the work is open; a closed or extracted instance keeps passing.
- Negative / accepted debt: a check run only on `knowledge/` says nothing about the handoffs inside instances until okf-zf8; a closed instance's parent refs are not checked against later changes in the parent.
- Follow-up actions: tracker item okf-waq changes the standard's projection section (the PROJ_ codes), `okf_projection.py`, the `okf-projection` skill, as a `feat:` with no `!`; kdd-knowledge is informed after the merge.

# Related

* [SDR-0015: Knowledge projections are declared in a projection.yaml, and their drift is checked according to their nature](/base/decisions/standard/SDR-0015-knowledge-projections-drift-by-nature.md)
* [SDR-0023: A domain bundle defines its operational kinds in base and holds their instances as bundles next to its layers, each naming its parent](/base/decisions/standard/SDR-0023-domain-and-operational-bundles.md)
* [DEC-0005: Releases are proposed by release-please from squash-merged pull requests with Conventional Commit titles](/base/decisions/DEC-0005-release-please.md)

[^fragment]: 2026-12-28 · Projection refs into the parent bundle, the owner's answers, Q1 to Q5.
[^extracted]: 2026-12-28 · Parent refs of an extracted instance, the owner's answer.
[^sdr-0015]: SDR-0015, decision 2; `okf_projection.py` checks it.
[^sdr-0023]: SDR-0023, decisions 4 and 5.
[^dec-0005]: DEC-0005 on what a breaking change is.
