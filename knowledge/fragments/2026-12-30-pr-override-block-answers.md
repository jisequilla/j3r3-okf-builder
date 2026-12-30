---
type: Knowledge Fragment
title: 2026-12-30 · The override block every pull request carries and the pr-message check, the owner's answers
description: The structured questions of 2026-12-29 and 2026-12-30 in the router and worker sessions on how to stop release-please dropping commits it cannot parse (tracker items okf-6i3 and okf-cmz), with the options offered and the owner's answers, distilled into the release runbook.
tags: [fragment, release, ci]
status: draft
occurred_at: 2026-12-30
origin: Claude Code sessions in this repository (okf-router-session and okf-worker-session); the tracker records okf-6i3 and okf-cmz
participants: [human:jisequilla, okf-builder/claude-fable-5-2, okf-builder/claude-opus-5-5]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T11:54:59Z }
---

# Record

Q1 to Q6 were asked by the router in the router session; their text is copied from the description of tracker item okf-cmz. Q7 and Q8 were asked by the worker in the worker session and are copied from that session. All are single-select. "(Recommended)" is part of the label as shown.

Q1 (2026-12-29).
Question: "To stop release-please dropping commits in later releases (filed as okf-6i3): the parser fails when a squash body has a parenthesis inside parentheses or one left open at a line break, and the repository squashes with the pull request's title plus its whole body. Which prevention should I plan?"

Options: "CI check plus runbook step (Recommended)", "Squash with the title only", "Runbook step only".

Answer: "CI check plus runbook step (Recommended)".

The cause this question states was found wrong later: the parser fails on a line that begins with a word directly followed by `(`, and GitHub's re-wrapping of the body puts such words at the start of a line.

Q2 (2026-12-29).
Question: "The kdd-knowledge message is sent and the worker has the log.md line. I'm starting okf-6i3 (catch a pull request release-please cannot parse, before merge). How should the CI check read the message?"

Options: "The same parser, pinned (Recommended)", "Our own check in Python", "Both".

Answer: "The same parser, pinned (Recommended)".

Q3 (2026-12-29).
Question: "The check enforces a new rule: a pull request's title and body must parse as release-please reads them. DEC-0005 (release-please) says titles follow Conventional Commits and says nothing about bodies. Where is the rule written down?"

Options: "Runbook and AGENTS.md rule 7 (Recommended)", "A new decision too", "Only the CI check".

Answer, in the owner's words: "i think runbook, and agents.md rule 7 as you recomend, but one question should we have rules in agents.md or should we move them to .claude/rules as project rules?"

Q4 (2026-12-30, after the review of pull request #204 at 3d61f1a).
Question: "PR #204 (okf-6i3) builds my ticket correctly, but my ticket was wrong: GitHub re-wraps a pull request's body at 72 columns when it writes the squash commit, so the check, which reads the unwrapped body, passes nine of the ten pull requests release-please dropped. How should the check close this gap?"

Options: "Require an override block (Recommended)", "Imitate GitHub's wrapping", "Forbid word( anywhere", "Close #204, runbook only".

Answer: "Require an override block (Recommended)".

Q5 (2026-12-30).
Question: "The override block's line becomes the changelog line. The pull request link in the changelog, like (#201 /%E2%80%A6), comes only from the text (#201) in that line, and the number exists only after the pull request is opened. What must the check require of the override's first line?"

Options: "Title plus (#number), exact (Recommended)", "Title, number optional".

Answer: "Title plus (#number), exact (Recommended)".

Q6 (2026-12-30).
Question: "release-please's own release pull request (branch release-please--…, like #90) has no override block, and the check would run on it whenever you edit its title or body. How should the check treat it?"

Options: "Skip it, saying so (Recommended)", "Check it like any other".

Answer: "Skip it, saying so (Recommended)".

Q7 (2026-12-30, after the review of pull request #204 at d8151aa). Header "Release skip".
Question: "The new PR-message check (PR #204, okf-6i3) doesn't check release-please's own release PR. Today it skips any PR whose branch name starts with `release-please--`, so a normal or fork branch given that name would skip the check too. The real release branch is `release-please--branches--main--components--okf-builder`, opened by app/github-actions (checked on #90). Which rule should the skip follow?"

- "Full branch name (Recommended)": "Skip only when the branch is exactly release-please--branches--main--components--okf-builder. Any other branch, including one starting release-please--, must carry the override block. The ticket's rule 1 and self-test row 12 change, so the router edits the ticket and I run a fix round."
- "Full name and author": "Skip only when the branch is that exact name AND the PR author is github-actions. This is the tightest rule; the check also has to be given the PR author."
- "Keep the prefix": "Leave it as built, matching on release-please-- alone. Only your own agents push branches here, so the gap stays open on purpose. No further fix round."

Answer: "Full branch name (Recommended)".

Q8 (2026-12-30). Header "Entry guard".
Question: "The router passed PR #204 at d8151aa. Your answer on the release skip (match the full branch name) means another fix round. A second problem can fail open: check.mjs's entry guard skips the whole check and exits 0 without a word when the script is started through a symlinked path. CI is not affected today; I reproduced it locally via /tmp → /private/tmp. Should the same fix round also fix the entry guard?"

- "Same fix round (Recommended)": "Make the guard compare the script's real path (realpathSync) in the same round as the full-name skip. The router re-checks one diff and the PR merges with neither gap."
- "Separate follow-up bead": "This round changes only the release skip; the entry guard goes into a new bead for later. PR #204's diff stays smaller."

Answer: "Same fix round (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Q1: a CI check plus a runbook step | — | applied | [Publish a plugin version](/base/runbooks/release-version.md) |
| Q2: the check reads the message with release-please's parser, pinned | — | applied | [Publish a plugin version](/base/runbooks/release-version.md) |
| Q3: the rule is written in the runbook and AGENTS.md rule 7 | — | applied | [Publish a plugin version](/base/runbooks/release-version.md) |
| Q3's side question, whether the rules stay in AGENTS.md or move to .claude/rules: answered in the router session on 2026-12-29, 'Both: shared rules stay, add scoped ones' | — | pending: tracked as a work item (okf-464) | tracker |
| Q4: every pull request carries an override block | — | applied | [Publish a plugin version](/base/runbooks/release-version.md) |
| Q5: the block's first line is exactly the title and number | — | applied | [Publish a plugin version](/base/runbooks/release-version.md) |
| Q6: the release pull request is skipped | — | applied | [Publish a plugin version](/base/runbooks/release-version.md) |
| Q7: only the exact release head ref is skipped | — | applied | [Publish a plugin version](/base/runbooks/release-version.md) |
| Q8: the entry guard reads the script's real path | — | applied | no concept (a change to build/pr_message/check.mjs only, built in pull request #204) |
