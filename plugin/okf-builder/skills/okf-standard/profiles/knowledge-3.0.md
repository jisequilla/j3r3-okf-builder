---
type: Domain Profile
title: Built-in Domain Profile of knowledge/3.0
description: The types of the OKF standard's §4 with their usual directory, their extra fields and the code and level lint reports for each breach; the first layer of every bundle's Domain Profile.
tags: [profile, taxonomy, built-in]
status: draft
types:
  Project:
    directory: /
    description: Project overview, exactly one per bundle (project.md)
  Architecture View:
    directory: /base/architecture/
    description: Context, containers, components, deployment, principles
  Decision:
    directory: /base/decisions/
    prefix: DEC
    description: A record of something decided, with its context, alternatives and consequences
    fields:
      decision_id: { type: string, note: "<PREFIX>-NNNN, the start of the file name" }
      formerly: { type: string, note: The identifier the decision had before a move }
      decision_status: { type: enum, values: [proposed, accepted, superseded, rejected] }
      supersedes: { type: path, note: The decision this one replaces }
      superseded_by: { type: path, note: The decision that replaces this one }
  Architecture Decision:
    extends: Decision
    directory: /base/decisions/architecture/
    prefix: ADR
    description: A decision about how a system is built (ADR)
    fields:
      adr_id: { type: string, note: "ADR-NNNN, the start of the file name: its name for decision_id" }
  Term:
    directory: /base/domain/
    description: A business term
  Glossary:
    directory: /base/domain/
    description: The aggregated glossary
  System:
    directory: /base/systems/
    description: Service, module, job, deployable component
    fields:
      owner: { type: string, note: Who answers for the system }
      repo: { type: string, note: The repository that holds its code }
      runtime: { type: string, note: Where and how it runs }
  API:
    directory: /base/apis/
    description: A contract; resource points to the OpenAPI, Proto or AsyncAPI document
    fields:
      owner: { type: string, note: Who answers for the contract }
  Dataset:
    directory: /base/data/
    description: A data asset
  Table:
    directory: /base/data/
    description: A data asset
    fields:
      owner: { type: string, note: Who answers for the table }
  Metric:
    directory: /base/metrics/
    description: A business definition that links to its Attested Computation
    fields:
      owner: { type: string, note: Who answers for the definition }
  Attested Computation:
    directory: /base/computations/
    description: The sanctioned computation of a value, a type the OKF spec names (§10)
    fields:
      runtime: { type: string, note: "Required by the OKF spec (§10.2); lint checks it with the spec-level checks, as AC_NO_RUNTIME" }
  Runbook:
    directory: /base/runbooks/
    description: "Operational procedure: trigger, diagnosis, steps, rollback, escalation"
    fields:
      owner: { type: string, note: Who answers for the procedure }
  Playbook:
    directory: /base/playbooks/
    description: Team or business procedure
    fields:
      owner: { type: string, note: Who answers for the procedure }
  Policy:
    directory: /base/policies/
    description: A rule or standard
    fields:
      owner: { type: string, note: Who answers for the rule }
  Reference:
    directory: /base/references/
    description: Mirrored external material or execution instructions
  Knowledge Fragment:
    directory: /fragments/
    description: The record of an event as it happened, named YYYY-MM-DD-slug.md
    fields:
      occurred_at: { type: date_or_datetime, level: warn, code: BAD_ISO, required: { level: warn, code: FRAGMENT_NO_FIELD }, note: "When it happened: YYYY-MM-DD or ISO 8601 with an offset" }
      origin: { type: string, level: warn, required: { level: warn, code: FRAGMENT_NO_FIELD }, note: Where it happened }
      participants: { type: list, of: actor, level: warn, code: BAD_ACTOR, required: { level: warn, code: FRAGMENT_NO_FIELD }, note: "Who took part, as actors" }
      distillation_status: { type: enum, values: [pending, distilled, conflict], code: BAD_DISTILLATION_STATUS, required: { level: warn, code: FRAGMENT_NO_FIELD } }
      material: { type: list, of: map, keys: { path: { type: string, required: true }, sha256: { type: string, required: true } }, level: warn, code: BAD_MATERIAL, note: "Each file the record was taken from: path, a bundle path or one relative to the bundle root, and sha256, the 64-hex digest of the file as kept" }
      repository: { type: map, keys: { url: { type: string, required: true }, commit: { type: string, required: true } }, level: warn, code: BAD_REPOSITORY, note: "The repository the record was taken from, at the full 40-hex commit" }
      decision_mode: { type: enum, values: [ask, return], level: warn, code: BAD_DECISION_MODE, note: "ask for a decision requested before work continues, return for one already taken and recorded afterwards; absent on a fragment that is not a decision" }
  Open Question:
    directory: /base/questions/
    description: What the team does not know yet, named <kebab-slug>.md
    fields:
      owner: { type: actor, level: warn, code: BAD_ACTOR, required: { level: warn, code: QUESTION_NO_FIELD }, note: Who answers for the question }
      question_status: { type: enum, values: [open, answered, dropped, carried], code: BAD_QUESTION_STATUS, required: { level: warn, code: QUESTION_NO_FIELD } }
      asked_in: { type: path, level: warn, required: { level: warn, code: QUESTION_NO_FIELD }, note: "The fragment where it arose, /fragments/<file>" }
      blocks: { type: list, of: path, level: warn, note: The concepts it holds up }
      answered_by: { type: path, level: warn, note: The concept that answers it }
      carried_to: { type: string, level: warn, note: "The parent bundle's item it was carried up into, as a path relative to the instance root" }
      review_on: { type: date_or_datetime, level: warn, code: BAD_ISO, note: The date to look at it again }
  Conflict Log:
    directory: /
    description: The bundle's conflict register, conflict-log.md, zero or one per bundle
  Domain Profile: {}
  Log: {}
