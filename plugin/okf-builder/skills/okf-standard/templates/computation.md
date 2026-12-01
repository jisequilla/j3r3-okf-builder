---
type: Attested Computation
title: {{name}}
description: {{one_sentence_description}}
tags: [computation, {{tags}}]
status: draft
runtime: {{bigquery|postgres|dbt|python}}
parameters:
  - { name: {{param}}, type: {{string|integer|date}}, required: true }
executor:
  resource: /base/references/skills/{{run-on-x}}.md
  receipt: [job_id, executed_sql, result]
attester:
  resource: /base/references/attesters/{{sql_equality}}.py
stale_after: {{YYYY-MM-DDT00:00:00Z}}
generated: { by: {{actor}}, at: {{now}} }
sources: []
---

{{How to write this concept: OKF-WRITING-GUIDE.md, in the okf-standard skill's references. Delete this line.}}

# Computation

{{The query or code that computes the result, in the code block, with each parameter named as the frontmatter declares it. Then a link to each metric it computes, one per line. Not what the metric means: that is in the metric.}}

```sql
SELECT ...
FROM ...
WHERE field = @{{param}}
```

* {{Used by: a link to the metric, /base/metrics/<slug>.md}}
