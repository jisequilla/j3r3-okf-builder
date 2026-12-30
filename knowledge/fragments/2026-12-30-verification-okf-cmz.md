---
type: Knowledge Fragment
title: 2026-12-30 · Verification of the release runbook after okf-6i3, in a structured question
description: The structured question that asked the owner to verify the Publish a plugin version runbook after its steps 1 and 3 were brought in line with the override block and the pr-message workflow that okf-6i3 built (tracker item okf-cmz), and the owner's answer confirming it at the version named.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-30T11:46:21Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "bca70480cdea416ec1450bc97941ba9c9b81c7fd" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T11:46:21Z }
---

# Record

On main at commit bca7048, the change not yet committed. One structured question, single-select, with the options "Yes, verified" (described as: "Adds verified by human:jisequilla at the time of this answer, keeps status: stable, and records this question and answer as a verification fragment (SDR-0022).") and "Needs a change" (described as: "Say what to change; I edit the runbook, take a new generated.at and ask again.").

1. Header "Runbook", answered by 2026-12-30T11:46:21Z:

   > Verify Publish a plugin version (knowledge/base/runbooks/release-version.md) at generated.at 2026-12-30T11:45:41Z (okf-cmz). Step 1 now says: after a pull request is opened, its body gets a three-line block, BEGIN_COMMIT_OVERRIDE, `<title> (#<number>)`, END_COMMIT_OVERRIDE, and that line is the changelog line. Why: release-please 17.6.0 parses the squash commit with @conventional-commits/parser 0.4.1 and drops a commit it cannot parse; GitHub re-wraps the body at 72 columns, so a word directly followed by ( can land at the start of a line and fail as a footer; release-please reads the block from the body instead of the commit. The pr-message workflow (.github/workflows/pr-message.yml, running build/pr_message/check.mjs) fails a PR with no block, with a first line not exactly its title and number, or with a block that does not parse. It runs again on every edit of the title or body, and the release PR (head release-please--branches--main--components--okf-builder) is not checked. It cites a new fragment of your eight answers. Step 3 now says: release-please changes the release PR only when it runs again (gh run rerun <id>, or the next push to main). Then compare: every feat or fix commit since the last tag that touches the plugin has a line (git log --format='%h %s' v<last>..origin/main -- plugin/okf-builder), and the last release-please run's log holds no 'commit could not be parsed' for a squash commit. A PR merged with a merge commit gets its line once per commit that carries it, as #80 did in 0.11.0. The other steps are unchanged. Is it right?

   The owner's answer: "Yes, verified".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Publish a plugin version at 2026-12-30T11:45:41Z | — | verified | [Publish a plugin version](/base/runbooks/release-version.md) |