kinds:
  Operational Bundle: { description: "A unit of work that opens, runs and closes; abstract: every operational kind a domain bundle declares extends it" }
rules:
  - { name: answered-question-names-its-answer, when: { type: Open Question, question_status: answered }, require: [answered_by], level: warn, code: QUESTION_NO_ANSWER }
  - { name: carried-question-names-its-target, when: { type: Open Question, question_status: carried }, require: [carried_to], level: warn, code: QUESTION_NO_CARRIED_TO }
generated: { by: okf-builder/claude-fable-5-2, at: 2026-11-14T05:13:58Z }
sources:
  - { id: types, resource: references/OKF-STANDARD.md, title: "OKF standard §4: Profile type vocabulary" }
  - { id: domain-profile, resource: references/OKF-STANDARD.md, title: "OKF standard §4.1: Domain Profile" }
  - { id: bundles, resource: references/OKF-STANDARD.md, title: "OKF standard §2.2: Domain and operational bundles" }
  - { id: decision-port, resource: references/OKF-STANDARD.md, title: "OKF standard §4.2: The decision port" }
  - { id: frontmatter, resource: references/OKF-STANDARD.md, title: "OKF standard §3.1: Frontmatter" }
  - { id: conformance, resource: references/OKF-STANDARD.md, title: "OKF standard §7: Conformance" }
  - { id: spec-computation, resource: references/OKF-SPEC-v0.2.md, title: "OKF spec v0.2 §10.2: Contract fields of an Attested Computation" }
  - { id: spec-actor, resource: references/OKF-SPEC-v0.2.md, title: "OKF spec v0.2 §2 and §7: Actor convention" }
---

# What this profile holds

The types of the standard's type vocabulary, each with its usual directory and the extra fields the standard gives it[^types]. It is the first layer of every bundle's Domain Profile: a bundle without `base/profile.md` is checked against it alone, and a bundle's own profile only adds to it[^domain-profile]. Its content changes only with the standard.

`directory` is the usual directory of a type, written as a bundle path. It is a default, not a rule, so this profile declares no `families`. `Domain Profile` and `Log` are declared by name only: the keys of a Domain Profile nest maps inside maps, deeper than the one-level `map` field type describes, and lint checks them itself against §4.1; a `Log` is `log.md` with optional frontmatter.

