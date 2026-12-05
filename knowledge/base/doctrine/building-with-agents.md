---
type: Doctrine
title: Building with agents
description: The principles by which this repo builds changes with agent workflows, each with why it holds and the run that taught it.
resource: /.claude/workflows/okf-layer-ticket.js
tags: [doctrine, agents, workflow, process]
status: stable
owner: human:jisequilla
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-05T01:05:25Z }
verified: [{ by: human:jisequilla, at: 2026-11-10T22:38:26Z }, { by: human:jisequilla, at: 2026-11-11T18:24:16Z }, { by: human:jisequilla, at: 2026-11-14T17:30:26Z }, { by: human:jisequilla, at: 2026-11-20T16:31:41Z }, { by: human:jisequilla, at: 2026-12-05T01:06:34Z }]
sources:
  - { id: dec-0006, resource: /base/decisions/DEC-0006-two-sessions-three-kinds-of-change.md, title: "DEC-0006: Two sessions maintain this repository, a router that plans and reviews and a worker that builds" }
  - { id: adr-0028, resource: /base/decisions/DEC-0003-where-things-go.md, title: "DEC-0003: Where things go" }
  - { id: runbook, resource: /base/runbooks/build-in-layers.md, title: Build a change in layers }
  - { id: s-a1, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: A1 merged" }
  - { id: s-lost, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: Ticket files lost" }
  - { id: s-a2, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: A2, first to third pre-flight" }
  - { id: s-a2b, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: A2, second pre-flight" }
  - { id: s-sleep, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: Builder killed by sleep" }
  - { id: s-secret, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: A2 review: a secret printed" }
  - { id: s-hollow, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: A hollow comparison" }
  - { id: s-a3, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: A3" }
  - { id: s-a4, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: A4" }
  - { id: s-a5, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: A5" }
  - { id: s-branches, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: Branch hygiene" }
  - { id: s-release, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: v0.9.0" }
  - { id: s-owner, resource: /fragments/2026-11-04-audit-build-session.md, title: "2026-11-04 session: How the owner decided" }
  - { id: s-ov8, resource: /fragments/2026-11-06-obsidian-viewer-build.md, title: "2026-11-06 session: What the tests and reviewers passed" }
  - { id: s-ov8-fix, resource: /fragments/2026-11-06-obsidian-viewer-build.md, title: "2026-11-06 session: The fix" }
  - { id: s-lessons, resource: /fragments/2026-11-10-build-lessons-from-two-repos.md, title: "2026-11-10: How two other repos build with agents" }
---

# Principles

How to carry them out is the runbook [Build a change in layers](/base/runbooks/build-in-layers.md); the rules every agent obeys are the [agents policy](/base/policies/agents-in-this-repo.md). Each principle here says why it holds and which run taught it.

1. **The session that judges does not build.** The router plans with the owner and reviews each code change on its pushed head; the worker builds, a code change through the workflow, where builders work in their own worktrees and open draft PRs and fresh-context reviewers read only the PR. *Why:* a session that both builds and judges grades its own work, and loses half-done work to compaction[^dec-0006]. *Evidence:* in A5 the fresh-context review found four defects in the git-facts script the builder had delivered, and a separate fix agent corrected them[^s-a5]. On PR #75 the owner chose an inline fix by the session that had verified it, with each new assertion shown failing on revert, for the two defects that opening it in Obsidian found[^s-ov8-fix]. On 2026-11-10 the main session built okf-3vg.1 and okf-3vg.2 itself; one fresh-context review still found a crash on a kind holding an abstract kind and an instance linted twice through an alias, both fixed before the merge[^s-lessons]. Pull request #133 was built inline with no reviewer; tests, lint and CI passed, and two defects of the page it built reached main[^dec-0006].
2. **The ticket's text lives in the tracker**, never only in a session's scratch folder. *Why:* scratch folders are not kept. *Evidence:* the A2 ticket files were gone and were rebuilt from the beads, where their text had been stored[^s-lost].
3. **Measure a proposed check against the repo's own data before the ticket is written.** Run the idea over `knowledge/`, `examples/` and the fixtures and count what it would report. *Why:* a check specified in the abstract meets real data in the pre-flight, and each stop costs a round with the owner. *Evidence:* A2 needed four pre-flights: a secret pattern matching 176 ADR file names, checks firing on the repo's accepted ADRs, a verification older than a migration[^s-a2].
4. **Read the whole source before stating what it holds.** A claim about code or data names what was read. *Why:* a claim from a partial read is passed on as fact and is caught only by the next check, if any. *Evidence:* the agent said `mask_secrets` had token-prefix patterns and that every ledger row linked a concept; the pre-flights found neither was true[^s-a2b][^s-a4].
5. **An agent's report is a claim.** Verify on a fresh checkout of the pushed ref, and compare lint's `--json` between main and the PR. *Why:* the report may be wrong, truncated or about another state than what was pushed[^runbook]. *Evidence:* the main session's own comparison of lint output between main and a PR was wrong until it was redone[^s-hollow], and the A5 review found defects in what the builder had delivered[^s-a5].
6. **A check proves something only if it can fail.** Give every verification a case that must fail, or a control that must be found. *Why:* a comparison of two empty results says "same". *Evidence:* a comparison read the key `items`, which does not exist, and compared two empty lists[^s-hollow]; the secret-masking check counted the planted token three times in the source as its control[^s-secret]; the audit script was tried in a throwaway repository with cases that must report[^s-a5].
7. **Classify findings against the ticket's bar, not the reviewer's label, and leave waiving the bar to the owner.** A finding over which items of the bar conflict, or which a not-blocking ruling would waive, goes to the owner, and the workflow's script holds that rule, not the classifier. *Why:* the bar was written before the review, with the owner; a reviewer's label was not, and a classifier that sets an item of the bar aside decides what only the owner decides. *Evidence:* a secret echoed by `BAD_STATUS` and `BROKEN_LINK` was labelled a fix, and was blocking because the bar named "a secret value printed anywhere"[^s-secret]; on pull request #107 the classifier quoted the bar item "a file outside the closed list" and still ruled the finding not blocking, reasoning that the bar contradicted itself (tracker item okf-6y2, fixed by pull request #167).
8. **Unattended runs need the machine awake, and interrupted work is kept.** Keep the machine awake for the length of the run; save an interrupted builder's work as a local WIP commit, resume the workflow from that branch so the cached pre-flight is reused, and squash before the PR. *Evidence:* the A2 builder died when the machine slept, with 25 files uncommitted[^s-sleep].
9. **An owner's decision is asked as a structured question, with a recommendation**, and settles only what it names; what a builder can settle from the context is written into the ticket instead. *Why:* a decision in a chat reply is easy to misread and leaves no record; a builder left to guess picks one reading silently. *Evidence:* A2's three rounds of owner questions[^s-a2]; in A3 the builder found the ticket inconsistent on `--no-profile` and took the consistent reading, which the agent then confirmed[^s-a3]; every decision of the session was asked this way[^s-owner].
10. **Irreversible and outward actions go through the owner's own words.** Merging, publishing a release and deleting remote branches are done on the owner's written instruction naming them, or by the owner. *Why:* they reach past the repo and cannot be taken back quietly. *Evidence:* the owner ran the remote branch deletions and named each merge and the release[^s-a1][^s-branches][^s-release].
11. **Check a release on a bundle outside the repo before announcing it.** *Why:* the repo's own bundles are kept clean, so they cannot show what an upgrade reports elsewhere. *Evidence:* the v0.9.0 notes missed `FRAGMENT_NO_LEDGER`, which another bundle reported 26 times on its first run[^s-release].
12. **Verify in the tool that reads the output.** A change whose output another tool reads (Obsidian, a platform, a CI runner) is opened in that tool, on a clean checkout, before it merges. *Why:* tests that compare the output with the script's own constants, and reviewers who read the diff, share the author's assumptions about the tool. *Evidence:* PR #75 passed seven proven criteria and two fresh-context reviewers; a fresh clone opened in Obsidian showed `app.json` rewritten on open and 13 `index.md` files in the views[^s-ov8].
13. **Every option of an owner's question gets the same depth.** Each option says what it does, what it costs and when it is the right one, at a similar length; the recommended one is marked, not argued alone. *Why:* reasoning given to one option and not the others steers the owner toward it. *Evidence:* in the interviewing repo the recommended option carried a median of 146 characters of reasoning and each alternative 29, and the owner kept accepting; this repo's questions on 2026-11-10 gave the recommended option most of the reasoning[^s-lessons].
14. **Merge the commit that was reviewed.** Reviewers record the head commit they read, and the merge goes through only while the head is still that commit; a head that moved is reviewed again. *Why:* code that lands between the review and the merge reaches main unreviewed, under a message that does not describe it. *Evidence:* in the inline repo a session kept writing into the working tree after handing off, and a pull request merged code nobody had reviewed[^s-lessons].

A principle that becomes a decision is an ADR, which this doctrine then links; a rule that comes out of it is added to the agents policy[^adr-0028].

# Related

* [Rules for agents working in this repo](/base/policies/agents-in-this-repo.md)
* [Build a change in layers](/base/runbooks/build-in-layers.md)
* [DEC-0006: Two sessions maintain this repository, a router that plans and reviews and a worker that builds](/base/decisions/DEC-0006-two-sessions-three-kinds-of-change.md)
* [DEC-0003: Where things go](/base/decisions/DEC-0003-where-things-go.md)
* [2026-11-04 · Building the knowledge audit and v0.9.0 with agent workflows](/fragments/2026-11-04-audit-build-session.md)
* [2026-11-06 · Building the Obsidian viewer setup (okf-ov8) with an agent workflow](/fragments/2026-11-06-obsidian-viewer-build.md)
* [2026-11-10 · How two other repos build with agents, and what this repo takes from them](/fragments/2026-11-10-build-lessons-from-two-repos.md)

[^dec-0006]: DEC-0006, Context (worked examples) and decisions 2 and 3.
[^adr-0028]: DEC-0003, decisions 7 and 8.
[^runbook]: Build a change in layers, Warnings.
[^s-a1]: The 2026-11-04 session, "A1 merged".
[^s-lost]: The 2026-11-04 session, "Ticket files lost".
[^s-a2]: The 2026-11-04 session, "A2, first pre-flight" to "A2, third pre-flight".
[^s-a2b]: The 2026-11-04 session, "A2, second pre-flight".
[^s-sleep]: The 2026-11-04 session, "Builder killed by sleep".
[^s-secret]: The 2026-11-04 session, "A2 review: a secret printed".
[^s-hollow]: The 2026-11-04 session, "A hollow comparison".
[^s-a3]: The 2026-11-04 session, "A3".
[^s-a4]: The 2026-11-04 session, "A4".
[^s-a5]: The 2026-11-04 session, "A5".
[^s-branches]: The 2026-11-04 session, "Branch hygiene".
[^s-release]: The 2026-11-04 session, "v0.9.0".
[^s-owner]: The 2026-11-04 session, "How the owner decided".
[^s-ov8]: The 2026-11-06 session, "What the tests and reviewers passed".
[^s-ov8-fix]: The 2026-11-06 session, "The fix".
[^s-lessons]: The 2026-11-10 fragment, "The inline repo", "The interviewing repo" and "The comparison".
