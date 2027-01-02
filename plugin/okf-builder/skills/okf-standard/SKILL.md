---
name: okf-standard
description: 'Knowledge of the OKF standard (Google''s Open Knowledge Format v0.1 and v0.2), the differences between them, and the knowledge/3.0 profile for repos (three layers: fragments/, base/, projections/), with the older knowledge/2.0 profile it replaces. Load it when the user asks what OKF is, how to structure knowledge/, which fields the frontmatter carries, which type to use, how to write an ADR/runbook/metric in OKF, or when another okf-* skill needs the spec. Triggers: “OKF”, “open knowledge format”, “knowledge structure”, “knowledge/”, “OKF frontmatter”, “OKF bundle”, “OKF ADR template”, “OKF 0.1 vs 0.2”, “OKF version”.'
---

# OKF standard · knowledge profile

This skill is the source of truth for the standard inside the plugin. The other skills (`okf-init`, `okf-capture`, `okf-fragment`, `okf-distill`, `okf-review`, `okf-lint`, `okf-index`, `okf-ask`, `okf-migrate`, `okf-projection`, `okf-live`, `okf-tickets`) assume it.

## Operating summary (what to always keep in mind)

- A bundle = the `knowledge/` directory at the repo root. Only markdown + YAML frontmatter.
- Three layers: `fragments/` is the record (events as they happened, immutable after capture); `base/` is the knowledge (the typed directories, concepts in the present tense with their sources); `projections/` is what is derived from the base for a reader. `projections/` is not OKF: no OKF tool lints, indexes, reads as knowledge or writes concepts into it.
- Reserved files: `index.md` (listing per directory, no frontmatter except the root one with `okf_version` and `okf_profile`) and `log.md` (history, `## YYYY-MM-DD` dates, most recent first).
- Every non-reserved `.md` is a **concept**. The only required field: `type`.
- The profile also requires `generated: { by: <actor>, at: <ISO 8601> }` and the presence of `index.md`, `log.md` and `project.md` (`type: Project`).
- Actors: `human:<id>` · `process:<id>` · `<agent>/<version>`. When this plugin writes content it synthesizes itself, the actor in `generated.by` is `okf-builder/<model>`; content the person supplies or dictates is signed with the `human:<id>` they confirmed (ADR-0045). **Never** invent a `verified` with `human:`: the person adds it, or the agent does from that person's recorded answer to a question naming each concept and version (`okf-review`).
- Links between concepts: bundle-absolute `[x](/base/systems/x.md)`. Broken links = pending knowledge, not an error.
- Lifecycle: `status: draft|stable|deprecated` (absent ⇒ stable), `stale_after` an absolute instant. Never delete: deprecate and link to the replacement.
- Provenance: `sources[]` with a required `resource`, and an `id` if the body cites it with `[^id]`.

## Profile directory structure

```
knowledge/
  index.md  log.md  project.md  conflict-log.md
  fragments/
  base/
    profile.md
    architecture/  decisions/ (architecture/)  domain/  systems/  apis/  data/
    metrics/  computations/  runbooks/  playbooks/  policies/  references/
    questions/
  projections/
```

The root holds only `index.md`, `log.md`, `project.md`, `conflict-log.md` (created with the first conflict) and the three layers. Concepts live in `base/` (at any depth) and `fragments/`, never at the root or in `projections/`. All typed directories are optional; each OKF directory has its own `index.md`, and `projections/` has none. The root `index.md` lists `fragments/` and `base/`; `base/index.md` lists the typed directories and `base/profile.md`, the bundle's optional Domain Profile. `base/` may be organised by type, as above, or by domain: the directory of each type is a default, and the Domain Profile's `families` say what each directory holds.

## `type` vocabulary → directory → template

| type | directory | template |
|---|---|---|
| Project | root | `<skills>/okf-standard/templates/project.md` |
| Architecture View | base/architecture/ | `<skills>/okf-standard/templates/architecture-view.md` |
| Decision | base/decisions/ (`DEC-NNNN-slug.md`) | `<skills>/okf-standard/templates/decision.md` |
| Architecture Decision | base/decisions/architecture/ (`ADR-NNNN-slug.md`) | `<skills>/okf-standard/templates/adr.md` |
| Term / Glossary | base/domain/ | `<skills>/okf-standard/templates/term.md` |
| System | base/systems/ | `<skills>/okf-standard/templates/system.md` |
| API | base/apis/ | `<skills>/okf-standard/templates/api.md` |
| Table / Dataset | base/data/ | `<skills>/okf-standard/templates/table.md` |
| Metric | base/metrics/ | `<skills>/okf-standard/templates/metric.md` |
| Attested Computation | base/computations/ | `<skills>/okf-standard/templates/computation.md` |
| Runbook | base/runbooks/ | `<skills>/okf-standard/templates/runbook.md` |
| Playbook | base/playbooks/ | `<skills>/okf-standard/templates/playbook.md` |
| Policy | base/policies/ | `<skills>/okf-standard/templates/policy.md` |
| Reference | base/references/ | `<skills>/okf-standard/templates/reference.md` |
| Open Question | base/questions/ | `<skills>/okf-standard/templates/open-question.md` |
| Knowledge Fragment | fragments/ (`YYYY-MM-DD-slug.md`) | `<skills>/okf-standard/templates/fragment.md`; `<skills>/okf-standard/templates/decision-fragment.md` for a decision |
| Conflict Log | root (`conflict-log.md`, created with the first conflict) | `<skills>/okf-standard/templates/conflict-log.md` |
| Domain Profile | `base/profile.md` (at most one per bundle, nowhere else) | `<skills>/okf-standard/templates/domain-profile.md` |

