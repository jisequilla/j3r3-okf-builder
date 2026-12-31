---
type: Standard Decision
title: "SDR-0034: A decision port turns any decision, asked or returned, into one Knowledge Fragment holding the question, the options and the person's literal answer, marked by an optional decision_mode of ask or return, whatever the channel"
description: Every decision, asked before work continues or returned after it was taken, ends as one Knowledge Fragment of the delivery it is about, with the same keys and the same three-part body whatever the channel; decision_mode (ask or return) is an optional field the built-in Domain Profile declares, another value a warning; the channel goes in origin; a template and a test carry the body, which lint does not read; okf-fragment carries the structured-question and pending-decisions-page channels and okf-tickets the tracker step; the contract is a section of the OKF standard, and it is not breaking.
tags: [decision, standard, fragments, decisions]
status: stable
decision_id: SDR-0034
decision_status: accepted
supersedes:
superseded_by:
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T22:17:06Z }
verified: [{ by: human:jisequilla, at: 2026-12-31T07:06:28Z }]
sources:
  - { id: fragment, resource: /fragments/2026-12-30-decision-port-answers.md, title: "2026-12-30 · The decision port, the owner's answers" }
  - { id: handoff, resource: https://github.com/jisequilla/kdd-knowledge/blob/30319f5/knowledge/deliveries/entrega-1/projections/handoff/content.md, title: "kdd-knowledge, delivery 1, version 2: the handoff, REQ-003 and AC-008 to AC-011" }
  - { id: standard, resource: plugin/okf-builder/skills/okf-standard/references/OKF-STANDARD.md, title: "OKF standard, §4 (the Knowledge Fragment row) and §4.1 (the built-in Domain Profile)" }
  - { id: sdr-0009, resource: /base/decisions/standard/SDR-0009-fragment-format-and-conflict-log.md }
  - { id: sdr-0021, resource: /base/decisions/standard/SDR-0021-fragment-material-and-repository.md }
  - { id: sdr-0022, resource: /base/decisions/standard/SDR-0022-verification-recorded-by-question-or-review-page.md }
  - { id: adr-0046, resource: /base/decisions/architecture/ADR-0046-okf-tickets.md }
  - { id: dec-0005, resource: /base/decisions/DEC-0005-release-please.md }
---

# Context

A team's work stops on decisions a person must take, and goes on with decisions an agent took and a person must accept. kdd-knowledge's handoff of its delivery 1, version 2, asks okf-builder for a decision port: any decision, asked or returned, ends as a fragment of the delivery it belongs to, whatever the channel, defined in okf-builder's own knowledge as a generic part of the plugin[^handoff]. Its session also reported that `okf_lint` 0.11.0 warns `PROFILE_UNKNOWN_KEY` for `decision_mode` on a Knowledge Fragment, because no layer declares the key[^handoff].

Today the OKF standard's Knowledge Fragment row (§4) lists `occurred_at`, `origin`, `participants`, `distillation_status`, `material` and `repository`, and the built-in Domain Profile (§4.1) declares those fields and no other[^standard]. A fragment already holds a question and an answer when an agent records a verification (SDR-0022)[^sdr-0022]; nothing says how any other decision is recorded, or how a channel names itself. The code is tracker item okf-3u5.6.

**Worked example** (this repository's own decisions).

- Before: the owner's answers that settled SDR-0033 sit in one fragment whose body is the router's own layout (Q1 to Q8, each with its options and answer), and a decision the worker took while building is recorded only in the pull request's "Left unclear"; a reader cannot find either by a key.
- After: each such decision is one fragment with `decision_mode: ask` or `decision_mode: return`, `origin: structured question`, and a body of `## Question`, `## Options` and `## Answer` under `# Record`; lint gives it 0 findings in a bundle that has a `base/profile.md`.

# Decision

1. **The decision port has one contract, whatever the channel.** In: the decision, its mode and its options. Out: one Knowledge Fragment holding the question and the person's literal answer[^handoff]. Example: the same decision asked by a structured question and on a page of pending decisions gives two fragments with the same keys and the same body structure; only what belongs to each capture differs (`origin`, `occurred_at`, `participants`, `generated`, the title, the description, the file name, and the answer).
2. **`decision_mode` is an optional field of a Knowledge Fragment: `ask` or `return`.** `ask` is a decision requested before work continues; `return` is a decision already taken and recorded afterwards. A fragment without the key is not a decision fragment[^handoff]. Example: `decision_mode: ask` on the fragment of a question put to a person before a layer is built; `decision_mode: return` on the fragment recording which reading of a criterion was built.
3. **The built-in Domain Profile declares the key; another value is a warning**, as a wrongly written `occurred_at` is a warning (`BAD_ISO`). Lint no longer reports `PROFILE_UNKNOWN_KEY` for it. The key is added to the Knowledge Fragment row of §4 and to the fields the built-in Domain Profile declares in §4.1[^fragment][^standard]. Example: a fragment with `decision_mode: return` passes with no finding; one with `decision_mode: pending` passes with one warning.
4. **The body always has the same three parts under `# Record`: the question, the options, and the answer in the person's literal words.** In `return` mode the question says what was decided about, and the options hold the alternatives considered or say "None"[^handoff]. `# Distillation` follows as in any fragment (SDR-0009)[^sdr-0009]. Example (ask):

   ```
   # Record

   ## Question
   What does lint do with a decision_mode value other than ask or return?

   ## Options
   - Warning (Recommended)
   - Error

   ## Answer
   "Warning (Recommended)"
   ```

5. **When an agent took the decision, a person accepts or corrects it, and that reply is the literal answer**[^handoff]. Example (return): Question "Which level is a change to the standard's text that builds a recorded decision?"; Options "Level 1; decide case by case; level 2"; Answer, the person's words, "Say it in DEC-0007 (Recommended)".
6. **One fragment per decision**, even when a channel collects several at once[^handoff]. Example: three decisions answered on one page of pending decisions give three fragments.
7. **The channel goes in `origin`, and no channel adds a field of its own.** By convention the two channels of this plugin write `origin: structured question` and `origin: pending-decisions page`; the convention is what the skill writes, not a closed list lint checks[^handoff]. Example: the two fragments of decision 1 differ in `origin` and carry exactly the same keys.
8. **The fragment belongs to the delivery the decision is about**: it is written in the `fragments/` of that operational instance, or of the bundle when there is none, as `okf-fragment` already places any fragment (§2.2)[^handoff]. Example: a decision about a requirement of `deliveries/entrega-1` goes in `deliveries/entrega-1/fragments/`.
9. **A decision-fragment template is published in `okf-standard`, and lint keeps reading a fragment's frontmatter only.** An automated test checks that an example fragment of each mode passes lint. The template's three headings are in English; a bundle may write them in its own language, since lint does not read them[^fragment]. Example: the two example fragments of the test, one `ask` and one `return`, give 0 errors and 0 warnings.
10. **`okf-fragment` carries both channels.** The structured-question channel records the question, the options and the answer as they were shown and given. The pending-decisions page is a documented step, not a page the plugin ships: the skill says how the agent builds the page and turns each answer into a fragment; it covers `ask` only[^handoff][^fragment]. Example: an agent with four open questions on a delivery writes one page listing them, the person answers three, and the agent writes three fragments with `origin: pending-decisions page`; the fourth stays on the page.
11. **`okf-tickets` carries the tracker step, valid for any tracker and automating none**: the agent opens a ticket with the question, makes the work that depends on it wait for that ticket, and releases it when the fragment with the answer exists[^handoff][^fragment][^adr-0046]. Example: a ticket "Decide: is an empty section a failure?" blocks the ticket that builds the check; it is closed when the fragment is in the delivery's `fragments/`.
12. **The contract is written as a section of the OKF standard**, so it ships with every version of the plugin[^fragment]. Example: a team that installs a release of okf-builder reads the contract in the `OKF-STANDARD.md` of that release, beside the Knowledge Fragment row it extends.
13. **Not breaking** under DEC-0005 decision 3: an optional key and a new warning, as SDR-0021 added `material` and `repository` to the built-in Domain Profile[^dec-0005][^sdr-0021][^fragment]. One bundle would start failing: one whose `base/profile.md` has a local type that extends Knowledge Fragment and declares its own `decision_mode` field, which becomes `PROFILE_REDEFINED`, an error, once the built-in Domain Profile declares the key; it removes the field from its local type. Example: kdd-knowledge's bundle, which got `PROFILE_UNKNOWN_KEY` for the key and so declares it nowhere, passes with no finding after the change.

# Alternatives considered

| Alternative | Pros | Cons | Reason rejected |
|---|---|---|---|
| A `decision_mode` value outside `ask` and `return` is an error | A typo cannot pass | A bundle that already wrote the key with another value would start failing | A warning, as for `occurred_at` |
| Lint warns on a missing body heading | The three parts are checked on every lint | Lint would start reading a fragment's body and need the headings in every language a bundle writes in | The template and a test only |
| A new skill for decisions | One place to find the port | One more skill for steps `okf-fragment` and `okf-tickets` already sit next to | `okf-fragment` and `okf-tickets` |
| Everything in `okf-fragment` | One skill | `okf-fragment` would start talking about trackers | Same reason |

# Consequences

- Positive: a decision has one shape and one key, whatever channel collected it; a person or a tool finds every decision of a delivery in its `fragments/`; a bundle that writes the key no longer gets `PROFILE_UNKNOWN_KEY`.
- Negative / accepted debt: lint does not check the body's three parts, so a decision fragment missing one passes; the pending-decisions page is a documented step and each agent builds its own.
- Follow-up actions: tracker item okf-3u5.6 adds the key to the built-in Domain Profile and to §4, the contract's section to the standard, the template and its test, and the steps to `okf-fragment` and `okf-tickets`, as a `feat:` with no `!`; kdd-knowledge is informed after the merge.

# Related

* [SDR-0009: Knowledge fragments follow the KDD bundle's format, and conflicts go to one register](/base/decisions/standard/SDR-0009-fragment-format-and-conflict-log.md)
* [SDR-0021: A fragment records its frozen material by SHA-256 and may freeze a repository at a commit, through a map field type](/base/decisions/standard/SDR-0021-fragment-material-and-repository.md)
* [SDR-0022: An agent writes a person's verification only from that person's recorded answer, given in a structured question or on a review page private to them, naming each concept and version](/base/decisions/standard/SDR-0022-verification-recorded-by-question-or-review-page.md)
* [ADR-0046: A new skill, okf-tickets, proposes an epic and its tickets from a delivery's handoff, creates them in the team's tracker only after a person approves, and keeps the approved proposal as a fragment of the delivery](/base/decisions/architecture/ADR-0046-okf-tickets.md)

[^handoff]: kdd-knowledge's handoff of delivery 1, version 2, REQ-003 and AC-008 to AC-011 (decisions 1, 2, 4, 5, 6, 7, 10 and 11, verified by human:jisequilla in kdd-knowledge), and its session's report of `PROFILE_UNKNOWN_KEY`.
[^fragment]: 2026-12-30 · The decision port, the owner's answers, Q1 to Q4.
[^standard]: OKF-STANDARD.md, §4, the Knowledge Fragment row of the type vocabulary, and §4.1, the built-in Domain Profile.
[^sdr-0009]: SDR-0009, on a fragment's `# Record` and `# Distillation`.
[^sdr-0021]: SDR-0021, which added `material` and `repository` to the built-in Domain Profile.
[^sdr-0022]: SDR-0022, on verifications recorded as fragments.
[^adr-0046]: ADR-0046, the okf-tickets skill.
[^dec-0005]: DEC-0005, decision 3, on what a breaking change is.
