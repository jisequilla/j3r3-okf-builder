---
type: Metric
title: {{name}}
description: {{one_sentence_description}}
tags: [metric, {{tags}}]
status: draft
owner: team:{{team}}
stale_after: {{YYYY-MM-DDT00:00:00Z}}
generated: { by: {{actor}}, at: {{now}} }
sources: []
---

{{How to write this concept: OKF-WRITING-GUIDE.md, in the okf-standard skill's references. Delete this line.}}

# Definition

{{The business definition, in one paragraph: numerator, denominator, granularity and filters. Then a link to the computation that computes it. Not the query: that is in the computation.}}

* {{Computed by: a link to the sanctioned computation, /base/computations/<slug>.md}}

# Dimensions

{{One line per dimension the metric is cut by, with what it splits in a phrase.}}

- ...

# Known pitfalls

{{One line per way the metric is often misread or misused, with how to avoid it.}}

- ...