A type the bundle's Domain Profile declares is as valid as these; a concept of a type nobody declares is tolerated.

The templates use `{{name}}` placeholders; replace all of them before saving. If a placeholder doesn't apply, remove the line rather than leaving it empty.

## Where to read the Domain Profile

What is in force for a concept is the built-in Domain Profile, `<skills>/okf-standard/profiles/knowledge-3.0.md` (the types above with their usual directory, their fields, and the code and level lint reports for each breach; it changes only with the standard), then each profile the bundle's `base/profile.md` lists in `extends`, in order, then `base/profile.md` itself: its `types`, then its `families` for the concept's directory, then its `by_type` for the concept's type. Read `base/profile.md` before choosing a type or writing a key, resolve its `aliases` to the names they stand for, and never relax an enum, a level or a rule to make a concept pass: raise the friction to the person. A `profile.md` in a knowledge/2.0 bundle is ignored. Keys, composition rules and codes: `references/OKF-STANDARD.md` §4.1.

## Versions: v0.2 (default) and v0.1

- A bundle is **0.1** if its root `index.md` declares `okf_version: "0.1"`, or if its concepts use `timestamp` / `# Citations` without any 0.2 key. It is **0.2** in every other case.
- Two breaking changes: `timestamp` → `generated: { by, at }` and `# Citations` (body, `[n] [title](url)` or `- url`) → `sources[]` (frontmatter) + `[^id]` footnotes. Everything else in 0.2 (`verified`, `status`, `stale_after`, actors, Attested Computation, required offset in dates) is additive.
- **Always write in the bundle's version.** In a 0.1 bundle: `timestamp` instead of `generated`, citations under `# Citations`, no `status`/`verified`/`stale_after`. The templates are 0.2; for a 0.1 bundle fill in the template and run `okf_migrate.py --to 0.1 --file <path>`.
- A 0.2 consumer reads 0.1 (falling back to `timestamp` and `# Citations`); a 0.1 consumer reads 0.2 by ignoring unknown keys. Never mix forms in one bundle.
- Full matrix, mapping rules and exchange policy: `references/OKF-COMPATIBILITY.md`. Migration: the `okf-migrate` skill.

## Profiles: knowledge/3.0 (default) and knowledge/2.0

- A bundle's profile is `okf_profile` in the root `index.md`; a bundle without one is knowledge/2.0. `okf-init` writes only 3.0 bundles.
- knowledge/2.0 is the older profile: the typed directories sit at the root (`decisions/`, bundle paths `/decisions/x.md`) and there is no `base/`. `okf-lint` still validates it and prints a notice that the profile is outdated, which is neither a warning nor an error.
- **Always write in the bundle's profile layout**, and never mix layouts: in a 2.0 bundle drop the `base/` prefix from every directory and bundle path, and offer the migration to 3.0 (`okf-migrate` skill, `--profile knowledge/3.0`), which runs only after the person confirms.
- The profile and the OKF version are independent: migrating one never changes the other.

## Where everything is (`<skills>` convention)

`<skills>` = the directory that holds the `okf-*` skills (the parent of this skill). This skill carries the scripts and templates the others use:

```
<skills>/okf-standard/scripts/okf_init.py | okf_lint.py | okf_profile.py | okf_index.py | okf_migrate.py | okf_audit.py | okf_close.py | okf_projection.py | okf_obsidian.py | okf_common.py
<skills>/okf-standard/templates/*.md
<skills>/okf-standard/profiles/knowledge-3.0.md       # the built-in Domain Profile; okf_lint.py --profiles lists it as "built-in"
<skills>/okf-standard/references/OKF-STANDARD.md | OKF-WRITING-GUIDE.md | OKF-COMPATIBILITY.md | OKF-SPEC-v0.1.md | OKF-SPEC-v0.2.md
```

Python ≥ 3.9 and PyYAML; run with `uv run`, which installs PyYAML, or with `python3` where PyYAML is installed. If the environment cannot run scripts (for example some M365 agents), apply the rules by hand from `references/` and say so.

## When to read the references

- Detailed profile questions (naming rules, lifecycle, conformance): read `references/OKF-STANDARD.md`.
- Spec questions (sources, verified, Attested Computation, conformance §11): read `references/OKF-SPEC-v0.2.md`; for older bundles, `references/OKF-SPEC-v0.1.md`. These are verbatim copies of Google's spec, licensed under `references/OKF-SPEC-LICENSE.md`.
- Differences between versions and field mapping: `references/OKF-COMPATIBILITY.md`.
- How to write a concept (what each section holds, the eight style rules, the notes of each template): read `references/OKF-WRITING-GUIDE.md`.

## Concept writing rules

1. `description`: one sentence, no redundant final period, useful out of context (it appears in indexes and search tools).
2. Structured body: tables and lists before prose. The headings `# Schema`, `# Examples`, `# Computation` have a conventional meaning.
3. One concept = one unit of knowledge. If a document covers three metrics, they are three concepts linked from one narrative concept.
4. Cite external sources with `sources[]` + a footnote; don't copy external text verbatim.
5. On create or change: an entry in `log.md` (root and, if there is one, the directory's) and regenerate `index.md` (`okf-index`).
