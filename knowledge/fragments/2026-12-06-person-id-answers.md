---
type: Knowledge Fragment
title: 2026-12-06 · Where the id of the person at the keyboard comes from, the owner's answers
description: The structured questions of 2026-12-06 in the router session on where a skill gets the human id of the person it works with, which git value becomes that id, which skills follow the rule, whether it is recorded first as a decision and how two ids for one person are avoided, with every option offered and the owner's answers, distilled into ADR-0045.
tags: [fragment, skills, actors, provenance]
status: draft
occurred_at: 2026-12-06
origin: Claude Code session okf-router-session in this repository, on 2026-12-06; the tracker records okf-tg5
participants: [human:jisequilla, okf-builder/claude-fable-5-2]
distillation_status: distilled
generated: { by: okf-builder/claude-opus-5-5, at: 2026-12-06T07:57:35Z }
---

# Record

The router asked these questions in the router session on 2026-12-06 and copied them into tracker record okf-tg5; the text below is copied from it, in Spanish as asked. All are single-select. "(Recomendado)" is part of the label as shown. Where an option is given without a description, the record holds none. The answer to "Id persona" was written by the owner in the question's free-text field, and is copied as written.

- Header "Id persona": "okf-tg5 sigue en esquema: ninguna skill aprende el id de la persona que está al teclado, así que `generated.by` sale con el id del modelo (o `human:unknown` una vez) y las entradas de log de okf-distill no nombran quién aprobó. Antes de detallarlo necesito tu decisión: ¿de dónde sale ese id?" Options: "Preguntarlo una vez por sesión", "Leerlo de git y confirmar", "Dejar el id del agente", "Dejarlo para más adelante". Answer, written by the owner: "leerlo de git y si no lo tiene pregutarlo una vez por session y confimar, o sea una mezvla entre 1 y 2".
- Header "Valor de git": "Para okf-tg5: ¿qué valor de git se convierte en el id de la persona? okf-init ya lo hace hoy con la parte del correo antes de la @, confirmándolo. Ejemplo con tu configuración: el correo da `human:jisequilla`; el nombre daría algo como `human:jeremias-de-isequilla`." Options: "Correo, antes de la @ (Recomendado)", "Id ya usado en el bundle, si coincide", "Nombre de git en kebab-case". Answer: "Nombre de git en kebab-case".
- Header "Alcance": "¿A qué skills se aplica la regla (git, y si no hay, preguntar una vez por sesión; confirmar siempre)? Hoy okf-fragment y okf-capture escriben `generated.by` sin preguntar, okf-distill pide «approved by human:<id>» sin paso para obtenerlo y okf-review dice «ask for it»." Options: "Las cuatro, misma frase (Recomendado)", "Solo fragment, capture y distill". Answer: "Las cuatro, misma frase (Recomendado)".
- Header "Decisión": "¿La regla se registra antes como decisión? Cambia cómo cuatro skills obtienen un dato que sube el nivel de confianza (`human:`), y el agente de kdd-knowledge comparte esa mecánica." Options: "Sí, un ADR corto primero (Recomendado)", "No, directo al ticket de código". Answer: "Sí, un ADR corto primero (Recomendado)".
- Header "Dos ids": "Antes de escribir el ADR, un choque con lo que ya existe. Elegiste el nombre de git en kebab-case. Con tu configuración eso propone `human:jeremias-de-isequilla`, pero este bundle te tiene como `human:jisequilla` en todas tus verificaciones, y okf-init deriva hoy el id del correo. Sin más regla, la misma persona acabaría con dos ids. ¿Cómo lo resuelvo en la decisión?" Options: "Nombre en kebab-case, pero antes el id que ya use el bundle (Recomendado)", described as "La skill busca en el bundle un `human:` cuya forma coincida con el nombre o el correo de git; si lo hay, propone ese; si no, el nombre en kebab-case. okf-init cambia a la misma regla. Ejemplo aquí: propone `human:jisequilla`; en un bundle nuevo: `human:jeremias-de-isequilla`."; "Nombre en kebab-case siempre; la confirmación corrige"; "Vuelvo al correo antes de la @". Answer: "Nombre en kebab-case, pero antes el id que ya use el bundle (Recomendado)".

The owner's identity appears in these questions only as the id this repository already uses for them (`human:jisequilla`) and the id their git name would give.

The answer to "Dos ids" says a `human:` id whose form matches git's name or e-mail. The router read "matches" as equality with one of the two forms, the part of `git config user.email` before the `@` or `git config user.name` in kebab-case; the owner accepted that reading when releasing the record, and confirms or corrects it when verifying ADR-0045.

# Distillation

| Item | Kind | Outcome | Concept |
|---|---|---|---|
| Id persona: the id is read from git and, when git gives none, asked once per session; confirmed in both cases | — | added | [ADR-0045](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md) |
| Valor de git: the value git gives is `user.name` in kebab-case | — | added | [ADR-0045](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md) |
| Alcance: the rule holds for okf-fragment, okf-capture, okf-distill and okf-review, in the same words | — | added | [ADR-0045](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md) |
| Decisión: the rule is recorded as a short decision before the code | — | added | [ADR-0045](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md) |
| Dos ids: a `human:` id the bundle already uses that matches git is proposed before git's name, and okf-init changes to the same rule | — | added | [ADR-0045](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md) |
| The skills learn and confirm the id as ADR-0045 says | action item | tracker item okf-tg5, its code layer | [ADR-0045](/base/decisions/architecture/ADR-0045-person-at-the-keyboard.md) |
