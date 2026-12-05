---
type: Knowledge Fragment
title: 2026-12-05 · Verification of OKF scripts after the 'Rename vault' warning and the renamed-bundle hint, in a structured question
description: The structured question that asked the owner to verify the System concept OKF scripts after it was brought in line with pull request #181 (tracker item okf-r3f), and the owner's answer confirming it at the version named.
tags: [fragment, verification, review]
status: draft
occurred_at: 2026-12-05T22:39:54Z
origin: Claude Code session in this repository (okf-worker-session)
participants: [human:jisequilla, okf-builder/claude-opus-5-5]
distillation_status: distilled
repository: { url: https://github.com/jisequilla/j3r3-okf-builder, commit: "3e676dec2a05975202646c2a064ed01b5ee0036c" }
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-05T22:39:54Z }
---

# Record

On main at commit 3e676de, the change not yet committed. One structured question, with the options "Yes, verified" (described as: "Record your verification at this version, keep the answer as a fragment, add the log.md entry.") and "No, change it" (described as: "It stays unverified. Say in the notes what to change; I rewrite it and ask again."), asked in the same dialog as a question on how the change reaches main, answered "One branch, one PR".

> Do you verify 'OKF scripts' (knowledge/base/systems/scripts-okf.md) at generated.at 2026-12-05T22:38:37Z, as okf-r3f leaves it after PR #181? The preview lists each change; the full text is in the file.

The preview listed, for the row on `okf_obsidian.py`: Obsidian names a vault after its folder, so 'Rename vault' renames the bundle's folder on disk, and every successful run ends with a line saying so, that it must not be used and that renaming the folder back undoes it; a vault with a name of its own is not possible, since the owner's probe of 2026-12-05 opened a symbolic link to a copy of a bundle and Obsidian showed the vault under the real folder's name, renamed the real folder and left the link broken; without `index.md`, each directory directly inside the parent of the path asked for that holds `index.md` and the setup (`.obsidian/app.json` or `knowledge.base`) named on stderr after the error, in name order, as the bundle perhaps renamed, with the name to rename it back to, nothing renamed or written and nothing read outside that parent; and the output column ending with the 'Rename vault' line, exit 2 without `index.md` carrying those lines. For the row on `okf_lint.py`: when the bundle is not found (the path asked for is not a directory, or with no path no `knowledge/index.md` from the cwd upwards), the 'bundle not found' error followed on stderr by the same lines, looked for beside the path asked for or, with no path, in the cwd; and exit 2 when the bundle is not found.

The owner's answer: "Yes, verified".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| OKF scripts, after pull request #181 | — | verified | [OKF scripts](/base/systems/scripts-okf.md) |
