---
name: okf-live
description: Follows an event in progress, a meeting or a working call, one batch per run. States what it understood from the new part of the transcript as numbered items, asks the person which items stand, keeps each answer in the session and writes nothing in knowledge/ while the event goes on; when the event ends, asks for consent again, writes one fragment through okf-fragment and stops before distilling. Use when the user says “follow this meeting live”, “capture this call as it happens”, “here is the next part of the transcript”, “what did you understand so far”, “the meeting ended”, “okf live”, or hands the new text of an event still in progress.
---

# okf-live

Follows an event while it is in progress, so that what the session understood is put to the people while they are still there to correct it. One run is one batch. It writes nothing until the event ends, then writes one fragment with the final transcript and stops: distilling it is `okf-distill`'s work, later.

This skill names no transcription tool and no cadence. The person or the session hands it the new text of the transcript; how often it runs, and how listening is turned on and off, belong to the session that runs it.

## Before the first batch

1. **Ask two things, before anything else**, with a structured question where the host has one: whether the repository is public, and whether the participants agree to a verbatim record of the event in it. Unless they agree, do not start: no batch is made and nothing is written.

## Each batch (one run)

2. **Take only what is new**: the text the person or the session hands over since the previous batch. The session keeps where the previous batch ended; never read the earlier text again as new.
3. **State what you understood as numbered items**, each in one sentence with the HH:MM of its passage when the transcript carries times: a decision, a fact, a definition, a question nobody answered, an action item with its owner. What was said but not decided is offered as such, marked *not decided*: it is not turned into a decision here. Jokes and asides are not offered as items.
4. **Ask which items stand**, with a structured question where the host has one. For each item the person confirms it or corrects it.
5. **Keep each answer** in the session: the item, whether it was confirmed or corrected, the correction, and HH:MM, the timestamp of the passage in the transcript or, when the transcript carries no times, the time the person answered. While the event is in progress, write nothing in knowledge/: keep each answer in the session.

An item marked *not decided* stays so in the session. Later, `okf-distill` routes it by its step 4, as a decision with `decision_status: proposed` or as an Open Question.

## When the event ends

6. **The event ends when the person says so.** Take the final transcript the person or the session hands over.
7. **Consent, a second time.** Ask again before writing whether the repository is public and whether the participants agree to a verbatim record in it; unless they agree, write nothing.
8. **Write one fragment** with the final transcript, following `okf-fragment` steps 1 to 9: its rules for the bundle, the cleaning, the file name, the template, the log, the index and lint hold as they are written there. The fragment's `# Record` is the transcript only: the live answers are not written into it, nor anywhere else in the bundle.
9. **Close.** Stop here: do not distill until someone who was there has confirmed the record. Ask the person to confirm the record with someone who was there, as `okf-fragment` step 9 does. The live answers stay in the session: `okf-distill`, run on this fragment in the same session, shows each answer on the item it covers.
