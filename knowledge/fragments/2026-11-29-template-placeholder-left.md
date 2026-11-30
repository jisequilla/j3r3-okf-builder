---
type: Knowledge Fragment
title: 2026-11-29 · A template placeholder left in a concept's body, the owner's four answers
description: The four structured questions of 2026-11-29 on a template placeholder left in a concept's body, which no lint finding reports when its section also holds content, and on the line '...[^original]' of the reference template, with every option offered and the owner's answers, distilled into SDR-0029.
tags: [fragment, standard, lint, templates]
status: draft
occurred_at: 2026-11-29T22:00:09Z
origin: Claude Code session okf-router-session in this repository (session d94dbbb6), on 2026-11-29; the tracker records okf-eb5.5 (nit 4) and okf-eb5.6
participants: [human:jisequilla, okf-builder/claude-fable-5-2]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "f3928302d42653023c52bb45afc8d4e2e9675728" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-11-30T22:30:36Z }
sources:
  - { id: original, resource: plugin/okf-builder/skills/okf-standard/templates/reference.md, title: "The reference template, whose Summary holds the line '...' with the footnote mark original that Q3 quotes" }
---

# Record

The review of pull request #143 (tracker item okf-eb5.5, nit 4) found that a section note left in a section that also holds content, such as a decision's Alternatives considered with its table row, and the pointer line to the writing guide left before the first heading, draw no lint finding. A second case joined it: the reference template's Summary keeps a line `...[^original]` under its note, which lint reads as content.

Two dialogs in the router session, each question single-select. "(Recommended)" is part of the label as shown. The text below is copied from the session's transcript. The owner added no notes to any answer.

**Dialog 1**, asked 2026-11-29T21:53:38Z, answered 21:54:04Z.

It held two questions; the second, header "M365 agent", was okf-eb5.5 nit 5 and is not part of this record.

Q1, header "Left notes":

> okf-eb5.5 nit 4: a section note left unfilled inside a table (Alternatives considered), and the pointer line to the guide left in a concept, draw no lint finding. SDR-0028 decision 6 says no lint rule enforces the writing rules. What should happen with it?

- "Lint warns on a left {{ (Recommended)": "A leftover template placeholder is not a writing rule, it is an unfilled template. I open a separate ticket, kind c, settled with you first: a lint warning when a concept's body still holds a {{...}} line. It changes what lint reports on existing bundles, so it needs its own decision or an amendment. Out of okf-eb5.5."
- "Drop it": "Recorded as information only, as SDR-0028 decision 6 stands: the owner sees a left note when verifying. Nit 4 is closed with no change."

The owner's answer: "Lint warns on a left {{ (Recommended)".

**Dialog 2**, asked 2026-11-29T21:58:48Z, answered 22:00:09Z.

Q2, header "What fires":

> okf-eb5.6: lint already knows a placeholder line (a line, list item or table row that is wholly {{...}}; one inside backticks or after $ is content) and warns SECTION_EMPTY only when a whole section holds nothing else. Which left placeholders should the new warning, PLACEHOLDER_LEFT, report?

- "Any placeholder line in a body (Recommended)": "Every {{...}} placeholder line in the body of any concept or reserved file, in a section that also has content, in a table row, or before the first heading (the pointer to the guide). One warning per line, naming the line. Fragments included. Text such as `owner: team:{{team}}` inside backticks stays content, so this repository's own decisions about templates do not fire."
- "Only the guide's pointer and notes": "Only a line whose text is one of the guide's notes or the pointer line. Narrower: an ordinary {{field}} left among content stays silent, and lint would have to carry the guide's text."
- "Body and frontmatter": "As the first option, and also a frontmatter value still holding {{...}}, such as title: {{title}}. Wider: some of those already fail other rules (BAD_ISO for a date), so a concept can get two findings for one mistake."

The owner's answer: "Any placeholder line in a body (Recommended)".

Q3, header "Reference":

> reference.md's Summary keeps a '...[^original]' line under its note. Lint reads a list item '...' as placeholder text, but this plain line as content, so a Reference left unfilled there gets no finding. How should it be handled?

- "Lint reads it as unfilled (Recommended)": "A line whose text is only '...' followed by footnote marks counts as placeholder text, so SECTION_EMPTY fires on a Summary left at '...[^original]'. The template does not change."
- "Change the template": "The line leaves reference.md; the Summary note already says 'with the footnote to the original', and the footnote's definition stays at the foot. Lint does not change for it. The note's 'stays under it' text changes, in the template, copy and guide."
- "Leave it": "No change: the owner sees it when verifying."

The owner's answer: "Change the template".

Q4, header "Record":

> This changes the standard's table of lint findings, and SDR-0028 decision 6 says no lint rule enforces the writing rules. A new warning is not breaking under DEC-0005, so the build is a feat: PR. How should the decision be recorded before the build?

- "A new short SDR (Recommended)": "SDR-0029, from a fragment of your answers: lint reports template text left in a concept; it stands beside SDR-0028, whose decision 6 keeps holding for the writing rules themselves. You verify it, then the code follows as its own ticket. Two tickets: the decision, then the build."
- "No decision, the ticket only": "SECTION_EMPTY itself has no decision in the knowledge base. Your answers stay in the tracker; one ticket builds the warning and the standard's row. Faster, but a reader of SDR-0028 decision 6 finds a lint rule nothing explains."

The owner's answer: "A new short SDR (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Q1, Q2 and Q4: a warning on a placeholder line left in a body, recorded in a new SDR | — | added | [SDR-0029](/base/decisions/standard/SDR-0029-placeholder-left.md) |
| Q3: the reference template's line of three dots leaves the template | action item | tracker item okf-eb5.8, part C | [SDR-0029](/base/decisions/standard/SDR-0029-placeholder-left.md) |
