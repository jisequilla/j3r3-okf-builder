---
type: Term
title: Actor
description: "Identifier of who produced or verified content: human:<id>, process:<id> or <agent>/<version>."
tags: [domain, glossary, okf]
status: stable
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-06T09:43:14Z }
verified: [{ by: human:jisequilla, at: 2026-11-09T10:55:23Z }, { by: human:jisequilla, at: 2026-12-06T09:44:16Z }]
---

# Definition

Identifier of who produced or verified content: human:<id>, process:<id> or <agent>/<version>.

The `human:<id>` of the person working with a skill is the one that person confirmed, proposed from an id the bundle already uses or from their git identity ([ADR-0045](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md)); it is never guessed.

# Where it appears

* [Standard](/base/references/okf-standard.md)
* [ADR-0045](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md)
