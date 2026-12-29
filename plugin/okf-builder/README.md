# okf-builder

A Claude Code / Cowork plugin that manages a project's knowledge as an **OKF bundle** (Open Knowledge Format v0.2, Google) inside `knowledge/` in each repository.

## Skills

| Skill | What it does |
|---|---|
| `okf-standard` | Knowledge of the standard and the `knowledge/3.0` profile; concept templates. |
| `okf-init` | Creates the `knowledge/` structure in the current repo; also opens an operational instance (request, incident, release) in its kind's directory. |
| `okf-capture` | Adds a concept (decision, ADR, runbook, system, API, table, metric, term, policy…) with its template, log and index. |
| `okf-fragment` | Captures a meeting, transcript, chat or slide deck as a knowledge fragment, recorded as it happened. |
| `okf-distill` | Proposes what one fragment changes in the bundle (additions, confirmations, updates, refutations, conflicts) and applies only what the person approves; also closes an operational instance into its parent through `okf_close.py` (not in the Microsoft 365 package). |
| `okf-review` | The double check: changes since the last review, open conflicts and unverified drafts; records the person's decision on each conflict, and each person's verification from a structured question or from a round on the Knowledge Viewer, a review page built and checked with `okf_viewer.py` (not in the Microsoft 365 package or the Copilot pack). |
| `okf-lint` | Validates conformance with the spec and the profile. |
| `okf-index` | Regenerates the `index.md` files from the frontmatter. |
| `okf-ask` | Answers questions about the project by navigating the bundle and citing sources and trust level. |
| `okf-migrate` | Detects the OKF version and migrates 0.1 ↔ 0.2 (with `--out` to export downgraded copies). |
| `okf-projection` | Creates, checks, refreshes and renders the projections in `projections/`; applies a refresh only after the person approves and runs a render only when asked. |
| `okf-live` | Follows an event in progress one batch at a time, the person confirming or correcting each item; writes nothing until the event ends, then, with consent asked again, one fragment through `okf-fragment`, and stops before distilling. |
| `okf-tickets` | Proposes an epic and its tickets from a delivery's handoff, the concepts it cites from the instance's own base, with its parent refs to respect and its own projections to read; creates them in the team's tracker only after the person approves, or hands the list over, and keeps the approved proposal as a fragment of the instance; never reads or changes a ticket's state. |

## Scripts (Python ≥ 3.9 and PyYAML; run with `uv run`)

In `skills/okf-standard/scripts/` (the skills reference them as `<skills>/okf-standard/scripts/`):

```
okf_init.py   --root . --title "…" --description "…" --actor human:<id>
okf_lint.py   [knowledge] [--json] [--strict] [--no-profile]
okf_index.py  [knowledge] [--check] [--dir sub]
okf_migrate.py [knowledge] --to 0.2|0.1 [--actor A] [--keep-extensions] [--out DIR] [--dry-run] [--file rel.md]
okf_projection.py [knowledge] [--json] [--strict] [--run-render] [--record-hashes SLUG]
okf_obsidian.py knowledge [--force]
```

They can be copied into `tools/okf/` of any repo for CI; the CI job needs uv (for example `astral-sh/setup-uv`) or PyYAML.

## Standard

`skills/okf-standard/references/OKF-STANDARD.md` defines the profile; `OKF-WRITING-GUIDE.md` says how a concept is written; `OKF-COMPATIBILITY.md` holds the v0.1↔v0.2 matrix. Original specs in `references/OKF-SPEC-v0.1.md` and `OKF-SPEC-v0.2.md` (Apache-2.0, GoogleCloudPlatform/knowledge-catalog).
