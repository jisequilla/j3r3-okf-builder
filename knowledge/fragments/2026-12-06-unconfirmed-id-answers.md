---
type: Knowledge Fragment
title: 2026-12-06 · The person who confirms no id, human:unknown and closing with no id, the owner's answers
description: The structured questions of 2026-12-06 in the router session on what a skill writes when the person confirms no id, whether lint treats human:unknown, and whether okf-distill closes an instance with no id confirmed, with every option offered and the owner's answers, distilled into the okf-builder plugin concept and tracker items.
tags: [fragment, skills, actors, provenance]
status: draft
occurred_at: 2026-12-06
origin: Claude Code session okf-router-session in this repository, on 2026-12-06; the tracker records okf-wo1, okf-29b and okf-ovq
participants: [human:jisequilla, okf-builder/claude-fable-5-2]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-06T09:43:14Z }
---

# Record

The router asked these questions in the router session on 2026-12-06 and copied them into tracker record okf-ovq; the text below is copied from it, in Spanish as asked. All are single-select. "(Recomendado)" is part of the label as shown. Where an option is given without a description, the record holds none. The first two were asked for the code layer of [ADR-0045](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md) (okf-wo1), the third for okf-29b.

- Header "Sin confirmar": "Para la capa de código del ADR-0045 (okf-wo1) falta un caso que el ADR no cierra: la persona aporta un registro pero no confirma ningún id («prefiero no decirlo»). `generated.by` es obligatorio, así que algo hay que escribir o no escribir. ¿Qué hace la skill?" Options: "Escribe el id del agente y lo dice (Recomendado)", described as "El fragmento se guarda con `generated.by: okf-builder/<modelo>` y el cierre avisa: «no está firmado con tu id porque no lo confirmaste». No se pierde el registro y no se inventa ningún `human:`."; "No escribe hasta que confirme", described as "La skill se detiene: «necesito tu id para firmar este registro». Nada se guarda. Más estricto; un registro puede quedarse sin capturar." Answer: "Escribe el id del agente y lo dice (Recomendado)".
- Header "human:unknown": "El lint acepta hoy `generated.by: human:unknown`, que una ejecución escribió en la revisión del #184. El ADR-0045 lo dejó sin decidir. ¿Lo trato?" Options: "No por ahora (Recomendado)", described as "Con la regla nueva las skills ya no lo escriben. Cambiar el lint tocaría el estándar y podría hacer fallar bundles que hoy pasan. Queda anotado en el backlog."; "Sí, un aviso del lint". Answer: "No por ahora (Recomendado)".
- Header "Cierre sin id": "Punto que dejaste para después (okf-29b): al cerrar una instancia, okf-distill ejecuta `okf_close.py --by human:<quien aprueba>`, y el script solo acepta un id `human:`. Si la persona no confirmó ningún id en la sesión, ¿qué hace la skill? Ejemplo: cierras req-0001 y a la pregunta «¿eres human:maria?» respondes «prefiero no decirlo»." Options: "No cierra sin un id confirmado (Recomendado)", described as "La skill dice: «cerrar una instancia la congela y queda a nombre de quien lo aprueba; necesito tu id para cerrarla», y no ejecuta el script. Cerrar es poco frecuente y difícil de deshacer; el script no cambia."; "Cierra a nombre del agente"; "Lo decido más adelante". Answer: "No cierra sin un id confirmado (Recomendado)". This third answer is recorded in the fragment only: the skill does not apply it yet (okf-29b), so no concept states it as built.

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Sin confirmar: when the person confirms no id, the skill writes `okf-builder/<model>`, no `human:` id, and says so in its close | — | added | [okf-builder plugin](/base/systems/plugin-okf-builder.md) |
| human:unknown: lint does not treat it for now | — | not treated | no concept (lint unchanged for now; the skills no longer write it; a backlog note) |
| Cierre sin id: okf-distill does not close an instance without a confirmed id | action item | tracker item okf-29b | tracker |
