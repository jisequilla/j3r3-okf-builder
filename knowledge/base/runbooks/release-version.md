---
type: Runbook
title: Publish a plugin version
description: Steps to release a new version of okf-builder on every platform.
tags: [runbook, release]
status: stable
owner: human:jisequilla
stale_after: 2027-04-30T00:00:00Z
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-30T11:45:41Z }
verified: [{ by: human:jisequilla, at: 2026-11-09T10:56:05Z }, { by: human:jisequilla, at: 2026-11-14T17:40:06Z }, { by: human:jisequilla, at: 2026-12-30T11:46:21Z }]
---

# Trigger

release-please's open release pull request holds changes that must reach users ([DEC-0005](/base/decisions/DEC-0005-release-please.md)).

# Steps

1. Each change reaches main as a squash-merged pull request whose title follows Conventional Commits ([DEC-0005](/base/decisions/DEC-0005-release-please.md) decisions 2 to 4): `feat:` or `fix:` for a change to the plugin (`plugin/okf-builder/`), text included; `docs:`, `test:`, `build:`, `ci:` or `chore:` for anything else, which never raises the version; a pull request that changes `.claude-plugin/marketplace.json` raises its top-level `version` by hand; `!` and a `BREAKING CHANGE:` footer when a bundle that passed lint would fail it; CI has run `just test` and `just lint` on it and checked the title. After the pull request is opened, its body gets a block of three lines, `BEGIN_COMMIT_OVERRIDE`, `<title> (#<number>)` and `END_COMMIT_OVERRIDE`; that line is the changelog line. release-please 17.6.0 parses the squash commit with `@conventional-commits/parser` 0.4.1 and drops a commit it cannot parse, with no changelog line and no say in the version; GitHub re-wraps the pull request's body at 72 columns when it writes the squash commit, so a word directly followed by `(` can land at the start of a line, where the parser reads it as a footer and fails; release-please reads the block from the pull request's body in place of the commit. The `pr-message` workflow (`.github/workflows/pr-message.yml`, running `build/pr_message/check.mjs`) fails a pull request whose body has no block, whose block's first line is not exactly its title and number, or whose block does not parse, and runs again on every edit of the title or body; the release pull request itself (head `release-please--branches--main--components--okf-builder`) is not checked ([the owner's answers](/fragments/2026-12-30-pr-override-block-answers.md)). If a decision changed, it carries a new ADR (`okf-capture`) recorded in `knowledge/log.md`.
2. release-please keeps the release pull request `chore(main): release <version>` up to date on every push to main: `version` in `plugin/okf-builder/.claude-plugin/plugin.json` and the version's section in `plugin/okf-builder/CHANGELOG.md`, from the pull requests that touched the plugin. To set a version the titles would not give, merge a commit with the footer `Release-As: <version>`.
3. Read the release pull request: the version is the one intended, and each changelog line says what changed for users. To fix a line, add to the body of the merged pull request it came from a block `BEGIN_COMMIT_OVERRIDE` … `END_COMMIT_OVERRIDE` holding the corrected title; release-please rewrites the line on its next run. An edit made by hand on the release pull request's branch is overwritten by the next push to main. release-please changes the release pull request only when it runs again: re-run its last run (`gh run rerun <id>`) or wait for the next push to main. Then compare: every `feat` or `fix` commit since the last tag that touches the plugin has a line in the release pull request (`git log --format='%h %s' v<last>..origin/main -- plugin/okf-builder`), and the last release-please run's log holds no `commit could not be parsed` for a squash commit. A pull request merged with a merge commit gets its line once for each of its commits that carries it, as #80 did in 0.11.0.
4. On the release pull request's branch: `claude plugin validate plugin/okf-builder/.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`.
5. The owner merges the release pull request. release-please tags `v<version>` and creates the GitHub release with the changelog section as notes; the `release-please` workflow checks out the tag, runs `just all` and attaches `okf-builder.plugin`, `dist/okf-copilot-pack.zip`, `dist/m365/okf-builder-m365.zip` and `dist/m365/okf-knowledge-architect-m365.zip`.
6. Check that the release carries the four files (`gh release view v<version>`). Claude Code: `/plugin marketplace update`.
7. Record the release in `knowledge/log.md` in one line naming the version, in a `docs:` pull request.
8. Deliver platform packages: see [Export platform packages](/base/runbooks/export-projections.md).

# Rollback

Delete the GitHub Release and the tag, and republish the previous version; users' bundles do not change with the plugin version.
