---
type: Knowledge Fragment
title: 2026-12-29 · okf-tickets details and SDR-0031's follow-up line, the owner's answers
description: The structured questions of 2026-12-29 in the router session on how okf-tickets writes its fragment, reads an earlier version of a handoff and knows a concept changed, where those three answers live in the knowledge, and how to correct SDR-0031's follow-up line, with every option offered and the owner's answers.
tags: [fragment, skills, tracker, projections, distillation]
status: draft
occurred_at: 2026-12-29
origin: Claude Code session in this repository (okf-router-session); the tracker records okf-jel and okf-zvn.2
participants: [human:jisequilla, okf-builder/claude-fable-5-2]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-29T10:23:01Z }
---

# Record

The router asked these questions in the router session on 2026-12-29, in two dialogs, and sent their text to the worker session; the text below is copied from it. Q1 to Q3 were one dialog, asked on main at commit 01f337b before tracker item okf-jel was released; Q4 and Q5 a second dialog, on main at commit d451064 after pull request #199 merged. All are single-select, and the owner added no notes to any answer. "(Recommended)" is part of the label as shown.

Q1. Header "Fragment".
Question: "okf-jel (the okf-tickets skill): ADR-0046 says the delivery keeps one fragment with the approved proposal and that nothing updates it afterwards, but not its distillation_status. A pending fragment stops the delivery from closing (CLOSED_LOOSE_END, OKF-STANDARD line 217). How is that fragment written?"

- "Distilled, tracker ledger (Recommended)": "Written once with distillation_status: distilled and a ledger of one row per ticket whose Concept is `tracker`, which lint accepts as covered (OKF-STANDARD line 544). It never blocks the closing and nothing edits it later, as decision 6 says. Cost: a fragment marked distilled that okf-distill never read."
- "Pending, like any fragment": "Written through okf-fragment with distillation_status: pending. The delivery cannot close until someone runs okf-distill on it, which then edits its status and ledger, against decision 6's 'nothing updates it afterwards'. Gain: every fragment follows one path, with no exception to explain."

Answer: "Distilled, tracker ledger (Recommended)".

Q2. Header "Old version".
Question: "okf-jel: ADR-0046 decision 2 lets the person name a version of the handoff other than the latest, but the working tree holds only the current refs. What does okf-tickets read when an earlier version is named?"

- "Read it at its commit (Recommended)": "For an earlier version it reads projection.yaml and the cited concepts as of that version entry's `commit`, through git. Where the session has no git or the commit is not found, it says so and stops, creating nothing. The latest version is read from the working tree. Cost: a path that only works with git, and one more behaviour to test."
- "Latest only": "It proposes only from the latest version, read from the working tree, and refuses an earlier one saying why. Simplest and works on every platform. Cost: it narrows decision 2's 'a version the person names', so ADR-0046 would need a short superseding decision or a correction with you."

Answer: "Read it at its commit (Recommended)".

Q3. Header "Changed".
Question: "okf-jel: decision 8 has a later run list the existing tickets 'whose cited concept changed', and the fragment of decision 6 keeps what each ticket cites. How does a later run know a concept changed?"

- "A sha256 per concept in the fragment (Recommended)": "The fragment records, for each ticket, each cited concept's path and its sha256 at approval, as a composed projection records its refs. A later run compares each with the file now. Works without git and is exact. Cost: the skill needs a way to hash a file; where the session has none it says it cannot tell what changed and lists every existing ticket for the person to check."
- "Git history since the earlier version": "The fragment keeps paths only; a later run asks git which cited files changed between the earlier version's commit and the new one. Nothing extra stored. Cost: needs git and real commits in `versions` (the example's commit is made up), and gives nothing on platforms without git."

Answer: "A sha256 per concept in the fragment (Recommended)".

Q4. Header "3 answers".
Question: "PR #199 (okf-jel) is merged and verified, so okf-zvn.2, the epic's closing knowledge ticket, can be written. Your three answers of 2026-12-29 on okf-tickets (fragment written distilled with a tracker ledger; an earlier version read at its commit; a sha256 per concept) go beyond ADR-0046. Where do they live in the knowledge?"

- "A fragment, cited by the System concept (Recommended)": "okf-zvn.2 keeps the three questions and answers as one fragment, and plugin-okf-builder.md says what the skill does on those three points, citing it. ADR-0046 stays as verified: the answers fill in decisions 2, 6 and 8 without contradicting them. Smallest change. Cost: someone reading only ADR-0046 does not see them."
- "A new decision that supersedes ADR-0046": "A new ADR restates ADR-0046 with the three points added and supersedes it; ADR-0046 becomes superseded. One decision holds everything. Cost: a whole decision rewritten and verified again for three details, and kdd-knowledge was just told ADR-0046."
- "A short decision beside ADR-0046": "A new ADR holding only the three points, which ADR-0046 links through Related (a new verification of ADR-0046 for that one line). Each point is a verified decision. Cost: two decisions to read for one skill, and two verifications."

Answer: "A fragment, cited by the System concept (Recommended)".

Q5. Header "SDR-0031".
Question: "SDR-0031's Consequences say okf-waq changes the okf-projection skill 'and its manifest template'. No such template exists and none was changed; the error came from my decision ticket. SDR-0031 is verified. What does okf-zvn.2 do about it?"

- "Correct the line, verify again (Recommended)": "okf-zvn.2 removes 'and its manifest template' from that follow-up line, and you verify SDR-0031 again. The decision's points do not change, only a wrong statement in a follow-up action, so no superseding decision is needed. Cost: one more concept in the verification round."
- "Leave it, say it in the System concept": "SDR-0031 stays byte for byte. scripts-okf.md, describing what okf-waq built, says no template changed. Nothing verified is touched. Cost: the decision keeps a false sentence for whoever reads it alone."

Answer: "Correct the line, verify again (Recommended)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Q1: the proposal's fragment is written distilled with a tracker ledger | — | applied | [okf-builder plugin](/base/systems/plugin-okf-builder.md) |
| Q2: an earlier version of the handoff is read at its commit through git | — | applied | [okf-builder plugin](/base/systems/plugin-okf-builder.md) |
| Q3: the fragment keeps a sha256 per cited concept | — | applied | [okf-builder plugin](/base/systems/plugin-okf-builder.md) |
| Q4: the three answers live in this fragment, cited by the System concept | — | applied | [okf-builder plugin](/base/systems/plugin-okf-builder.md) |
| Q5: SDR-0031's follow-up line no longer names a manifest template | — | applied | [SDR-0031](/base/decisions/standard/SDR-0031-projection-parent-refs.md) |
