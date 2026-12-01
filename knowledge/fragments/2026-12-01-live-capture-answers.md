---
type: Knowledge Fragment
title: 2026-12-01 · Live capture, the owner's answers
description: The structured questions of 2026-12-01 in the router session on a live capture for okf-builder, what a batch writes, what was said but not decided, approval, consent, the skill's form and neutrality, the Microsoft 365 agent and what happens when the event ends, with every option offered and the owner's answers, distilled into ADR-0043.
tags: [fragment, skills, capture, distillation]
status: draft
occurred_at: 2026-12-01
origin: Claude Code session okf-router-session in this repository, on 2026-12-01; the tracker records okf-a2y and okf-a2y.1
participants: [human:jisequilla, okf-builder/claude-fable-5-2]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-01T19:24:56Z }
---

# Record

The idea came from a working session with a colleague in another project, on 2026-12-01, where a session followed the live transcript and confirmed what it understood in batches. That session is not part of this record: this repository is public, and the only record kept is the owner's own questions and answers. Where a question named the colleague, the router wrote [redacted].

The router asked these questions in the router session on 2026-12-01 and copied them into tracker record okf-a2y.1; the text below is copied from it. All are single-select unless said. "(Recomendado)" is part of the label as shown. Q4 also showed a preview per option, not part of this record.

Q1, header "Tickets", multi-select: "¿Cuáles de estas lecciones de la sesión con [redacted] quieres que yo (el router) escriba como tickets en el tracker de okf-builder? No libero nada al worker hasta que lo digas."

- "Captura en vivo": "Ticket nuevo: un modo escucha-y-propone para okf-fragment y okf-distill, que lee una reunión en curso por tandas y confirma cada tanda con la persona, con filtro de ruido (bromas)."
- (three other options, on other tickets, are not part of this record)

Answer: all four options chosen, among them "Captura en vivo".

Q4, header "Qué escribe": "En la captura en vivo de okf-builder, ¿qué deja escrito en knowledge/ cada tanda confirmada durante la llamada?"

- "Nada hasta el final (Recomendado)": "Durante la llamada la sesión solo pregunta y guarda tus respuestas. Al terminar escribe UN fragmento con la transcripción final y propone la destilación con esas respuestas ya puestas. Sin cambio en el estándar. Riesgo: si la sesión muere a media llamada se pierden las respuestas, no la transcripción."
- "Un fragmento por tanda": "Cada tanda es un fragmento propio, numerado e inmutable, con la regla que ya existe. Sin cambio en el estándar y sobrevive a una sesión muerta. Contras: una llamada de 2 horas da unos 40 ficheros, y el texto congelado a media llamada puede diferir de la transcripción final."
- "Un fragmento abierto que crece": "Un solo fragmento con un estado nuevo, capture_status: open, al que se añade cada tanda hasta cerrarlo. Sobrevive a una sesión muerta y da un solo fichero. Exige una decisión que sustituya a SDR-0017 (el registro deja de ser inmutable mientras está abierto) y cambios en lint."

Answer: "Nada hasta el final (Recomendado)".

Q5, header "Intuición": "Lo dicho pero no decidido (lo que la sesión con [redacted] llamó intuición): ¿cómo lo trata la captura en vivo, dado que okf-distill ya manda una propuesta sin validar a decision_status: proposed o a una Open Question?"

- "Usar lo que ya existe (Recomendado)": "La captura en vivo usa las dos rutas actuales de okf-distill (decisión proposed u Open Question) y okf-a2y no espera a okf-d69. Yo anoto en okf-d69 que está cubierto en parte y queda para revisar después de probar."
- "Decidir okf-d69 primero": "okf-a2y espera: primero se decide si intuición es un estado, un tipo local o un valor nuevo, y la captura en vivo se construye sobre eso."
- "Juntar los dos tickets": "Cierro okf-d69 dentro de okf-a2y y una sola decisión cubre la captura en vivo y el nivel intuición."

Answer: "Usar lo que ya existe (Recomendado)".

Q6, header "Aprobación": "Las respuestas que la persona da en vivo durante la llamada, ¿cuentan ya como aprobación de la destilación al terminar, o la persona aprueba otra vez el conjunto?"

- "Se aprueba el conjunto al final (Recomendado)": "Al terminar, okf-distill muestra la propuesta entera con cada ítem marcado 'confirmado en vivo HH:MM' o 'corregido en vivo HH:MM', y la persona la aprueba una vez. Motivo: lo dicho después puede anular lo confirmado antes (el nombre del puerto cambió tres veces en la llamada con [redacted])."
- "Lo confirmado en vivo ya está aprobado": "Al terminar se aplica sin volver a preguntar lo que se confirmó en vivo; solo se pregunta por lo que quedó sin confirmar. Más rápido, pero un ítem anulado más tarde en la llamada puede entrar."

Answer: "Se aprueba el conjunto al final (Recomendado)".

Q7, header "Consentimiento": "¿Cuándo pregunta la captura en vivo por el consentimiento de los participantes a un registro literal y por la visibilidad del repositorio?"

