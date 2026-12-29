---
name: okf-tickets
description: Proposes an epic and its tickets from a delivery's handoff, creates them in the team's tracker only after a person approves, and keeps the approved proposal in the delivery. Use when the user says “propose tickets from this handoff”, “turn this delivery into tracker work” or “okf tickets”.
---

# okf-tickets

> **Paths.** `<skills>` is the directory that holds the `okf-*` skills (the parent of this skill): `${CLAUDE_PLUGIN_ROOT}/skills` in the Claude plugin; `.claude/skills`, `.agents/skills`, `.github/skills` or `.gemini/skills` in a repo. The scripts live in `<skills>/okf-standard/scripts/` and the templates in `<skills>/okf-standard/templates/`. Without uv, `python3` works if PyYAML is installed.

Turns a delivery's handoff into an epic and its tickets in the team's tracker. The handoff is a deliverable projection of an operational instance: the concepts it cites from the instance's own `base/` are the work. The skill proposes, the person approves, and only then does the session create anything. Create nothing in the tracker before the person approves the proposal.

This skill names no tracker and no command of one. The session creates the items with whatever tracker tool it has; where it has none, it hands the person the approved list to file. The knowledge holds what and why, the tracker who does what and its status: the base never copies a ticket, and nothing is written under `base/`.

## The person at the keyboard

Who approved is written as the id of the person at the keyboard, by the rule of the section of the same name in `okf-fragment` (ADR-0045): proposed from git or the bundle's ids, confirmed by the person once per session, and an id confirmed earlier in the session is used again with no new question. When the person confirms no id, no `human:` id is written for them, and the log entry and the record say the approval is not signed with their id.

## Steps

1. **Find the instance and the handoff.** The bundle is an operational instance: its root `index.md` has a `kind`. Read its `state` there.
   - **Refuse**, writing nothing and saying why, when the bundle is not an operational instance (its root `index.md` has no `kind`); when its root `index.md` says `state: closed` (a closed instance is frozen and nothing in it is edited); or when the projection the person names is not `lifecycle: deliverable` in its `projection.yaml`, or has no `versions` entry.
   - Run `uv run "<skills>/okf-standard/scripts/okf_projection.py" <instance> --json`. A finding of level error for that projection stops the run: name it and write nothing. A finding of level warning for it is shown above the proposal.
2. **Settle the version.** The version is the one the person names, the latest entry of `versions` by default.
   - **The latest version**: read `projection.yaml` and each cited concept from the working tree.
   - **An earlier version**: read `projection.yaml` and each cited concept as of that entry's `commit`, through git (`git show <commit>:<path>`). Where the session has no git, or the commit is not found, say so and stop, creating and writing nothing.
3. **Sort the refs** of that version's `projection.yaml` into three kinds. No concept type is assumed: the kind of a ref says what it is.
   - **The work**: a ref without `bundle` whose path is under `/base/`.
   - **What to respect**: a ref with `bundle` (SDR-0031), named in each ticket by its parent and path. A ref with bundle is what the work must respect: it never becomes a ticket.
   - **What to read**: a ref without `bundle` whose path is under `/projections/`. It is material the tickets name to read, never a ticket; do not open it to find more concepts.
   - With no ref of the first kind, say there is no work to ticket in this handoff and stop, writing nothing.
4. **Hash each concept of the work**: its sha256, of the bytes read in step 2 (the file at the version's commit for an earlier version, the working-tree file for the latest), with `shasum -a 256 <file>`, or `python3 -c "import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" <file>`. These are the hashes recorded at approval (step 9) and compared by a later run (step 10).
5. **Open questions.** A concept of the work with `type: Open Question` and `question_status: open` is a ticket of its own, marked as needing a person's answer. The ticket of every concept of the work that links that question depends on it: a concept links it when its frontmatter (a `sources` entry or any other key) or its body names the question's bundle path. Say that the answer is captured with `okf-fragment` in the instance, as any other record of the delivery.
6. **Propose and stop.** One epic for the delivery, titled from the instance's `project.md` (its id and title), and its children with their dependencies. Group the concepts of the work into tickets. Each ticket has:
   - a title and a text;
   - the bundle path of every concept it covers;
   - the handoff's slug and version;
   - the parent concepts to respect, by their parent and path;
   - the own projections to read, by path;
   - the tickets it depends on.

   Show it as one table, with any warning of step 1 above it. Then stop for the person's answer, with a structured question where the host has one: they approve all of it, part of it, or none. A person may approve part; only that part goes on. When they approve nothing, write nothing.
7. **Create what was approved.** After approval, the session creates the epic, the approved children and their dependencies in the team's tracker with whatever tool it has, and reports each id the tracker returns. A dependency on a ticket not approved is left out and said so. With no tracker tool, hand the person the approved list, in the order to file it with its dependencies, and say that it was handed over and nothing was created.
8. **Write in the instance**, after the creation or the hand-over, and nothing under `base/`:
   - **`project.md`**: a link to the epic. When the list was handed over, a line saying the list for the handoff's slug and version was handed over to be filed, with no link invented.
   - **The fragment** (step 9).
   - **`log.md`**: exactly one entry under today's date, the fragment's `* **Creation**: ...` entry of `okf-fragment` step 7, linking the fragment by its bundle path and naming the handoff's slug and version and who approved. The link added to `project.md` gets no entry of its own. Where the instance's `fragments/` has its own `log.md`, `okf-fragment` step 7 adds the same entry there.
9. **The fragment** of the approved proposal, written in the instance's `fragments/` with `okf-fragment`'s steps except its status:
   - `distillation_status: distilled`, tag `ticket-proposal`, `generated.by` `okf-builder/<model>` (Claude writes the record of its own session), `generated.at` from the clock (`date -u +%Y-%m-%dT%H:%M:%SZ`), never typed.
   - `occurred_at`: the time of the approval. `origin`: the session in which the person approved the proposal for the handoff's slug and version. `participants`: who approved (their `human:` id; none when they confirmed no id) and `okf-builder/<model>`.
   - The file `fragments/YYYY-MM-DD-tickets-<slug>-v<version>.md`, with the date of the approval; if it exists, choose another slug.
   - Its `# Record`, above the first heading: the handoff's bundle path and version, who approved, and the epic's id or link (or that the list was handed over). Then one `##` heading per approved ticket, titled with that ticket's title exactly, holding the id the tracker returned (or that it was handed over), each cited concept's bundle path with its sha256 of step 4, the parent concepts to respect, the own projections to read and the tickets it depends on. The record has no other `##` heading.
   - Its `# Distillation` holds the ledger: one row per ticket, Item the ticket's title, Kind `—`, Outcome `not distilled`, Concept `tracker`.
   - Nothing edits this fragment afterwards.

   Then run `okf-index` and `okf-lint` on the instance, as after any change, and fix any error before finishing.
10. **A later run.** When the instance holds a fragment tagged `ticket-proposal` whose record names the same projection, read the newest one and propose only the difference with the version now named:
    - a new ticket for each concept of the work the earlier record does not hold, with steps 5 and 6 as above;
    - a list of the existing tickets, by the id recorded (or by title when the list was handed over), whose concept's sha256 differs from the one recorded or whose concept left the refs, for the person to update or close in the tracker.

    Create only the new ones, after approval, and write a new fragment holding the whole proposal as it now stands: the tickets recorded earlier with their ids, and the new ones. Where the session cannot hash a file, say it cannot tell what changed and list every existing ticket for the person to check.

## Never

Never read, sync or change a ticket's state: a delivery closes by distilling. The skill closes, reopens or unblocks no ticket, and writes nothing under `base/` and nothing in a closed instance.
