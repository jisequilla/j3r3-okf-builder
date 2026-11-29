---
type: System
title: {{name}}
description: {{one_sentence_description}}
resource: {{repo_or_catalog_url}}
tags: [system, {{tags}}]
status: draft
owner: team:{{team}}
runtime: {{kubernetes|lambda|vm|...}}
generated: { by: {{actor}}, at: {{now}} }
---

{{How to write this concept: OKF-WRITING-GUIDE.md, in the okf-standard skill's references. Delete this line.}}

# Responsibility

{{What the system does and what it doesn't do, in one paragraph. Not how it is built: that is in an Architecture View.}}

# Interfaces

{{One row per interface the system exposes or consumes, with its counterpart, its protocol and a link to its contract. Not the operations of an API: they are in its API concept.}}

| Direction | Counterpart | Protocol | Contract |
|---|---|---|---|
| Exposes | | REST | {{a link to /base/apis/<name>.md}} |
| Consumes | | | |

# Dependencies

{{Links only, one per line: each dataset and system this one needs to run.}}

* {{Dataset: a link to /base/data/<name>.md}}
* {{System: a link to /base/systems/<name>.md}}

# Operation

{{Where the system is operated from, one line each: its runbooks, dashboards and alerts, as links. Not the procedures: they are in the runbooks.}}

* Runbooks: ...
* Dashboards: ...
* Alerts: ...

# Relevant configuration

{{One row per variable that changes the system's behaviour, with its value in each environment. Never a secret's value.}}

| Variable | Description | Value per environment |
|---|---|---|
