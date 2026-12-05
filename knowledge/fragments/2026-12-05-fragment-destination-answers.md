---
type: Knowledge Fragment
title: 2026-12-05 · Where a fragment's bundle is chosen, the owner's answers
description: The structured questions of 2026-12-05 in the router session on how a new fragment's bundle is chosen when the bundle in reach holds open operational instances, a record about both a unit of work and how such work is done, the pending fragments of several bundles and a closed instance, with every option offered and the owner's answers, distilled into ADR-0044.
tags: [fragment, skills, capture, distillation, operational-bundles]
status: draft
occurred_at: 2026-12-05
origin: Claude Code session okf-router-session in this repository, on 2026-12-05; the tracker records okf-rn6
participants: [human:jisequilla, okf-builder/claude-fable-5-2]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-05T22:41:34Z }
---

# Record

The router asked these questions in the router session on 2026-12-05 and copied them into tracker record okf-rn6; the text below is copied from it, in Spanish as asked. All are single-select. "(Recomendado)" is part of the label as shown. Where an option is given without a description, the record holds none.

- Header "Destino": "Cuando el bundle tiene instancias operativas abiertas, ¿cómo decide okf-fragment a cuál va un fragmento nuevo?" Options: "Del registro, y si no, pregunta (Recomendado)", described as "Si el registro nombra la unidad de trabajo (su id o su título, p. ej. 'req-0001' o 'Refund status webhook'), va a esa instancia y lo dice antes de escribir. Si no la nombra, pregunta a la persona con el bundle de dominio y cada instancia abierta como opciones."; "Pregunta siempre"; "Donde corre la sesión, pero lo dice". Answer: "Del registro, y si no, pregunta (Recomendado)".
- Header "Mixto": "Un fragmento que trata de las dos cosas (una reunión de la petición req-0001 que además cambia cómo se hacen las peticiones): ¿dónde vive y cómo llega lo duradero al dominio?" Options: "En la instancia; sube al cerrar (Recomendado)", described as "El registro vive en la instancia. Lo duradero llega al bundle de dominio cuando la instancia se cierra y se promueve, como ya dice SDR-0024. Un solo registro, sin duplicar."; "En la instancia; lo duradero sube ya"; "En el dominio". Answer: "En la instancia; sube al cerrar (Recomendado)".
- Header "Pendientes": "Cuando pides 'procesa los fragmentos pendientes' desde la raíz y hay pendientes en el dominio y en instancias abiertas, ¿qué hace okf-distill?" Options: "Los lista por bundle y pregunta (Recomendado)", described as "Muestra los pendientes del dominio y de cada instancia abierta, y pregunta cuál destilar; cada fragmento se destila en el bundle que lo contiene."; "Solo el bundle actual". Answer: "Los lista por bundle y pregunta (Recomendado)".
- Header "Cerradas": "¿Puede una instancia cerrada (como req-0002) recibir un fragmento nuevo?" Options: "No; va al dominio y la enlaza (Recomendado)", described as "Una instancia cerrada nunca se ofrece como destino, porque está congelada (SDR-0024). Un registro sobre ella va al bundle de dominio y puede enlazarla."; "No; y se avisa de reabrir". Answer: "No; va al dominio y la enlaza (Recomendado)".

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Destino: the destination is settled before writing, from the record when it names the unit of work, else by asking the person with the domain bundle and each open instance as the choices | — | added | [ADR-0044](/base/decisions/architecture/ADR-0044-fragment-destination.md) |
| Mixto: a record about both lives in the instance, and what lasts reaches the domain bundle when the instance closes and is promoted | — | added | [ADR-0044](/base/decisions/architecture/ADR-0044-fragment-destination.md) |
| Pendientes: okf-distill lists the pending fragments by bundle and asks, and distills each into the bundle that holds it | — | added | [ADR-0044](/base/decisions/architecture/ADR-0044-fragment-destination.md) |
| Cerradas: a closed instance is never a destination; a record about it goes to the domain bundle and may link it | — | added | [ADR-0044](/base/decisions/architecture/ADR-0044-fragment-destination.md) |
| okf-fragment, okf-distill, okf-capture and the knowledge-architect agent settle the destination as ADR-0044 says, exercised on the example bundle | action item | tracker item okf-84w | [ADR-0044](/base/decisions/architecture/ADR-0044-fragment-destination.md) |