# What lint reports from it

A requirement that declares a `code` is reported under that code at its declared level, so the per-field checks of a Knowledge Fragment and an Open Question keep the codes and levels they had in code, an Open Question's `asked_in` reported only when no `sources` entry names its origin either[^domain-profile]: `FRAGMENT_NO_FIELD` and `QUESTION_NO_FIELD` (warnings), `BAD_DISTILLATION_STATUS` and `BAD_QUESTION_STATUS` (errors), `BAD_ACTOR`, `BAD_ISO`, `BAD_MATERIAL`, `BAD_REPOSITORY` and `BAD_DECISION_MODE` (warnings). These are reported in every bundle. A blank value (empty text, list or map) counts as missing.

A field without a code is checked in a bundle that has a `base/profile.md`, like every item of that bundle's own profile: at its declared level, `error` when absent, under the generic code of §4.1 (`PROFILE_ENUM` for a value outside an enum, `PROFILE_FIELD_TYPE` for a value of another type), with `built-in` as its source[^domain-profile]. A bundle without a `base/profile.md` gets no finding from them. `okf-lint --profiles` lists every field with its type and note.

The keys every concept may carry stay with the spec-level checks, in code, because they apply to every type, an undeclared one included[^frontmatter]: `generated` (`PROFILE_NO_GENERATED` in a 0.2 bundle, `PROFILE_NO_TIMESTAMP` for `timestamp` in a 0.1 one, `BAD_GENERATED`), `verified` (`BAD_VERIFIED`), `status` (`BAD_STATUS`), `stale_after` (`STALE`), `sources` (`BAD_SOURCES`), and the `BAD_ACTOR` and `BAD_ISO` checks of their actors and timestamps.

So do the checks across concepts or over a body (SDR-0019, decision 6)[^domain-profile]: at most one Conflict Log per bundle, the layer rule of a 3.0 bundle, an open question past its `review_on` (`QUESTION_REVIEW_DUE`), the single fence of an Attested Computation, and the structure of `index.md` and `log.md`. They apply to a local type through the standard type it extends.

# Kinds

## Operational Bundle

The abstract kind of a unit of work that opens, runs and closes[^bundles]. It has no `directory`, so it has no instances: a domain bundle's own kinds extend it and name their directories. Its states are `open` and `closed`, which every kind has; a kind adds states between them. A bundle without `kind` is a domain bundle, open-ended, and is never declared here.

# Types

## Project, Conflict Log

At the root of the bundle: `project.md`, exactly one, and `conflict-log.md`, zero or one, created with the first conflict[^types]. That there is one of each is checked across concepts, in code.

## Architecture View, Term, Glossary, Dataset, Reference

No extra fields: the common keys of §3.1 and the body headings of their templates are enough[^types]. `Term` and `Glossary` share a directory.

## API, Table, Metric, Runbook, Playbook, Policy

- `owner`: who answers for the contract, the table, the definition, the procedure or the rule, a team or a person, as a string[^types]. It is not an actor: an actor names who wrote or verified content (OKF spec v0.2 §7) and has no form for a team, so `team:payments` and `human:ann` are both owners[^spec-actor]. `Table` shares its directory with `Dataset`.

## Decision, Architecture Decision

`Decision` holds what every decision shares, and `Architecture Decision` extends it, so it inherits each field below and adds `adr_id`[^types]. A bundle declares its other kinds of decision as local types that extend `Decision`[^domain-profile].

- `decision_id`: the identifier of the decision, `<PREFIX>-NNNN`, the start of its file name[^types].
- `formerly`: the identifier the decision had before a move, so the old one can still be resolved[^types].
- `decision_status`: `proposed`, `accepted`, `superseded` or `rejected`[^types].
- `supersedes`, `superseded_by`: the decision it replaces and the one that replaces it, as bundle paths[^types].
- `adr_id`: the name an Architecture Decision gives to `decision_id`, `ADR-NNNN`[^types].
- `prefix`: `DEC` for `Decision` and `ADR` for `Architecture Decision`, the start of the file names of each[^types]. Only a type that is a `Decision` declares one, a type without one takes the prefix of the type it extends, and no two types declare the same[^domain-profile].

