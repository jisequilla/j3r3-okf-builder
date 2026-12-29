---
type: System
title: okf-builder plugin
description: Package of 13 Agent Skills (okf-standard, init, capture, fragment, distill, review, lint, index, ask, migrate, projection, live, tickets) and the knowledge-architect agent, which apply profile knowledge/3.0.
resource: /plugin/okf-builder
tags: [system, plugin, skills]
status: stable
owner: human:jisequilla
runtime: agent-skills
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-29T10:22:35Z }
verified: [{ by: human:jisequilla, at: 2026-11-09T10:56:48Z }, { by: human:jisequilla, at: 2026-11-17T20:57:16Z }, { by: human:jisequilla, at: 2026-11-29T23:25:29Z }, { by: human:jisequilla, at: 2026-12-06T02:09:41Z }, { by: human:jisequilla, at: 2026-12-06T07:53:56Z }, { by: human:jisequilla, at: 2026-12-24T13:22:58Z }, { by: human:jisequilla, at: 2026-12-28T13:27:52Z }, { by: human:jisequilla, at: 2026-12-28T17:07:27Z }, { by: human:jisequilla, at: 2026-12-29T10:25:06Z }]
---

# Responsibility

Give any agent the instructions to create, maintain, validate, query and migrate OKF bundles, and to check and refresh their projections. It runs nothing by itself: it delegates to [the scripts](/base/systems/scripts-okf.md).

# Interfaces

| Skill | Typical triggers | Uses |
|---|---|---|
| okf-standard | "what is OKF", "which type do I use", "0.1 vs 0.2" | references/ (the standard, the [writing guide](/base/references/okf-writing-guide.md), the compatibility matrix, the upstream spec), templates/ |
| okf-init | "initialize OKF", "create knowledge", "open the knowledge in Obsidian" | okf_init.py, okf_lint.py, okf_obsidian.py ([ADR-0032](/base/decisions/architecture/ADR-0032-obsidian-viewer-setup.md)) |
| okf-capture | "document this decision", "create a runbook" | templates, each section written from its note following the writing guide, okf_index.py, okf_lint.py, okf_migrate.py --file; the concept's bundle settled as below |
| okf-fragment | "capture this meeting", "save this transcript" | templates/fragment.md, okf_index.py, okf_lint.py, okf_migrate.py --file; the fragment's bundle settled as below |
| okf-live | "follow this meeting live", "here is the next part of the transcript", "the meeting ended" | no script: one batch per run, nothing written in knowledge/ while the event goes on, then one fragment through okf-fragment ([ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md)); not among the Microsoft 365 agent's skills |
| okf-distill | "distill this fragment", "what does this meeting change" | concept templates, each section written from its note with okf-capture's rules, templates/conflict-log.md, okf_index.py, okf_lint.py, okf_migrate.py --file, okf_projection.py --json; the pending fragments listed by bundle, as below; step 5 shows each live answer held in the session on the item it covers, as `confirmed live HH:MM` or `corrected live HH:MM` ([ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) decision 6) |
| okf-review | "double check", "resolve this conflict" | the writing guide, against which the person checks each concept in a recorded verification, okf_index.py, okf_lint.py, okf_audit.py, okf_viewer.py and the page template in okf-standard/viewer/ for a round on the [Knowledge Viewer](/base/systems/knowledge-viewer.md) ([ADR-0042](/base/decisions/architecture/ADR-0042-knowledge-viewer.md); not in the Microsoft 365 package nor the Copilot pack, which carry a note in its place) |
| okf-lint | "validate knowledge" | okf_lint.py, okf_profile.py |
| okf-index | "regenerate indexes" | okf_index.py |
| okf-ask | "why did we decide…?" | progressive reading of index.md |
| okf-migrate | "migrate to 0.2", "export for 0.1" | okf_migrate.py |
| okf-projection | "create a projection", "refresh the projections", "which projections are stale" | okf_projection.py ([ADR-0031](/base/decisions/architecture/ADR-0031-projection-tools-transient-exception.md)) |
| okf-tickets | "propose tickets from this handoff", "turn this delivery into tracker work", "okf tickets" | okf_projection.py --json, through okf-projection's copy in the Microsoft 365 package; no script or template of its own ([ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md)); not among the Microsoft 365 agent's skills |

