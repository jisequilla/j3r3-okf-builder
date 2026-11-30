# OKF writing guide

This guide says how to write a concept in an OKF bundle. An agent that writes a concept follows it. The person who verifies the concept reads it against this guide. It applies to every concept type and every bundle.

## 1. What a section holds

- Each section of a concept holds only what its note in the type's template says.
- How a concept was reached (the options weighed, the rounds, the dates of the discussion, a person's words) lives in the source fragment, which the concept links with a footnote.

**How to use a note.** A template gives each section one note: a line in double braces, `{{...}}`, directly under the section's heading. The note says what the section holds and how long it is.

1. Write the section from its note.
2. Replace the note with the section's text.
3. Keep and fill the scaffolding under the note: a table header, a list of lines such as `- Positive: ...`, an example link.
4. Delete the pointer line, the template's first line under the frontmatter, which names this guide.

A finished concept holds no note and no pointer line.

## 2. The eight style rules

Every concept follows these rules.

1. **Plain words.**
   - Before: "The skill leverages the index to facilitate the retrieval of concepts."
   - After: "The skill reads the index to find concepts."
2. **One idea per sentence.**
   - Before: "Lint checks the links and, when one is broken, reports a warning, which the person then fixes."
   - After: "Lint checks the links. It reports each broken link as a warning. The person fixes it."
3. **Active voice, with the actor named.**
   - Before: "The concept is verified before it is moved to stable."
   - After: "The owner verifies the concept and moves it to stable."
4. **A term is defined once and kept.**
   - Before: "A fragment records the meeting. Later, okf-distill reads the meeting note."
   - After: "A fragment records the meeting. Later, okf-distill reads the fragment."
5. **No history of the editing.**
   - Before: "This section now also covers rollbacks, added after the review."
   - After: "This section covers rollbacks."
6. **Written in the bundle's language. The rules apply in any language; the guide is in English.**
   - Before, in a Spanish bundle: "The team deploys on Fridays."
   - After: "El equipo despliega los viernes."
7. **A section states what is true now, not how it was reached: options weighed, rounds and dates of the discussion stay in the fragment.**
   - Before: "After two rounds on 3 March, the team chose Postgres over MySQL."
   - After: "The service stores its data in Postgres."
8. **A person's words are quoted in the fragment; the concept links it with a footnote.**
   - Before: 'Ana said: "we cannot afford a second database."'
   - After: "The team runs one database.[^meeting]"

## 3. A worked example: a decision's Context

**Before.** A decision's first Context spent three paragraphs on how the decision was reached, and only then gave its examples. It held sentences such as these:

> The first plan kept DEC-0002 and added the two sessions beside it. It let a change only under `knowledge/` be built inline, which contradicts DEC-0002 decisions 3 and 5.

These sentences tell the story of the discussion: a first plan, and why it failed. The person who verified the decision did not confirm it.

**After.** The confirmed Context holds two parts:

1. One paragraph of the forces that make the decision needed now: what the earlier rule gave, and why it no longer fits.
2. The same worked examples, each one a before and an after.

The first plan and the rounds that replaced it are in the source fragment. The Context links that fragment with a footnote.

## 4. Where the discussion goes

The discussion goes in the source fragment. A fragment keeps a meeting, a transcript or a chat as it happened, a person's words included.

The concept links the fragment in two places:

1. An entry in `sources`, such as `{ id: meeting, resource: /fragments/2026-03-03-database-choice.md }`.
2. A footnote on each claim the fragment supports, such as `The team runs one database.[^meeting]`, with the footnote's text at the end of the concept.

A reader who wants to know how the concept was reached follows the footnote.

## 5. Who checks

- The person who verifies a concept reads it against this guide.
- Nothing checks these rules mechanically: no lint rule and no field enforce them.
- A concept written before this guide is not rewritten. It follows the guide when it is next changed.

## 6. By concept type

Each entry gives the notes of a type's template, one per section.

### Decision and Architecture Decision

- **Context**: The forces that make a decision needed now, in one paragraph. Then a worked example, before and after. Not how the decision was reached: that is in the source fragment.
- **Decision**: What is decided, as numbered points, each one sentence a reader can act on.
- **Alternatives considered**: One row per option really weighed, with the reason it lost in a phrase.
- **Consequences**: What changes for the reader. One line each: positive, accepted debt, follow-up.
- **Related**: Links only, one per line.

### API

- **Contract**: What the API is for and who calls it, in one paragraph, above the line that names the canonical specification. Not its operations and fields: they are in the specification.
- **Main operations**: One row per operation a caller uses, with its method and path and its use in a phrase. Not every endpoint and parameter: the specification holds them.
- **Authentication and authorization**: How a caller authenticates and which permission each operation needs, in one paragraph. Never a credential or a token itself.
- **Examples**: One short call per common use, in the code block, with its response when it helps. A placeholder such as $TOKEN stands for every credential.
- **Exposed by**: Links only, one per line: the system that serves the API.

### Architecture View

- **View**: One diagram, in the code block, at the view's level: context, containers, components or deployment. What each element does goes in Elements.
- **Elements**: One row per element of the diagram, with its type, its responsibility in a phrase and a link to its concept. Not how the element works inside: that is in its own concept.
- **Principles and constraints**: The rules the view keeps, one line each. Not why each rule was chosen: that is in the decisions under Related decisions.
- **Related decisions**: Links only, one per line: the decisions that shape this view.

### Attested Computation

- **Computation**: The query or code that computes the result, in the code block, with each parameter named as the frontmatter declares it. Then a link to each metric it computes, one per line. Not what the metric means: that is in the metric.

### Metric

- **Definition**: The business definition, in one paragraph: numerator, denominator, granularity and filters. Then a link to the computation that computes it. Not the query: that is in the computation.
- **Dimensions**: One line per dimension the metric is cut by, with what it splits in a phrase.
- **Known pitfalls**: One line per way the metric is often misread or misused, with how to avoid it.

### Open Question

- **Question**: The question, in one or two sentences. Not a guess at the answer: what the team knows goes in What is known.
- **Why it matters**: What the question holds up and what goes wrong while it is unanswered, in one paragraph. A link to each blocked concept.
- **What is known**: What the team knows so far, one line per fact, each with its source. Not the discussion that brought it out: that is in the source fragment.
- **Answer**: Left out, with its heading, while the question is open or carried. Once it is answered, a summary of the answer in one or two sentences and a link to the concept that holds it. Once it is dropped, the reason in one sentence.

### Playbook

- **When to apply**: The situation that calls for this playbook, in one or two sentences. Not an incident on a system: that is a runbook.
- **Prerequisites**: What must be in place before the first step, one line each: access, tools, approvals.
- **Steps**: One numbered step per action, in order, each one sentence a reader can carry out.
- **Expected result**: What the reader sees once the playbook has worked, in one or two sentences.
- **Related**: Links only, one per line.

### Policy

- **Scope**: Who and what the policy applies to, and what it leaves out, in one paragraph.
- **Rule**: One line per rule, each starting with MUST, MUST NOT or SHOULD. Not why the rule was chosen: that is in the normative document or the source fragment.
- **Exceptions and exception process**: One line per standing exception. Then who grants a new exception and how to ask for it, in one or two sentences.
- **Verification / controls**: One line per control: what checks compliance, how often, and who acts on a breach.
- **Related**: Links only, one per line.

### Project

- **Purpose**: What problem the project solves and for whom, in one paragraph.
- **Scope**: What the project covers and what it leaves out, one line each. Not the plan or the backlog: they live in the team's tracker.
- **Team and ownership**: One row per role, with the person or team that holds it and how to reach them.
- **Key links**: One row per resource the team works with, with its URL.
- **Knowledge map**: Links only, one per line: the index of each typed directory of the bundle.

### Reference

- **Summary**: Your own synthesis of the external material, in one to three paragraphs, with the footnote to the original. Don't copy it verbatim.
- **Key points for this project**: One line per point of the material that matters to this project, with what it changes here. Not a summary of the material: that is in Summary.

### Runbook

- **Trigger**: The alert, symptom or event that starts this runbook, in one or two sentences. A link to the system, /base/systems/<name>.md.
- **Impact**: Who and what is affected while the trigger lasts, and how badly, in one paragraph.
- **Diagnosis**: One numbered check per step, in order, each with what to look at and what its result means.
- **Resolution steps**: One numbered step per action that restores service, each one sentence the person on call can carry out.
- **Rollback**: How to undo the resolution steps when they make things worse, as numbered steps. When nothing can be undone, one sentence that says so.
- **Escalation**: One row per level, with who to call and when.
- **Post-incident**: What the team does once the incident is over, one line each, above the fixed line on log.md. Not the account of the incident: that goes in a fragment.

### System

- **Responsibility**: What the system does and what it doesn't do, in one paragraph. Not how it is built: that is in an Architecture View.
- **Interfaces**: One row per interface the system exposes or consumes, with its counterpart, its protocol and a link to its contract. Not the operations of an API: they are in its API concept.
- **Dependencies**: Links only, one per line: each dataset and system this one needs to run.
- **Operation**: Where the system is operated from, one line each: its runbooks, dashboards and alerts, as links. Not the procedures: they are in the runbooks.
- **Relevant configuration**: One row per variable that changes the system's behaviour, with its value in each environment. Never a secret's value.

### Table

- **Schema**: One row per column, with its type and what it holds in a phrase.
- **Joins**: One line per table this one joins with: a link to it and the key. Not a whole query: that is in Examples.
- **Partitioning and freshness**: The partition and the freshness the table guarantees, one line each.
- **Examples**: One short query per common use, in the code block. Not a metric's sanctioned query: that is in its Attested Computation.

### Term

- **Definition**: The complete, unambiguous definition, in one paragraph. If the term means different things per area, one line per area.
- **Synonyms and related terms**: The synonyms, and the terms it is easily confused with and how they differ, one line each.
- **Where it appears**: Links only, one per line: each table column and API field that carries the term.
