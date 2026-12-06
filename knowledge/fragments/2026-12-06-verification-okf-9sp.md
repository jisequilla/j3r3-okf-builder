---
type: Knowledge Fragment
title: 2026-12-06 · Verification of OKF scripts and the okf-builder plugin after the profile in force on an instance, in structured questions
description: The structured questions that asked the owner to verify the System concepts OKF scripts and okf-builder plugin after they were brought in line with pull request #186 (tracker item okf-9sp), and the owner's answers confirming each at the version named.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-06T07:53:56Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "de1caad079b2fefb522ea37e8ab927162893c0cb" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-06T07:53:56Z }
---

# Record

On main at commit de1caad, the change not yet committed. Two structured questions in one dialog, each with the options "Yes, verified" (described as: "Adds { by: human:jisequilla } to verified at the time of this answer, recorded as a fragment (SDR-0022).") and "No, change it" (described as: "Say what to change; nothing is verified yet."), asked with a question on how the change is committed, answered "One branch, one PR (Recommended)".

1. > Do you verify the concept 'OKF scripts' (knowledge/base/systems/scripts-okf.md) at generated.at 2026-12-06T07:50:41Z, with the okf_lint.py row now saying what --profiles lists on an operational instance?

   The preview showed the sentence added to the okf_lint.py row after the one on `--profiles --json`: on an operational bundle in a tree, `--profiles` lists the Domain Profile in force of OKF-STANDARD §2.2, the built-in layer, then the domain bundle's layers, each named by its path from the instance (`../../base/profile.md`), then the instance's own `base/profile.md`, while lint's own findings keep the domain's names. It named its sources: okf_lint.py's docstring and `--help` on de1caad, and the router's review of pull request #186, rows 1 and 2.

   The owner's answer: "Yes, verified".

2. > Do you verify the concept 'okf-builder plugin' (knowledge/base/systems/plugin-okf-builder.md) at generated.at 2026-12-06T07:50:41Z, with the ADR-0044 paragraph now saying when the three skills read the Domain Profile?

   The preview showed the sentence appended to the paragraph under the Interfaces table: the three skills read the Domain Profile in force on the bundle chosen, once the destination is settled, so a local type is offered only after it; for an instance it is the domain bundle's chain, then the instance's own `base/profile.md` (OKF-STANDARD §2.2); the log entry goes to the `log.md` of the bundle chosen. It named its sources: the three SKILL.md on de1caad, and the router's review of pull request #186, rows 3 to 8.

   The owner's answer: "Yes, verified".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| OKF scripts, `--profiles` on an operational instance | — | verified | [OKF scripts](/base/systems/scripts-okf.md) |
| okf-builder plugin, the profile read once the destination is settled | — | verified | [okf-builder plugin](/base/systems/plugin-okf-builder.md) |
