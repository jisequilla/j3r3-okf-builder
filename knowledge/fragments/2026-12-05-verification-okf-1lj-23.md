---
type: Knowledge Fragment
title: 2026-12-05 · Verification of the Knowledge Viewer after the Graph view's fit and title fixes, in a structured question
description: The structured question that asked the owner to verify the System concept Knowledge Viewer after it was brought in line with pull request #178 (tracker item okf-1lj.23), and the owner's answer confirming it at the version named.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-05T20:23:43Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "5989ecb6498a0dd09ff02b2d25e548726080db72" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-05T20:23:43Z }
---

# Record

On main at commit 5989ecb, the change not yet committed. One structured question, with the options "Yes, verified" (described as: "Record your verification at this version, keep the answer as a fragment, add the log.md entry.") and "No, change it" (described as: "It stays unverified. Say in the notes what to change; I rewrite it and ask again."), asked in the same dialog as a question on how the change reaches main, answered "One branch, one PR".

> Do you verify 'Knowledge Viewer' (knowledge/base/systems/knowledge-viewer.md) at generated.at 2026-12-05T20:19:45Z, on main 5989ecb (uncommitted, okf-1lj.23)? The preview lists each change; the full text is in the file.

The preview listed, for the paragraph on the Graph view: a title under the pointer and for the open concept, and every node's title once the reader has zoomed to 1.8 times the fitted scale, the scale the last automatic fit or the Fit button gave, so none shows right after a fit (it said from zoom 1.8); a single click on the empty background closing the card after a short wait at `#graph`, a double-click there zooming in and keeping the card open; and the graph, once the layout settles and unless the reader has already moved it, fitted as the Fit button fits it, with a margin of 36 px on its limiting side and up to scale 4, so a small bundle is not drawn small. For the reasons paragraph: the owner's choices for okf-1lj.21 (dropping the unused short labels, fitting a small graph to the whole area with titles counted from the fitted scale, and the builder's small fixes: the double-click, a change of width, two stricter checks); `okfGraphModel` returning each node's `degree` only (it said `label` and `hub` were still returned); and what `just test` checks: `degree`, no `label` or `hub` key, the radius, no id equal to a view's hash name however it is set, and the `g-links` checkbox checked by default and right after Show fragments.

The owner's answer: "Yes, verified".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Knowledge Viewer, after pull request #178 | — | verified | [Knowledge Viewer](/base/systems/knowledge-viewer.md) |
