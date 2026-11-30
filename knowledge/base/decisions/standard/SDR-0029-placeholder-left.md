---
type: Standard Decision
title: "SDR-0029: Lint warns PLACEHOLDER_LEFT on each template placeholder line left in a concept's body, and the reference template's Summary drops its line of three dots"
description: A new lint warning, PLACEHOLDER_LEFT in the okf-profile group, reports each body line that is wholly a {{...}} template placeholder, in any concept or reserved file, fragments included, one finding per line naming it, unless the line's section already draws SECTION_EMPTY; it reports an unfilled template, not how a concept is written, so SDR-0028 decision 6 stands; the reference template's Summary loses its line of three dots and a footnote mark.
tags: [decision, standard, lint, templates]
status: stable
decision_id: SDR-0029
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-11-30T22:30:36Z }
verified: [{ by: human:jisequilla, at: 2026-11-30T22:41:09Z }]
sources:
  - { id: fragment, resource: /fragments/2026-11-29-template-placeholder-left.md, title: "2026-11-29 · A template placeholder left in a concept's body, the owner's four answers" }
  - { id: sdr-0028, resource: /base/decisions/standard/SDR-0028-how-a-concept-is-written.md }
  - { id: dec-0005, resource: /base/decisions/DEC-0005-release-please.md }
---

# Context

Since SDR-0028, every concept template carries a pointer line to the writing guide before its first heading and a note in each section, written as `{{...}}` placeholders for the writer to replace. Lint reports placeholder text only through SECTION_EMPTY, when a whole section holds nothing else. So a note left in a section that also has content, and the pointer line, which sits in no section, pass lint, and the person who verifies the concept has to spot them. A left placeholder is an unfilled template, not a breach of a writing rule[^fragment].

**Worked example.** A decision written from the template keeps its pointer line on line 15 and the Alternatives considered note on line 27, above a filled table row:

```
15  {{How to write this concept: OKF-WRITING-GUIDE.md, in the okf-standard skill's references. Delete this line.}}
...
25  # Alternatives considered
26
27  {{One row per option really weighed, with the reason it lost in a phrase.}}
28
29  | Alternative | Pros | Cons | Reason rejected |
30  |---|---|---|---|
31  | Every hour | Fresher data | Overloads the ledger | Peak load |
```

Before, `okf_lint.py knowledge --strict` on that bundle reports `0 errors · 0 warnings`. After, it reports two warnings, one per line, in this shape (the message text is settled by the build):

```
WARN  PLACEHOLDER_LEFT  base/decisions/DEC-0001-keep-exports-daily.md: line 15 is template placeholder text left unfilled ...
WARN  PLACEHOLDER_LEFT  base/decisions/DEC-0001-keep-exports-daily.md: line 27 is template placeholder text left unfilled ...
```

# Decision

1. Lint reports a new warning, PLACEHOLDER_LEFT, in the okf-profile group, like SECTION_EMPTY.
2. It fires on each body line that is wholly a `{{...}}` placeholder: a line, a list item, or a table row whose cells after the first are all empty or placeholders.
3. It reads the body of every concept and reserved file lint reads, fragments included, and never the frontmatter.
4. A placeholder inside a code fence, an HTML comment or a backtick span, or after `$`, is content and does not fire.
5. Each line draws one finding, which names the line.
6. A line in a section that already draws SECTION_EMPTY does not also draw PLACEHOLDER_LEFT; the list items `- ...` and `- <text>: ...` stay with SECTION_EMPTY only.
7. PLACEHOLDER_LEFT is a warning, so it is not a breaking change under DEC-0005; `--strict` fails on it as on any warning.
8. SDR-0028 is not superseded: its decision 6 still holds for the writing rules, and PLACEHOLDER_LEFT reports an unfilled template, not how a concept is written.
9. The reference template's Summary loses the line under its note, three dots and the footnote mark of the original; the note already asks for the footnote to the original, and the footnote's definition stays at the foot.

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| No lint rule, as SDR-0028 decision 6 stands | No change to what lint reports | A left note depends on the verifier's eye | A left placeholder is an unfilled template, not a writing rule |
| Only the guide's pointer line and the section notes | Narrower | An ordinary `{{field}}` left among content stays silent, and lint carries the guide's text | Every placeholder line is unfilled template text |
| The body and the frontmatter | Catches `title: {{title}}` | A frontmatter value left unfilled already fails other rules, so one mistake draws two findings | One mistake, one finding |
| Lint reads that line of three dots and a footnote mark as unfilled | The reference template stays as it is | A special case in lint for one template's line | The line leaves the template |
| No decision, the ticket only | Faster | A reader of SDR-0028 decision 6 finds a lint rule nothing explains | The rule needs a decision |

# Consequences

- Positive: a placeholder left anywhere in a body draws a warning naming its line, before a person is asked to verify the concept.
- Accepted debt: existing bundles with a left placeholder line in a section with content start to warn, and fail `--strict` until it is filled or removed.
- Follow-up: tracker item okf-eb5.9 builds the warning and its row in the standard's table of findings; tracker item okf-eb5.8 removes that line from the reference template.

# Related

* [SDR-0028: Each section of a concept holds only what its template's note says, how the concept was reached stays in its source fragment, and every concept follows eight style rules](/base/decisions/standard/SDR-0028-how-a-concept-is-written.md)
* [DEC-0005: Releases are proposed by release-please from squash-merged pull requests with Conventional Commit titles, and a workflow attaches the platform packages](/base/decisions/DEC-0005-release-please.md)

[^fragment]: The owner's four answers of 2026-11-29, with every option offered, in the source fragment.
