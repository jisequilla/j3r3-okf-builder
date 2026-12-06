---
type: Knowledge Fragment
title: 2026-12-06 · Verification of ADR-0045 in a structured question
description: The structured questions that asked the owner to verify ADR-0045, on how every skill learns the id of the person at the keyboard (tracker item okf-tg5), and to confirm the reading of the match in its point 2, with the owner's answers.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-06T08:00:23Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "de1caad079b2fefb522ea37e8ab927162893c0cb" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-06T08:00:23Z }
---

# Record

On main at commit de1caad, the change not yet committed. Three structured questions in one dialog, the third on how the change is committed, answered "One branch, one PR (Recommended)".

1. > Do you verify 'ADR-0045' (knowledge/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md) at generated.at 2026-12-06T07:58:11Z, the rule by which every skill learns the id of the person at the keyboard?

   Options: "Yes, verified" (described as: "Adds { by: human:jisequilla } to verified at the time of this answer and status: stable, recorded as a fragment (SDR-0022).") and "No, change it" (described as: "Say in the notes what to change; it stays unverified and I ask again."). The preview showed the decision's worked example, for an invented person with git name 'Ana Ruiz' and e-mail aruiz@example.com, row by row as today and by the decision, and its six points: one rule for okf-init, okf-fragment, okf-capture, okf-distill and okf-review, okf-live through okf-fragment; the bundle's id first, else git's name in kebab-case; asked when git gives nothing; confirmed once per session; never guessed, no `human:unknown`; the id is not a verification (SDR-0022); the standard and lint unchanged, the code a later layer of okf-tg5.

   The owner's answer: "Yes, verified".

2. > Point 2 proposes an id the bundle already uses when it 'matches' your git identity. The router read 'matches' as equality with one of two forms: the part of git's e-mail before the @, or git's name in kebab-case. Here that proposes human:jisequilla (equal to your e-mail's part). Is that reading right?

   Options: "Yes, equality with one form" (described as: "Kept as written in point 2 of ADR-0045.") and "No, match otherwise" (described as: "Say in the notes how it should match; I rewrite point 2 and ask again.").

   The owner's answer: "Yes, equality with one form".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| ADR-0045, verified at its version | — | verified | [ADR-0045: Every skill learns the id of the person at the keyboard the same way, an id the bundle already uses that matches git, else git's name in kebab-case, else asked, confirmed once per session and never guessed](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md) |
| The match of point 2 is equality with one of the two forms | — | confirmed | [ADR-0045: Every skill learns the id of the person at the keyboard the same way, an id the bundle already uses that matches git, else git's name in kebab-case, else asked, confirmed once per session and never guessed](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md) |