When a knowledge/3.0 domain bundle holds open operational instances, the bundle a record goes to is settled before anything is written ([ADR-0044](/base/decisions/architecture/ADR-0044-fragment-destination.md)). `okf-fragment` reads the open instances from `okf_lint.py --json`, the entries of `instances` whose `state` is not `closed`. The fragment goes to the instance the record names by its id or its title, and the skill says so before writing; when the record names none, it asks the person, with the domain bundle and each open instance as the choices. A record about both a unit of work and how such work is done is one fragment, in the instance. A closed instance is never a destination: a record that names only closed instances goes to the domain bundle with no question, linking each. Once an instance is chosen, the fragment, its log entry and its indexes are the instance's own. `okf-distill` lists the pending fragments by bundle, the domain bundle's and each open instance's, and distills each into the bundle that holds it. `okf-capture` settles a concept's bundle as `okf-fragment` does, from what the person asks or by asking, and writes it under the chosen instance's own `base/`. The three skills read the Domain Profile in force on the bundle chosen, once the destination is settled, so a local type is offered only after it: for an instance it is the domain bundle's chain, then the instance's own `base/profile.md` (OKF-STANDARD §2.2), and the log entry goes to the `log.md` of the bundle chosen.

`okf-init`, `okf-fragment`, `okf-capture`, `okf-distill` and `okf-review` get the id of the person at the keyboard by one rule ([ADR-0045](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md)): they propose a `human:` id the bundle already uses that equals the part of `git config user.email` before the `@` or `git config user.name` in kebab-case, else `git config user.name` in kebab-case, and ask the person where git gives nothing; the person confirms it once per session, and no `human:` id or placeholder is written before that. When the person confirms no id, the skill writes `okf-builder/<model>`, no `human:` id for them, and says so in its close ([the owner's answers](/fragments/2026-12-06-unconfirmed-id-answers.md)). The exception is `okf-distill`'s Closing mode, which needs the id of the person who approves the closing: with no id confirmed it says so, does not run `okf_close.py` and closes nothing (the same answers, "Cierre sin id"). `okf-live` and `okf-tickets` follow the rule through `okf-fragment`.

`okf-tickets` turns a delivery's handoff, a deliverable projection of an operational instance, into an epic and its tickets ([ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md)). It refuses a closed instance, a bundle that is not an instance and a projection that is not deliverable. The concepts the handoff cites from the instance's own `base/` are the work. A ref with `bundle` is named in each ticket as what to respect, and a ref to one of the instance's own projections as material to read; neither becomes a ticket. An open question it cites is a ticket of its own, and the tickets of the concepts that link it depend on it. The skill proposes and stops; the person approves all, part or none, and only then does the session create the approved items with whatever tracker tool it has, or hand the approved list over. It names no tracker, never reads or changes a ticket's state, and writes nothing under `base/`. In the instance it writes a link to the epic in `project.md`, one log entry and one fragment of the approved proposal. Three points follow [the owner's answers of 2026-12-29](/fragments/2026-12-29-okf-tickets-and-sdr-0031-answers.md):

* The fragment is written once with `distillation_status: distilled` and a ledger of one `tracker` row per ticket, so it never holds up the instance's closing and nothing edits it afterwards.
* An earlier version of the handoff is read as of that version entry's `commit`, through git; without git or the commit, the skill says so and stops. The latest version is read from the working tree.
* The fragment keeps each cited concept's sha256 at approval. A later run compares it with the file now, lists the existing tickets whose concept changed or left the handoff, and proposes only the new ones.

# Agent

`agents/knowledge-architect.md` is the [knowledge architect](/base/roles/knowledge-architect.md) as a plugin agent. It preloads all 13 skills, has no `tools` field, and its body names no Claude tools, so `just m365` can turn it into the M365 declarative agent, which carries the subset of at most 8 skills chosen in `build/m365-agent.json` ([ADR-0017](/base/decisions/architecture/ADR-0017-agent-skills-per-platform.md)).

# Dependencies

* [OKF scripts](/base/systems/scripts-okf.md)
* Manifest: `plugin/okf-builder/.claude-plugin/plugin.json` (semver version; `marketplace.json` at the repo root).

# Operation

* Runbooks: [Publish a version](/base/runbooks/release-version.md)
* Validation: `claude plugin validate plugin/okf-builder/.claude-plugin/plugin.json`
