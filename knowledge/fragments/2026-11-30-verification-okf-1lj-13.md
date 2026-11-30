---
type: Knowledge Fragment
title: 2026-11-30 · Verification of the Knowledge Viewer and OKF scripts concepts after the supersession keys became lists, in structured questions
description: The two structured questions that asked the owner to verify the Knowledge Viewer and OKF scripts concepts after they were updated to the lists pull request #149 writes for supersedes, superseded_by and owner, and to the bundle key (tracker item okf-1lj.13), and the owner's answers confirming each at the version named.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-11-30T22:53:13Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "689a0764511c642545df4fa44deab36fc00f3fe2" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-11-30T22:53:13Z }
---

# Record

On branch `docs/okf-1lj-13`, off main at commit 689a076, before its first commit. Two structured questions in one dialog, each with the options "Yes, verified" (described as: "Record your verification at generated.at 2026-11-30T22:52:13Z and keep the question and answer in a fragment", for the second "in the same fragment") and "No, change it" (described as: "It stays unverified. Say in the notes what to change; I rewrite it and ask again."):

> Do you verify 'Knowledge Viewer' (knowledge/base/systems/knowledge-viewer.md) at generated.at 2026-11-30T22:52:13Z, on branch docs/okf-1lj-13 off main 689a076 (okf-1lj.13)? Two sentences change; the preview shows them.

The preview showed the two sentences as written: in How a concept is shown, the owner chip with a list of owners joined by commas, one link per concept it supersedes or is superseded by, and an entry naming no concept of the bundle shown as text; in the keys of each concept, `supersedes` and `superseded_by` always lists of text, `[]` when the key is absent or blank and one entry for a scalar, and `owner` text when written as a scalar and a list of text when written as a list. It said a mapping-valued owner is not described (tracker item okf-1lj.12, not released). The owner's answer: "Yes, verified".

> Do you verify 'OKF scripts' (knowledge/base/systems/scripts-okf.md) at generated.at 2026-11-30T22:52:13Z, on branch docs/okf-1lj-13? Only the okf_viewer.py row changes: the snapshot now names the bundle.

The preview showed the row's phrase before ("a snapshot naming the commit, a dirty tree, the round") and after ("a snapshot naming the bundle (its project's title, or the directory's name), the commit, a dirty tree, the round"). The owner's answer: "Yes, verified".

Each concept's `generated.at` was 2026-11-30T22:52:13Z when the answers were applied.

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| The supersession keys and owner, after pull request #149 | — | verified | [Knowledge Viewer](/base/systems/knowledge-viewer.md) |
| The okf_viewer.py row naming the bundle | — | verified | [OKF scripts](/base/systems/scripts-okf.md) |
