---
type: System
title: Knowledge Viewer
description: A page private to its owner, built by okf_viewer.py from a bundle and published as a Claude artifact, on which the owner reads the concepts, follows their links, sees them as a graph, and confirms or does not confirm each one at the version shown; okf_viewer.py --answers checks the stored answers against the bundle, and only the agent writes verified.
resource: /plugin/okf-builder/skills/okf-standard/viewer
tags: [system, viewer, review, verification]
status: stable
owner: human:jisequilla
runtime: claude-artifact
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-05T12:01:58Z }
verified: [{ by: human:jisequilla, at: 2026-11-17T20:53:27Z }, { by: human:jisequilla, at: 2026-11-17T21:02:41Z }, { by: human:jisequilla, at: 2026-11-30T22:26:41Z }, { by: human:jisequilla, at: 2026-11-30T22:53:13Z }, { by: human:jisequilla, at: 2026-11-30T23:10:20Z }, { by: human:jisequilla, at: 2026-12-05T00:44:08Z }, { by: human:jisequilla, at: 2026-12-05T12:02:25Z }]
sources:
  - { id: adr-0042, resource: /base/decisions/architecture/ADR-0042-knowledge-viewer.md }
  - { id: template, resource: plugin/okf-builder/skills/okf-standard/viewer/index.html, title: "The page template" }
  - { id: script, resource: plugin/okf-builder/skills/okf-standard/scripts/okf_viewer.py, title: "okf_viewer.py" }
---

# Responsibility

The Knowledge Viewer is the review page of [SDR-0022](/base/decisions/standard/SDR-0022-verification-recorded-by-question-or-review-page.md)'s second channel, a viewer setup in the sense of [ADR-0032](/base/decisions/architecture/ADR-0032-obsidian-viewer-setup.md) and [ADR-0042](/base/decisions/architecture/ADR-0042-knowledge-viewer.md). [okf_viewer.py](/base/systems/scripts-okf.md) builds it from any bundle into a directory outside the bundle: `index.html`, the template the plugin ships in `okf-standard/viewer/`, copied byte for byte, and `concepts.json`, the bundle's data. The agent publishes the two files as a Claude artifact shared with nobody. This repository's page is `https://claude.ai/artifact/Tuhiidxvb6RtxXEuUUzszE`, built with `just viewer`.

**What the page shows.** A header names the bundle, then the commit and whether the tree was dirty, or that the bundle is not in a git repository, then the number of concepts and when the page was built. A notice says what confirming means, citing SDR-0022. The left pane has six views, a tally of the round and a filter by title or path:

| View (tab) | What it lists |
|---|---|
| This round | The concepts of `round.paths`, grouped by each concept's type (Untyped for none), in the order the types first appear in the round; the tally counts confirmed, not confirmed, still to review and changed since answered |
| Concepts | Every concept outside `fragments/` that is not deprecated, grouped by type for `base/` and as Bundle root for the root |
| Fragments | The fragments, newest first, split into awaiting distillation and distilled; they are read, never verified |
| Deprecated | The concepts in status deprecated, by path |
| Questions & conflicts | The Open Questions with the number still open, then the Conflict Log, read and never verified |
| Graph | The concepts as nodes and their links and supersedes relations as edges (below) |

Each item carries a dot for its state: confirmed, not confirmed, changed since answered, already verified, or not answered.

