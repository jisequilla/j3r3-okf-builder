---
type: Knowledge Fragment
title: 2026-12-29 · Verification of six concepts after okf-waq and okf-jel, in structured questions
description: The structured questions that asked the owner to verify the okf-builder plugin, Knowledge architect, OKF scripts, Platform package exporters and Projection concepts and SDR-0031 after they were brought in line with what okf-waq and okf-jel built (tracker item okf-zvn.2), and the owner's answers confirming each at the version named.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-29T10:27:26Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "d451064d30c7236586f80f28f282390ae55e04ef" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-29T10:27:26Z }
sources:
  - { id: adr-0031, resource: /base/decisions/architecture/ADR-0031-projection-tools-transient-exception.md }
  - { id: adr-0043, resource: /base/decisions/architecture/ADR-0043-live-capture.md }
  - { id: adr-0046, resource: /base/decisions/architecture/ADR-0046-okf-tickets.md }
  - { id: sdr-0031, resource: /base/decisions/standard/SDR-0031-projection-parent-refs.md }
---

# Record

On main at commit d451064, the change not yet committed. Two calls of structured questions, three questions each, single-select, each with the options "Yes, verified" (described as: "Adds verified { by: human:jisequilla, at: date -u at your answer } to '<concept>' at 2026-12-29T10:22:35Z, kept as a fragment.", for SDR-0031: "Adds a new verified { by: human:jisequilla, at: date -u at your answer } to SDR-0031 at 2026-12-29T10:22:35Z; it stays stable; kept as a fragment.") and "Not verified" (described as: "Say what to change; I re-stamp generated.at and ask again.").

1. Header "Plugin", answered by 2026-12-29T10:25:06Z:

   > okf-zvn.2: do you verify 'okf-builder plugin' (base/systems/plugin-okf-builder.md) at generated.at 2026-12-29T10:22:35Z? (1) Description: 13 Agent Skills, ending "…, projection, live, tickets". (2) A new okf-tickets row: "propose tickets from this handoff", "turn this delivery into tracker work", "okf tickets"; uses okf_projection.py --json through okf-projection's copy in the M365 package, no script or template of its own (ADR-0046), not among the M365 agent's skills. (3) "`okf-live` and `okf-tickets` follow the rule through `okf-fragment`" (the ADR-0045 id rule). (4) A new paragraph on okf-tickets as built. It refuses a closed instance, a non-instance and a non-deliverable projection. Own-base refs are the work; a `bundle` ref is what to respect and an own projection is material to read, neither a ticket. An open question is a ticket the linking ones depend on. It proposes and stops; approval of all, part or none comes before anything is created; it names no tracker, never touches a ticket's state and writes nothing under base/. In the instance: the epic link in project.md, one log entry and one fragment. Then three bullets citing your 2026-12-29 answers: distilled with a tracker ledger; an earlier version read at its commit through git, else it stops; a sha256 per concept, compared by a later run. (5) # Agent: preloads all 13.

   The owner's answer: "Yes, verified".
2. Header "Role", answered by 2026-12-29T10:25:06Z:

   > okf-zvn.2: do you verify 'Knowledge architect' (base/roles/knowledge-architect.md) at generated.at 2026-12-29T10:22:35Z? (1) # The agent's skills: "The Claude agent preloads all 13 plugin skills… `okf-standard` and `okf-migrate` stay out of it, and so do `okf-projection`, `okf-live` and `okf-tickets`, which ship in the M365 packages but not in the agent[^adr-0031][^adr-0043][^adr-0046]." The M365 agent's 8 are unchanged. (2) # Differences with the KDD bundle: "The KDD agent definition lists 10 skills, every plugin skill except `okf-projection`, `okf-live` and `okf-tickets`; the Claude agent preloads all 13. The Microsoft 365 agent carries 8, without `okf-standard`, `okf-migrate`, `okf-projection`, `okf-live` and `okf-tickets`." (3) A new source adr-0046 and footnote "[^adr-0046]: ADR-0046, decision 9."

   The owner's answer: "Yes, verified".
3. Header "Scripts", answered by 2026-12-29T10:25:06Z:

   > okf-zvn.2: do you verify 'OKF scripts' (base/systems/scripts-okf.md) at generated.at 2026-12-29T10:22:35Z? One change, at the end of okf_projection.py's row: "; in an operational instance a ref may name a concept in the base of a bundle up its parent chain with `bundle`, checked like any ref while the instance is open, for its shape and, on a composed projection, its recorded `sha256` once it is closed, and never resolved when it is extracted (SDR-0031)". Checked against OKF-STANDARD l.142 on main.

   The owner's answer: "Yes, verified".
4. Header "Exporters", answered by 2026-12-29T10:27:26Z:

   > okf-zvn.2: do you verify 'Platform package exporters' (base/systems/exporters.md) at generated.at 2026-12-29T10:22:35Z? (1) In the M365 bullet, after "`okf-review` no templates": "; `okf-tickets` none at all (0 companions), its copy pointing to `okf-projection`'s `okf_projection.py` through `SCRIPT_HOMES`." (2) A new bullet: "The `tickets` step of `just test` checks `okf-tickets` (ADR-0046): its three fixed sentences once each in the source, the Copilot pack, the Cowork package and its standalone zip; no tracker named in the source; listed in the Claude agent's skills, and neither among the Microsoft 365 agent's skills nor named in its instructions; and the M365 export printing `skill okf-tickets: 0 companions`." Checked against build/export_m365.py l.70–75 and build/checks.py tickets() on main.

   The owner's answer: "Yes, verified".
5. Header "Projection", answered by 2026-12-29T10:27:26Z:

   > okf-zvn.2: do you verify the Term 'Projection' (base/domain/projection.md) at generated.at 2026-12-29T10:22:35Z? One sentence added after "…it is not an OKF concept": "In an operational instance a ref may also name a concept in the base of a bundle up its parent chain, with `bundle`[^sdr-0031]." Also a new source sdr-0031 and footnote "[^sdr-0031]: SDR-0031, decisions 1 to 3." `generated.by` becomes okf-builder/claude-opus-5-5, the actor of this edit.

   The owner's answer: "Yes, verified".
6. Header "SDR-0031", answered by 2026-12-29T10:27:26Z:

   > okf-zvn.2: do you verify SDR-0031 (decisions/standard/SDR-0031-projection-parent-refs.md) again, at generated.at 2026-12-29T10:22:35Z? As you chose (Q5, "Correct the line, verify again"), the only change from main is in its Consequences follow-up line: "…, `okf_projection.py`, the `okf-projection` skill and its manifest template, as a `feat:`…" becomes "…, `okf_projection.py`, the `okf-projection` skill, as a `feat:`…". Its nine decisions and everything else are byte for byte as you verified them on 2026-12-28, apart from `generated`.

   The owner's answer: "Yes, verified".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| okf-builder plugin at 2026-12-29T10:22:35Z | — | verified | [okf-builder plugin](/base/systems/plugin-okf-builder.md) |
| Knowledge architect at 2026-12-29T10:22:35Z | — | verified | [Knowledge architect](/base/roles/knowledge-architect.md) |
| OKF scripts at 2026-12-29T10:22:35Z | — | verified | [OKF scripts](/base/systems/scripts-okf.md) |
| Platform package exporters at 2026-12-29T10:22:35Z | — | verified | [Platform package exporters](/base/systems/exporters.md) |
| Projection at 2026-12-29T10:22:35Z | — | verified | [Projection](/base/domain/projection.md) |
| SDR-0031 at 2026-12-29T10:22:35Z | — | verified | [SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md) |
