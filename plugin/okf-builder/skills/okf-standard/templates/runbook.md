---
type: Runbook
title: {{title}}
description: {{one_sentence_description}}
resource: {{dashboard_or_alert_url}}
tags: [runbook, oncall, {{tags}}]
status: draft
owner: team:{{team}}
stale_after: {{YYYY-MM-DDT00:00:00Z}}
generated: { by: {{actor}}, at: {{now}} }
---

{{How to write this concept: OKF-WRITING-GUIDE.md, in the okf-standard skill's references. Delete this line.}}

# Trigger

{{The alert, symptom or event that starts this runbook, in one or two sentences. A link to the system, /base/systems/<name>.md.}}

# Impact

{{Who and what is affected while the trigger lasts, and how badly, in one paragraph.}}

# Diagnosis

{{One numbered check per step, in order, each with what to look at and what its result means.}}

1. Check: ...
2. ...

# Resolution steps

{{One numbered step per action that restores service, each one sentence the person on call can carry out.}}

1. ...

# Rollback

{{How to undo the resolution steps when they make things worse, as numbered steps. When nothing can be undone, one sentence that says so.}}

# Escalation

{{One row per level, with who to call and when.}}

| Level | Who | When |
|---|---|---|

# Post-incident

{{What the team does once the incident is over, one line each, above the fixed line on log.md. Not the account of the incident: that goes in a fragment.}}

- Record it in `log.md` and capture a decision if needed.
