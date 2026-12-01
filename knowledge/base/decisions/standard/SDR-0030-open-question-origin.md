---
type: Standard Decision
title: "SDR-0030: An Open Question names where it arose by asked_in or by a sources entry, and lint warns QUESTION_NO_FIELD for asked_in only when it has neither"
description: An Open Question names where it arose, by asked_in when it arose in a fragment and by a sources entry when it arose outside any fragment; lint reports QUESTION_NO_FIELD for asked_in only when the question has neither, so the standard's lint section and the built-in profile follow its type table; it stands beside SDR-0014, whose decision 6 gives an Open Question its asked_in.
tags: [decision, standard, lint, questions]
status: stable
decision_id: SDR-0030
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-01T02:35:29Z }
verified: [{ by: human:jisequilla, at: 2026-12-01T02:38:09Z }]
sources:
  - { id: fragment, resource: /fragments/2026-12-01-open-question-asked-in.md, title: "2026-12-01 · Where an Open Question names its origin, the owner's answer" }
  - { id: sdr-0014, resource: /base/decisions/standard/SDR-0014-three-layers-with-open-questions.md }
  - { id: dec-0005, resource: /base/decisions/DEC-0005-release-please.md }
---

# Context

SDR-0014 decision 6 gives an Open Question `asked_in`, the fragment where it arose[^sdr-0014]. The standard then gives two rules for a question that arose outside any fragment. Its type table, okf-capture and the open-question template leave `asked_in` out and cite the origin in `sources`. Its lint section and the built-in profile warn `QUESTION_NO_FIELD` whenever `asked_in` is missing. So a question written as the template says draws a warning, and fails `--strict`[^fragment].

**Worked example.** Two questions in a 3.0 bundle, both with `owner` and `question_status: open` and no `asked_in`. The first arose in an issue and cites it:

```
sources:
  - { id: issue, resource: https://github.com/example/demo/issues/7, title: "Issue 7: how long do we keep the exports?" }
```

The second has no `sources`. Before, `okf_lint.py knowledge` reports a warning on each:

```
WARN  QUESTION_NO_FIELD      base/questions/export-deletion.md: Open Question has no 'asked_in' (§4)
WARN  QUESTION_NO_FIELD      base/questions/export-retention.md: Open Question has no 'asked_in' (§4)
```

After, only `export-deletion.md` keeps its warning; `export-retention.md` draws no finding.

# Decision

1. An Open Question names where it arose: by `asked_in` when it arose in a fragment, by a `sources` entry when it arose outside any fragment.
2. Lint reports `QUESTION_NO_FIELD` for `asked_in` only when the question has neither `asked_in` nor a `sources` entry.
3. The standard's lint section and the built-in profile follow the type table; the type table, okf-capture and the open-question template stay as they are.
4. SDR-0014 is not superseded: its decision 6 still gives an Open Question its `asked_in`.
5. A bundle that passed lint keeps passing, with fewer warnings, so the change is not breaking under DEC-0005[^dec-0005].

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| `asked_in` is always required | One field always names the origin | A question raised outside any fragment must first be captured as a fragment, and the type table, okf-capture and the template change | The origin in `sources` already says where it arose |
| Leave the warning and say so in okf-capture and the template | No rule changes | The standard keeps two rules, and a question written as the template says fails `--strict` | The contradiction stays |

# Consequences

- Positive: a question written as the template says lints clean, and a question that names no origin at all still warns.
- Follow-up: tracker item okf-9rj changes lint, the built-in profile and the standard's lint section, as a fix with no `!`.

# Related

* [SDR-0014: A bundle has three layers in profile knowledge/3.0; open questions are concepts in base/ and action items live in the team's tracker](/base/decisions/standard/SDR-0014-three-layers-with-open-questions.md)
* [DEC-0005: Releases are proposed by release-please from squash-merged pull requests with Conventional Commit titles, and a workflow attaches the platform packages](/base/decisions/DEC-0005-release-please.md)

[^fragment]: The owner's answer of 2026-12-01, with every option offered, in the source fragment.
[^sdr-0014]: SDR-0014, decision 6.
[^dec-0005]: DEC-0005 on what a breaking change is.
