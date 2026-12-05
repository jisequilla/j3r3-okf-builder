---
type: Knowledge Fragment
title: 2026-12-05 · Verification of four concepts after the Graph view and the angle-bracket rule, in structured questions
description: The structured questions that asked the owner to verify the System concepts Knowledge Viewer, Platform package exporters and OKF scripts and the runbook Run a verification round, after they were brought in line with pull requests #164 and #165 (tracker items okf-1lj.11 and okf-a4s), and the owner's answers confirming each at the version named.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-05T00:44:08Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "908d4964c7a2a5174613455210625fdb2de94a5b" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-05T00:44:08Z }
---

# Record

On branch `docs/okf-1lj-11-a4s-viewer-graph`, off main at commit 908d496, before its first commit. Four structured questions in one dialog, each with the options "Yes, verified" (described as: "Record your verification at this version", the first adding "keep the answers as a fragment, add the log.md entry.") and "No, change it" (described as: "It stays unverified. Say in the notes what to change", the first adding "; I rewrite it and ask again.").

1. > Do you verify 'Knowledge Viewer' (knowledge/base/systems/knowledge-viewer.md) at generated.at 2026-12-05T00:38:57Z, on branch docs/okf-1lj-11-a4s-viewer-graph (off main 908d496, okf-1lj.11)? The preview lists each change; the full text is in the file.

   The preview listed: the description adds that the owner sees the concepts as a graph; the left pane has six views, the table gaining the Graph row; a new paragraph on the Graph view (one link edge per `links` entry, one supersedes edge per relation however it is written, no edge to itself or outside the bundle and no second edge for a repeat, the graph opening on `base/` and root concepts with deprecated ones fainter, the Show fragments switch, the legend hiding a type, the search and tag filters applied together and the tag filter shown only when there are tags, Untyped, the dashed darker supersedes edge, the count line `N concepts · M links · K supersedes edges`, a click opening and marking the node while the rest dim, labels on hover, for the open concept and from zoom 1.8, the pane widening to about three fifths and stacking on a narrow screen, d3's force layout with zoom, pan and drag, pull request #165's numbers on 600 concepts and 2,005 links, and the message when d3 does not load); a new paragraph with the owner's four choices of 2026-11-30, `okfGraphModel` run with node by `just test`, and as not known whether a published artifact may load d3 from cdnjs; `tags` added to `concepts.json` as a list of text; `ALREADY` at or after the answer; the okf-1lj.5 item removed from what the page does not do yet.

   The owner's answer: "Yes, verified".

2. > Do you verify 'Run a verification round' (knowledge/base/runbooks/run-a-verification-round.md) at generated.at 2026-12-05T00:38:57Z, on the same branch (okf-1lj.11)?

   The preview showed step 4 (the export as a JSON list carrying each answer's id and version, or a directory of `<id>.json` files whose version is inside each answer and whose id is the file's name, written with `@` where the store's id has `~` in the one directory export seen so far; rows matched by path; an export with no answer giving `NOTICE <export>: 0 answers read`) and step 5 (each answer kept with its version and its id as the export gave it).

   The owner's answer: "Yes, verified".

3. > Do you verify 'Exporters' (knowledge/base/systems/exporters.md) at generated.at 2026-12-05T00:38:57Z, on the same branch (okf-a4s)?

   The preview showed the end of the copilot step's rule before and after: a description written in the third person outside quoted trigger phrases and holding no angle bracket (`<`, `>`), which a harness may read as an XML tag, while the body may hold them.

   The owner's answer: "Yes, verified".

4. > Do you verify 'OKF scripts' (knowledge/base/systems/scripts-okf.md) at generated.at 2026-12-05T00:38:57Z, on the same branch (okf-1lj.11, node in just test)?

   The preview showed the end of the Tests line before and after: the Knowledge Viewer's graph function run with node among the checks, `just test` needing node on `PATH` for that step, which fails and says so without it, and CI installing node for it.

   The owner's answer: "Yes, verified".

The third question named the concept 'Platform package exporters' by its file, exporters.md. Each concept's `generated.at` was 2026-12-05T00:38:57Z when the answers were applied.

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Knowledge Viewer, after pull request #165 | — | verified | [Knowledge Viewer](/base/systems/knowledge-viewer.md) |
| Run a verification round, export steps as okf-review step 11 | — | verified | [Run a verification round](/base/runbooks/run-a-verification-round.md) |
| Platform package exporters, the angle-bracket rule of pull request #164 | — | verified | [Platform package exporters](/base/systems/exporters.md) |
| OKF scripts, node in `just test` | — | verified | [OKF scripts](/base/systems/scripts-okf.md) |
