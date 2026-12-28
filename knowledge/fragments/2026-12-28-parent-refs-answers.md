---
type: Knowledge Fragment
title: 2026-12-28 · Projection refs into the parent bundle, the owner's answers
description: The structured questions of 2026-12-28 in the router session on how a projection in an operational instance cites a concept of its parent bundle, the drift check once the instance is closed, how the decisions are recorded, what a parent ref may name and whether the projection check recurses into instances, with every option offered and the owner's answers, distilled into SDR-0031.
tags: [fragment, projections, bundles, distillation]
status: draft
occurred_at: 2026-12-28
origin: Claude Code session okf-router-session in this repository, on 2026-12-28; the tracker records okf-waq and okf-zvn.5
participants: [human:jisequilla, okf-builder/claude-fable-5-2]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-28T17:20:12Z }
---

# Record

The router asked these questions in the router session on 2026-12-28 and copied them into tracker record okf-zvn.5; the text below is copied from it. "(Recommended)" is part of the label as shown.

Q1. "okf-waq (a projection in an operational instance cites concepts of its parent bundle). Today okf_projection.py accepts only refs under the projection's own bundle (/base/... or /projections/...) and rejects any '..'. How should a ref name a concept of the parent bundle?"
- A bundle key on the ref (Recommended): refs: - { bundle: ../.., path: /base/decisions/ADR-0001.md, sha256: ... }. It reuses the shape depends_on already has in an instance's index.md (SDR-0023 decision 4), and 'path' stays a plain bundle path. Lint accepts 'bundle' only when it is the instance's parent or an ancestor reached by following 'parent'; anything else is PROJ_BAD_VALUE. A ref without 'bundle' means what it means today, so no existing projection changes.
- A parent: prefix on the path: refs: - { path: parent:/base/decisions/ADR-0001.md, sha256: ... }, and parent:parent:/base/... for a grandparent. Shortest to write, and it cannot name anything outside the parent chain by construction. It adds a new path form that no other part of the standard uses, and every tool that reads a ref's path must learn it.
- A relative path: refs: - { path: ../../base/decisions/ADR-0001.md, sha256: ... }. It is what a Markdown link would look like. It breaks the rule that a ref is a bundle path starting with '/', lint must work out which bundle a path lands in, and nothing stops a path from pointing at a sibling instance or outside knowledge/.

Answer: "A bundle key on the ref (Recommended)".

Q2. "A handoff in a delivery instance is a composed projection: each ref records the sha256 of the concept it cites, and lint warns PROJ_DRIFT when that concept changes. Once the instance is closed it is frozen and nothing in it is edited, but the parent's concepts keep changing. What should happen to the drift check on a closed instance's parent refs?"
- No drift check once closed (Recommended): In a closed instance, a ref into a parent is still checked for shape and for its recorded hash being present, but neither PROJ_DRIFT nor PROJ_REF_MISSING is reported for it: the projection records what the parent said when the work was done. Without this, every later edit of a cited decision leaves a permanent warning in a bundle nobody may edit, and --strict fails for good.
- Keep checking, as a warning: A closed instance's projection keeps warning PROJ_DRIFT when a parent concept it cites changes, and errors PROJ_REF_MISSING when one is removed. It tells a reader the handoff no longer matches the domain. The warning can never be cleared, since the instance is frozen, so a bundle with closed deliveries no longer passes --strict.
- Keep checking, as a notice: As the second option, but drift on a closed instance's parent ref is reported at a level that never changes the exit code, even under --strict. A reader still sees it. It adds a new severity rule for one case, which lint and the standard's code table must both carry.

Answer: "No drift check once closed (Recommended)".

(Router's note for the decision, not part of the question: the question said "lint warns"; the check is okf_projection.py's, lint skips projections/.)