**The Graph view.** It draws the concepts as nodes, coloured by type, and their relations as edges: one link edge per entry of a concept's `links`, from the concept to the one it links to, and one supersedes edge per supersedes relation, from the concept that supersedes to the one superseded, whether it is written as `supersedes`, as `superseded_by` or as both. A concept linking to itself and a target that is no concept of the bundle draw no edge, and a repeated entry no second one. It opens on the `base/` and root concepts, deprecated ones included and drawn fainter; a Show fragments switch adds the fragments and their edges. A legend lists the types with their counts, and a click on a type hides or shows its concepts; the filter by title or path and a tag filter, shown only when the concepts carry tags, reduce the nodes, and the filters apply together. A type that is no text, or empty, is Untyped. An edge is drawn only between two nodes shown. The view is one column: the graph at the page's full width, and the open concept's card below it, also at full width; in this view the header takes one line and the notice on what confirming means and the tally are hidden, so the graph fits the first screen. Opening the page at `#graph` does not scroll it, since no element's id equals a view's hash name. A node is larger the more edges it has, and a fragment is always drawn smaller than a concept. The nodes are spread so that none overlaps: on this repository's bundle at 1400x850, the router measured on pull request #172 a smallest and a median gap of 26.5 px between two circles. At rest every edge is faint and carries no arrowhead; a supersedes edge is dashed, so it is still told from a link without colour. A Show links switch, on by default, hides the edges at rest when it is off; a reload of the page turns it on again. The edges of the node under the pointer, or of the open concept, take the accent colour and an arrowhead, in either state of the switch, and with the switch on the other edges fade further. That node keeps its neighbours readable while the rest dim. No node shows a label at rest; a node shows its title under the pointer, for the open concept, and for every node from zoom 1.8, and a node's type is named on hover. The view states how many nodes and edges it shows (`N concepts · M links · K supersedes edges`). A click on a node opens the concept as the card below the graph, with its path and the first line of its title inside the window without scrolling; a click on the graph's empty background closes the card and leaves the page at `#graph`. The layout is d3's force layout; three buttons zoom in, zoom out and fit the graph to the drawing area, and the wheel and a drag still zoom and pan, and a node can be dragged. On a bundle of 600 concepts and 2,100 links, measured in a headless browser by pull request #171's builder, before pull request #172 changed the forces, the layout settled in about 3.0 s and zoom and pan ran at about 121 frames a second. Not known: those figures after pull request #172. If d3 does not load, the view says the graph could not be loaded and the other five views work as before.

The owner chose each of these on 2026-11-30 (tracker item okf-1lj.5): d3 7.9.0 pinned from cdnjs, loaded as marked and DOMPurify are, for the layout, zoom, pan and drag; fragments hidden behind a switch, so the graph opens on what is verified; colour by type with filters by type and tag, for which `concepts.json` carries each concept's tags; and the record kept in this concept, with no new decision, since [ADR-0042](/base/decisions/architecture/ADR-0042-knowledge-viewer.md) decision 7 names the graph as a follow-up. The graph's data comes from one function of the template, `okfGraphModel`, which reads no page element and no d3: `just test` runs it with node on this repository's bundle, on `examples/knowledge` and on a synthetic list, and compares its nodes and edges with those computed in Python. On 2026-12-05 the owner chose, after opening the view in a browser (tracker item okf-1lj.19): nodes further apart, with buttons to zoom and to fit; the graph at full width with the concept's card below it, not beside it, so it reads well; a node sized by its edges; the node under the pointer highlighted with its neighbours; no jump when the page opens at `#graph`; and the graph on the first screen. That day's choice of short labels at rest on the most linked nodes was replaced the same day. After putting the view beside Obsidian's graph of the same bundle, the owner chose (tracker item okf-1lj.22): the Show links switch; edges faint and without arrowheads at rest; no label at rest, because the labels added noise; and nodes spread more evenly, the intermediate of the spacings shown. `just test` also checks each node's `degree`, `label` and `hub` against their rules, that a node's radius grows with its edges and that a fragment's stays below a concept's, that no element's id equals a view's hash name, and that the page holds the `g-links` checkbox, labelled Show links and checked by default. `okfGraphModel` still returns `label` and `hub`, which the view no longer draws; whether to drop them is tracker item okf-1lj.21. Not known: whether the artifact platform lets a published page load d3 from cdnjs; it loads marked and DOMPurify from there.

**How a concept is shown.** Its bundle path and title, its description, chips for type, status, `decision_status`, `question_status`, `distillation_status` and owner (a list of owners joined by commas, a mapping shown as its JSON), one link per concept it supersedes or is superseded by, an entry naming no concept of the bundle shown as text, then the verdict box and the body. The verdict box names the bundle path, the commit (or "not in a git repository"), `generated.at` and who wrote it, and shows the raw frontmatter as part of what is verified. The body is rendered Markdown with its footnotes: a link to a concept of the page opens it, a link to an `index.md` or `log.md` is shown as text, a link to a path not in the bundle is struck through, and an external link opens in a new tab.

