---
type: Architecture View
title: {{title}}
description: {{one_sentence_description}}
tags: [architecture, {{level: context|containers|components|deployment}}]
status: draft
generated: { by: {{actor}}, at: {{now}} }
---

{{How to write this concept: OKF-WRITING-GUIDE.md, in the okf-standard skill's references. Delete this line.}}

# View

{{One diagram, in the code block, at the view's level: context, containers, components or deployment. What each element does goes in Elements.}}

```mermaid
C4Context
  title {{title}}
```

# Elements

{{One row per element of the diagram, with its type, its responsibility in a phrase and a link to its concept. Not how the element works inside: that is in its own concept.}}

| Element | Type | Responsibility | Concept |
|---|---|---|---|
| | | | {{a link to /base/systems/<name>.md}} |

# Principles and constraints

{{The rules the view keeps, one line each. Not why each rule was chosen: that is in the decisions under Related decisions.}}

- ...

# Related decisions

{{Links only, one per line: the decisions that shape this view.}}

* {{Decision: a link to /base/decisions/architecture/ADR-<nnnn>-<slug>.md}}