Q3. "okf-waq changes the standard (what a projection ref may be), and okf-jel adds a propose-and-approve step that turns a delivery's requirements into tracker tickets. The 2026-11-11 note says to define here first, then inform kdd-knowledge, then build. How do you want the decisions recorded?"
- Two decisions, refs first (Recommended): An SDR for parent refs now (it follows SDR-0015 and SDR-0023), built as its own layer while we plan okf-jel. Then an ADR for ticket proposals, which needs more from you: which requirement and acceptance-criterion types a delivery holds, and what a proposed ticket contains. okf-waq does not wait on those answers, so the worker has code to build sooner.
- One decision for the delivery model: One ADR covering delivery bundles, handoffs, parent refs and ticket proposals together, as the 2026-11-11 note first put it. The model is decided as a whole and kdd-knowledge is informed once. Nothing is built until every part is settled, including the two items still open since 2026-11-10 (where requirements live, how a criterion is checked).
- Refs only for 0.11.0: Decide and build okf-waq now and move okf-jel out of the release epic, to its own later release. The release comes sooner and with a smaller surface. It reverses part of your 2026-12-24 scope answer ('Train plus two features'), so I would record that change on the epic.

Answer: "Two decisions, refs first (Recommended)".

Q4. "For the parent-refs decision (okf-waq): with the bundle key, a ref in an instance's projection names a path inside its parent bundle. A projection's own-bundle refs may name /base/... or another projection (/projections/<slug>), under the dependency rule of SDR-0015 decision 3. What may a parent ref name?"
- Only the parent's base (Recommended): { bundle: ../.., path: /base/... } is accepted; { bundle: ../.., path: /projections/... } is PROJ_BAD_VALUE. It covers the need in the bead (a handoff cites the domain's decisions, policies and use cases), the dependency rule needs no change, and lint never has to read the parent's projection manifests. A handoff that wants to cite a parent's projection cannot, until a later decision allows it.
- Base and projections: A parent ref may also name /projections/<slug> of the parent, with the dependency rule applied across bundles (a deliverable handoff may cite the parent's canonical and deliverable projections, not its transient ones). More complete and symmetrical with own-bundle refs. okf_projection.py must load the parent's manifests to know each lifecycle, and the tests roughly double.

Answer: "Only the parent's base (Recommended)".

Q5. "okf_projection.py checks the projections of the one bundle it is run on; unlike okf_lint.py, it does not look into the operational instances of that bundle (lint recurses by SDR-0023 decision 10). Handoffs will live in instances. Should the projection check of a domain bundle also check its instances' projections?"
- Not in this decision (Recommended): okf_projection.py keeps checking the bundle it is run on: to check a delivery's handoff you run it on knowledge/deliveries/<id>. The decision says so plainly, and recursion becomes its own bead outside the release. The layer stays small. The cost: a check run only on knowledge/ says nothing about the handoffs inside instances, and someone has to know to run it per instance.
- Recurse, like lint: Run on a domain bundle, okf_projection.py also checks every instance in the directories its kinds declare, each reported as its own bundle, with --no-nested to skip them, as lint does. One command covers every handoff. It changes the script's JSON shape and exit code for every bundle that has instances with projections, and adds a second layer of code and tests to the release.

Answer: "Not in this decision (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Q1: a ref names a concept of the parent bundle with a `bundle` key, accepted only for the parent or an ancestor; a ref without it means what it means today | — | added | [SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md) |
| Q2: once the instance is closed, a parent ref is checked for its shape and its recorded hash, with no PROJ_DRIFT and no PROJ_REF_MISSING | — | added | [SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md) |
| Q3: two decisions, the parent refs first, the ticket proposals of tracker item okf-jel later | — | added | [SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md) |
| Q4: a parent ref names the parent's base only | — | added | [SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md) |
| Q5: okf_projection.py does not recurse into instances in this decision; the recursion is tracker item okf-zf8 | — | added | [SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md) |
| The code: the standard, okf_projection.py, the okf-projection skill and its manifest template | action item | tracker item okf-waq | [SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md) |
