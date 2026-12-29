---
type: System
title: Platform package exporters
description: build/export_copilot.py and build/export_m365.py generate the platform packages of the skills for other repos and for Microsoft 365 Copilot.
resource: /build
tags: [system, exporters, m365, copilot]
status: stable
owner: human:jisequilla
runtime: python3
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-29T10:22:35Z }
verified: [{ by: human:jisequilla, at: 2026-11-09T10:56:45Z }, { by: human:jisequilla, at: 2026-11-14T13:20:25Z }, { by: human:jisequilla, at: 2026-11-14T17:41:18Z }, { by: human:jisequilla, at: 2026-11-30T23:27:28Z }, { by: human:jisequilla, at: 2026-12-05T00:44:08Z }, { by: human:jisequilla, at: 2026-12-05T13:00:43Z }, { by: human:jisequilla, at: 2026-12-29T10:27:26Z }]
---

# Responsibility

| Exporter | Output | For |
|---|---|---|
| export_copilot.py | `dist/copilot/.github/skills`, `.github/agents/okf.agent.md`, `AGENTS.okf.md` | Vendoring skills into another repo (Copilot, Claude, Gemini) |
| export_m365.py | `dist/m365/okf-builder-m365.zip` (manifest v1.28) and `dist/m365/skills/*.zip` | M365 Cowork plugin and per-skill upload in Copilot Studio / Agent Builder |
| export_m365.py | `dist/m365/okf-knowledge-architect-m365.zip` (manifest v1.28 + declarative agent v1.9) | The [knowledge architect](/base/roles/knowledge-architect.md) as an M365 declarative agent |

# Applicable rules

- They replace the `<skills>/` convention with the concrete path of the target.
- M365: each skill is self-contained and gets only the scripts and templates it uses (`NEEDS` table), to respect the limit of 20 companion files: `okf-init` the templates `okf_init.py` renders; `okf-capture` the 15 concept templates; `okf-fragment` `fragment.md`; `okf-distill` the concept templates except `decision.md` (14) and `conflict-log.md`; `okf-review` no templates; `okf-tickets` none at all (0 companions), its copy pointing to `okf-projection`'s `okf_projection.py` through `SCRIPT_HOMES`. The M365 okf-standard keeps only `references/`, and its template table says each template is carried by the skill that writes that type. A template only one skill ships is named in `TEMPLATE_HOMES`, as `SCRIPT_HOMES` does for a script: `decision.md` goes in `okf-capture`, and the text of `okf-distill` and the Decision row of that table point to `okf-capture`'s copy. They add `license`/`metadata` and an environment note that matches what the skill ships, and the build fails if a skill's text names a script or template its copy does not carry. `okf-capture` and `okf-distill` both sit at the limit, and the `m365` step of `just test` checks that each carries exactly 20: a new template needs room made first.
- The knowledge-architect agent package is generated from `plugin/okf-builder/agents/knowledge-architect.md`: the body becomes `instructions`, and `build/m365-agent.json` gives the `agent_skills` and the conversation starters ([ADR-0017](/base/decisions/architecture/ADR-0017-agent-skills-per-platform.md)). Each configured skill is copied into the package, because `agent_skills` must point inside the same app package and an app carries one declarative agent. The exporter fails if the body passes 8,000 characters, or if the configured skills are empty, pass 8, repeat a skill, or name one the Claude agent does not list or the plugin does not have. It leaves out `okf-standard`, so the package holds no `OKF-WRITING-GUIDE.md`: the exporter rewrites each mention of the guide in its copies of `okf-capture`, `okf-distill` and `okf-review` and in each template's pointer line, adds the guide's eight style rules to `okf-capture` under its step 4, read from the guide's section 2 at export, and fails when any file of the package still names the guide. It is a separate package with no app-level `agentSkills`, so it cannot break the Cowork plugin; whether one package can carry both is untested.
- The M365 manifests use stable GUIDs (uuid5 of the repo URL, one per package).
- The `tickets` step of `just test` checks `okf-tickets` ([ADR-0046](/base/decisions/architecture/ADR-0046-okf-tickets.md)): its three fixed sentences once each in the source, the Copilot pack, the Cowork package and its standalone zip; no tracker named in the source; listed in the Claude agent's skills, and neither among the Microsoft 365 agent's skills nor named in its instructions; and the M365 export printing `skill okf-tickets: 0 companions`.
- The `copilot` step of `just test` exports the Copilot pack and checks that it carries every skill and that the `@okf` agent names each one; `build/check_skills.py` checks each `SKILL.md`, in the plugin and in the pack: frontmatter that parses and holds `name` and `description`, `name` equal to its directory, in lowercase letters, digits and hyphens, within 64 characters, and a `description` within 1,024 characters (1,536 with the name), written in the third person outside trigger phrases quoted with curly quotes (“what do we know about…” is the user's words), holding no angle bracket (`<`, `>`), which a harness may read as an XML tag, while the body may hold them, and no straight double quote (`"`), which a harness may pass to the model as `&quot;`, so trigger phrases are quoted with “ ”; the parsed value is checked, so the delimiters of a double-quoted YAML scalar do not count.

# Operation

* [Export and deliver platform packages](/base/runbooks/export-projections.md)
* Decision: [ADR-0007](/base/decisions/architecture/ADR-0007-single-source-and-projections.md)