## System

- `owner`, `repo`, `runtime`: who answers for it, where its code lives, where it runs[^types]. `owner` is a string, a team or a person, as for the types above[^spec-actor].

## Attested Computation

- `runtime`: required by the OKF spec for this type, whatever the profile[^spec-computation], so lint reports its absence with the spec-level checks (`AC_NO_RUNTIME`), `--no-profile` included. The single block under `# Computation` is a body check and stays in code.

## Knowledge Fragment

- `occurred_at`, `origin`, `participants`, `distillation_status`: each one missing is a warning, `FRAGMENT_NO_FIELD`[^types].
- `occurred_at` is `YYYY-MM-DD` or ISO 8601 with an offset; another form is `BAD_ISO`, a warning.
- `participants` is a list of actors; an entry that does not follow the actor convention is `BAD_ACTOR`, a warning. A single value is read as a one-item list.
- `distillation_status` is `pending`, `distilled` or `conflict`; another value is `BAD_DISTILLATION_STATUS`, an error, because the distillation workflow reads it[^conformance].
- `material`, optional: a list of maps `{ path, sha256 }`, each file the record was taken from, so a reader can tell the record's source was not altered after capture[^types]. `path` is a bundle path or one relative to the bundle root, `sha256` the 64-hex digest of the file as kept. An item that is not such a map, lacks a key, or holds a `sha256` that is not 64 hex digits (a value YAML reads as a number included) is `BAD_MATERIAL`, a warning. A single map is read as a one-item list. Lint hashes a well-formed item's file when it is in the bundle; that check is the OKF profile's, not this profile's (`FRAGMENT_MATERIAL_CHANGED`)[^conformance].
- `repository`, optional: a map `{ url, commit }`, the repository the record was taken from, at its full 40-hex commit in either case[^types]. A value that is not such a map, a missing or non-text `url`, or a `commit` that is missing, short or not hex is `BAD_REPOSITORY`, a warning. Lint never fetches it.
- `decision_mode`, optional: `ask` when the fragment records a decision requested before work continued, `return` when it records one already taken and recorded afterwards; a fragment without it is not a decision fragment[^decision-port]. Another value is `BAD_DECISION_MODE`, a warning. Lint does not check the three parts of a decision's record.

## Open Question

- `owner`, `question_status`: each one missing is a warning, `QUESTION_NO_FIELD`[^types].
- `asked_in` names the fragment where the question arose; a question that arose outside any fragment cites its origin in a `sources` entry instead[^types]. Lint reports `QUESTION_NO_FIELD`, a warning, only when the question has neither `asked_in` nor a `sources` entry with a `resource`. This one exception is in lint's code, because a requirement of §4.1 cannot name a second field[^domain-profile].
- `owner` is an actor, because it names the person who answers the question; another form is `BAD_ACTOR`, a warning[^spec-actor].
- `question_status` is `open`, `answered`, `dropped` or `carried` (carried up into the parent bundle when an operational bundle closes, standard §2.2); another value is `BAD_QUESTION_STATUS`, an error[^conformance].
- `blocks`, `answered_by`, `carried_to`, `review_on`: optional. `carried_to` is the parent bundle's open question or Conflict Log a carried question went into, as a path relative to the instance root (`../../base/questions/<slug>.md`), so it is text, not a bundle path. `review_on` is `YYYY-MM-DD` or ISO 8601 with an offset; another form is `BAD_ISO`, a warning.
- Rule `answered-question-names-its-answer`: an answered question names the concept that answers it in `answered_by`; without it, `QUESTION_NO_ANSWER`, a warning[^types].
- Rule `carried-question-names-its-target`: a carried question names the parent's item in `carried_to`; without it, `QUESTION_NO_CARRIED_TO`, a warning[^bundles].

## Domain Profile, Log

Declared by name only, as above[^domain-profile].