**What a reader can do.** On a `base/` concept or the Project that is not deprecated: Confirm this version, Not confirmed, and Clear my answer; after Not confirmed, a comment saying why or what should change, saved with the answer. Only the artifact's owner can answer; anyone else the page is shared with reads only. Fragments, the Conflict Log and deprecated concepts are never verified.

**The data file, `concepts.json`.** A snapshot of the bundle at one commit:

| Key | From |
|---|---|
| `bundle` | The title of the bundle's `project.md`, read with the aliases resolved; the bundle root's directory name when `project.md` is missing, cannot be parsed or has no title |
| `commit` | The repository's `HEAD`; `null` outside git, and the page then says the bundle is not in a git repository |
| `dirty` | Whether git reports a change under the bundle |
| `built_at` | The time of the build |
| `round` | `name`, `title`, `paths`: the round given with `--round` and `--paths`, or by default every `base/` concept in status draft that no person verified at its current `generated.at` (`unverified`), never the Conflict Log |
| `concepts` | One entry per Markdown file with a frontmatter that lint reads, but each `index.md` and `log.md`; the Conflict Log is one, at the root |

Each concept: `path` (bundle path), `type`, `title`, `description`, `status`, `decision_status`, `question_status`, `distillation_status`, `owner`, `stale_after`, `supersedes`, `superseded_by` and `tags` (read from the frontmatter with the aliases of the Domain Profile in force resolved; `supersedes`, `superseded_by` and `tags` are always lists of text, `[]` when the key is absent or blank, one entry for a scalar and a list's blank and null entries dropped, and `owner` is text when written as a scalar, a list of text when written as a list, and text holding the mapping as JSON when written as a mapping); `generated_by` and `generated_at` (from `generated`); `verified_by` and `verified_at` (from `verified`, its last entry when it is a list); `layer` (`base`, `fragments` or `root`); `frontmatter` (the raw text between the `---` lines); `body` (as written); `links` (the bundle paths of the concepts its body links to).

**The answers.** The page stores one answer per concept in the artifact's database collection `answers`, which only the owner reads and writes; the document id is the bundle path without its leading `/`, with `~` for `/`. An answer holds `path`, `commit`, `generated_at` (the version shown), `choice` (`confirmed` or `not_confirmed`), `answered_at`, `by` (the platform's user id, not an OKF actor), `page_built_at`, `round` (`null` outside it) and, after a comment, `comment` and `commented_at`. Publishing the page copies the text of every concept to claude.ai.

**Checking the answers.** `okf_viewer.py <bundle> --answers <export>` reads the exported answers and writes nothing. It gives one row per answer, newest first: `APPLY` (confirmed at the current `generated.at`), `STALE` (the concept changed since), `NOT_CONFIRMED` (with the comment verbatim), `ALREADY` (a person's `verified` entry is already at or after that answer), `UNKNOWN` (no such concept), `NOT_VERIFIABLE` (a fragment, the Conflict Log or a deprecated concept). Only the agent writes `verified`, from the `APPLY` rows, under SDR-0022.

# Applicable rules

- The page is a viewer setup: it is built outside the bundle, never inside `knowledge/`, and nothing in the bundle reads it (ADR-0042 decisions 1 and 2).
- `okf_viewer.py` refuses to build a bundle in which lint finds a credential, since publishing copies the data to the platform (ADR-0042 decision 3).
- No script publishes the page and none writes `verified` (ADR-0042 decisions 4 and 5; SDR-0022 decision 3).
- The Claude plugin ships the script and the template; the Microsoft 365 package and the Copilot pack leave both out and carry, in place of the review page part of `okf-review`, a note pointing to the structured question (ADR-0042 decision 6).

What the page does not do yet:

- One owner only: several knowledge owners answering on one shared page needs a decision superseding SDR-0022, tracker item okf-1lj.6.

# Operation

* [Run a verification round](/base/runbooks/run-a-verification-round.md)
* [OKF scripts](/base/systems/scripts-okf.md), `okf_viewer.py`
* Decisions: [ADR-0042](/base/decisions/architecture/ADR-0042-knowledge-viewer.md), [ADR-0032](/base/decisions/architecture/ADR-0032-obsidian-viewer-setup.md), [SDR-0022](/base/decisions/standard/SDR-0022-verification-recorded-by-question-or-review-page.md)
