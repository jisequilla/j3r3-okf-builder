---
type: Table
title: {{name}}
description: {{one_row_per_...}}
resource: {{table_uri}}
tags: [data, {{tags}}]
status: draft
owner: team:{{team}}
generated: { by: {{actor}}, at: {{now}} }
sources: []
---

{{How to write this concept: OKF-WRITING-GUIDE.md, in the okf-standard skill's references. Delete this line.}}

# Schema

{{One row per column, with its type and what it holds in a phrase.}}

| Column | Type | Description |
|---|---|---|
| `id` | STRING | Unique identifier. |

# Joins

{{One line per table this one joins with: a link to it and the key. Not a whole query: that is in Examples.}}

* {{Joins: a link to the other table, /base/data/<name>.md, and the key}}

# Partitioning and freshness

{{The partition and the freshness the table guarantees, one line each.}}

- Partition: ...
- Freshness SLA: ...

# Examples

{{One short query per common use, in the code block. Not a metric's sanctioned query: that is in its Attested Computation.}}

```sql
SELECT ... FROM {{table}} WHERE ...
```