- "Antes de la primera tanda (Recomendado)": "Al arrancar pregunta: ¿los participantes aceptan un registro literal?, y dice si el repositorio es público cuando puede saberlo. Sin un sí, no empieza a escuchar. Evita trabajo perdido como el de okf-ldj."
- "Al arrancar y otra vez antes de escribir": "Pregunta al arrancar y lo vuelve a confirmar al terminar, justo antes de escribir el fragmento, por si alguien se unió después o cambió de opinión."
- "Solo antes de escribir": "Escucha y pregunta por tandas sin más; el consentimiento se pregunta al terminar. Si es no, no se escribe nada y lo confirmado se pierde."

Answer: "Al arrancar y otra vez antes de escribir".

Q8, header "Forma": "¿Dónde vive la captura en vivo dentro del plugin okf-builder?"

- "Sección 'Live capture' en okf-fragment (Recomendado)": "Una sección nueva en okf-fragment/SKILL.md, como 'Backfill', con un paso neutral: leer lo nuevo desde la última tanda y confirmarlo con la persona. okf-distill gana un párrafo para leer esas respuestas. El reloj (cada 3 minutos) y el encendido y apagado quedan fuera del plugin, en okf-6yj. No nombra Granola ni ningún proveedor."
- "Skill nueva okf-live": "Una skill aparte, okf-live, que llama a okf-fragment y okf-distill al terminar. Más fácil de descubrir, pero es una skill más para los exportadores y puede chocar con el límite de skills del agente de Microsoft 365."

Answer: "Skill nueva okf-live".

Q9, header "Neutralidad": "¿La skill okf-live nombra la herramienta de transcripción y la cadencia, o se queda neutral y eso lo pone la sesión que la ejecuta?"

- "Neutral: una ejecución es una tanda (Recomendado)": "okf-live no nombra Granola ni ningún proveedor, ni cada cuánto corre. Cada ejecución lee lo nuevo desde la tanda anterior y pregunta. La cadencia y el encendido y apagado los pone la sesión (okf-6yj). Así funciona también en Copilot y Gemini, que no tienen bucle."
- "La skill trae la cadencia": "okf-live dice 'repite cada 3 minutos hasta que la persona diga que terminó', sin nombrar proveedor de transcripción. En un host sin bucle, la persona la relanza a mano."
- "La skill nombra Granola": "okf-live dice cómo leer la llamada en curso de Granola y la cadencia. Más directa de usar hoy; ata la skill a un proveedor (AGENTS.md regla 5 lo desaconseja)."

Answer: "Neutral: una ejecución es una tanda (Recomendado)".

Q10, header "Microsoft 365": "El agente de Microsoft 365 solo admite 8 skills y ya tiene 8. ¿Qué hago con okf-live ahí?"

- "Fuera de las 8 (Recomendado)": "okf-live no entra en el agente de Microsoft 365, igual que okf-projection y okf-migrate. Sí se añade a la lista del agente de Claude, que no tiene límite (ADR-0017 dice que eso no necesita decisión)."
- "Entra y sale otra": "okf-live entra en las 8 de Microsoft 365 y sale una de las actuales; la que salga la decidimos en el ticket de código."

Answer: "Fuera de las 8 (Recomendado)".

Q11, header "Al terminar": "Al terminar el evento, ¿okf-live pasa a destilar enseguida o espera a que alguien que estuvo confirme el fragmento, como pide hoy okf-fragment?"

- "Destila enseguida (Recomendado)": "Las tandas confirmadas en vivo cuentan como la confirmación del registro por quien estuvo allí. Al terminar escribe el fragmento y propone la destilación en el mismo paso. La decisión lo dice como excepción explícita a la regla de okf-fragment."
- "Espera la confirmación": "Al terminar escribe el fragmento y se detiene, como okf-fragment hoy. La persona confirma el registro y lanza okf-distill aparte; las respuestas en vivo viajan con la sesión hasta entonces."

Answer: "Espera la confirmación".

(Q2 and Q3 of the session, on other tickets, are not part of this record. The numbers are the router's, in the order asked.)

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Q1: a live capture for okf-fragment and okf-distill, with jokes kept out of a batch | — | added | [ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) |
| Q4: nothing is written in knowledge/ until the event ends, then one fragment with the final transcript | — | added | [ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) |
| Q5: what was said but not decided takes okf-distill's routes, a proposed decision or an Open Question | — | added | [ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) |
| Q6: the person approves the whole change set once, each item marked confirmed or corrected live | — | added | [ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) |
| Q7: consent to a verbatim record and the repository's visibility are asked at the start and again before writing | — | added | [ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) |
| Q8: a new skill, okf-live | — | added | [ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) |
| Q9: the skill is neutral, one run is one batch | — | added | [ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) |
| Q10: okf-live stays out of the Microsoft 365 agent's 8 and joins the Claude agent's skills | — | added | [ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) |
| Q11: when the event ends okf-live writes the fragment and stops until the record is confirmed | — | added | [ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) |
| The skill and what names it: a paragraph in okf-distill, the Claude agent's skills list, the READMEs, the exporters' skill tables | action item | tracker item okf-a2y.2 | [ADR-0043](/base/decisions/architecture/ADR-0043-live-capture.md) |
