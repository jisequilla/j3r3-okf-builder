---
type: Knowledge Fragment
title: 2026-12-29 · Value aliases of null, a date, a list or a map in the Obsidian views, the owner's answers
description: The structured questions of 2026-12-24 and 2026-12-29 in the router session on how okf_obsidian.py writes a value alias whose value is null, a date, a list or a map into the Bases views, with every option offered and the owner's answers, and how the expressions were checked in Obsidian.
tags: [fragment, scripts, obsidian, profile]
status: draft
occurred_at: 2026-12-29
origin: Claude Code session in this repository (okf-router-session); the tracker records okf-zvn.1 and okf-zvn.7
participants: [human:jisequilla, okf-builder/claude-fable-5-2]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-29T13:52:11Z }
---

# Record

The router asked these questions in the router session for tracker item okf-zvn.1, and copied their text into the description of tracker item okf-zvn.7; the text below is copied from it. Q1 was asked on 2026-12-24, Q2 and Q3 on 2026-12-29. All are single-select. "(Recommended)" is part of the label as shown.

Q1 (2026-12-24). Header "Value alias".
Question: "okf-zvn.1: how should the Obsidian views handle a value alias whose value is null, a date, a list or a map? Today they are written as Python text (null becomes "None"), which never matches. The profile validator accepts such values and lint reads them correctly. No profile in this repo uses one. The second defect in this bead, impossible dates, is already fixed on main (commit 2673060)."

- "Warn and leave out (Recommended)": "The views keep supporting text, true/false and numbers; for any other value the script writes no formula branch for that alias and prints a warning naming it. One small ticket, provable by tests alone. Right because I could not confirm from Obsidian's documentation how Bases compares null or a date, so nothing is guessed."
- "Support them, test in Obsidian": "First an experiment in a real vault finds the Bases expression that matches null and a date, then the ticket writes those. Costs you opening a vault and reading results before the ticket exists, and my review opens it again. Right if you expect profiles to alias null or dates soon."
- "Take it out of 0.11.0": "Close okf-zvn.1 and leave the item in okf-197 for later; the release train loses one ticket. Costs nothing now, and the views stay silently wrong for such an alias. Right if an edge no profile uses should not delay the release."

Answer: "Support them, test in Obsidian".

Q2 (2026-12-29). Header "Null".
Question: "okf-zvn.1, null: in Obsidian `note["x"] == null` is true when x is empty or the word null, and also when the note has no x at all. Lint matches a `from: { x: null }` alias only when the key is present. What do the views write for a null in an alias's `from`?"

- "`== null`, difference noted (Recommended)": "The views write `note["x"] == null`. A note without the key is then read by the view as matching the alias, where lint does not. The ticket says so in the script's docstring and the test names it. Simple, and a null alias is rare. Cost: one known case where a view and lint disagree."
- "Probe for a presence test first": "I run a second probe (for instance whether `file.properties` or a keys list tells an absent key from an empty one) and the ticket uses it if one exists. The view then matches lint exactly. Cost: another probe round in your vault before the ticket, and a longer expression."

Answer: "`== null`, difference noted (Recommended)".

Q3 (2026-12-29). Header "Map".
Question: "okf-zvn.1, map: a map's toString() prints compact JSON in Obsidian ({"k":"v"}). On 2026-12-24 you chose to support null, date, list and map once tested. What do the views write for a map value?"

- "Not supported, said aloud (Recommended)": "okf_obsidian.py writes no test for an alias whose `from` holds a map: it prints one line naming the alias and the views ignore it. Null, date, datetime and list are supported. A map as an alias value is the least likely case and a JSON-text comparison breaks on key order or spacing. Cost: narrower than your first answer."
- "Compare its JSON text": "The views write `note["x"].toString() == "{...}"` with the map as compact JSON in the order the profile writes it. Keeps your first answer whole. Cost: it matches only when the note writes the keys in the same order, and I could not probe nested values."

Answer: "Not supported, said aloud (Recommended)".

Not a question: the router read the expressions in Obsidian 1.16.2 through the Obsidian CLI, in a temporary folder of the owner's vault, on the owner's answers "Yes, in Second Brain (Recommended)" and "Yes, same route (Recommended)"; the results are in okf-zvn.1's comments and in the two verdict comments of pull request #201. Testing a null on each name of a key with local names came from the router's review of pull request #201, not from a question: the router took it as within the answer to Q2 and recorded it on okf-zvn.1, the worker session told the owner, and the owner had the fix round run and merged pull request #201 with it.

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Q1: null, a date and a list get Bases expressions found in Obsidian | — | applied | [OKF scripts](/base/systems/scripts-okf.md) |
| Q2: a null is tested with `== null`, also true for a note without the key, a difference from lint | — | applied | [OKF scripts](/base/systems/scripts-okf.md) |
| Q3: a value alias holding a map is written into no formula and named in one stderr line | — | applied | [OKF scripts](/base/systems/scripts-okf.md) |
| Not a question: the expressions read in Obsidian 1.16.2, and a null on a key with local names tested on each name | — | applied | [OKF scripts](/base/systems/scripts-okf.md) |
