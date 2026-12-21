---
description: Cierre de ciclo — DoD, reporte de sesión, BACKLOG, Codex (/codex), entrega y handoff §13
---

Prepará el cierre del ciclo actual. Unidad o contexto indicado por el usuario: $ARGUMENTS

1. **Unidad exacta.** Identificá base y HEAD (`git log --oneline <base>..HEAD`)
   y los archivos tocados. Si la unidad no está clara, preguntá antes de seguir.
2. **DoD.** Cargá la skill `verificar-dod` y ejecutala sobre la unidad. No
   declares nada terminado sin la evidencia literal.
3. **Revisión de Codex (antes del reporte).** Con el relevo completo, cada
   unidad terminada pasa por `/codex` (`AGENTS.md` §16) sobre el rango fijo de
   commits del paso 1, si todavía no tiene revisión. Las únicas excepciones son
   las de "No corresponde" de `AGENTS.md` §6 (exploración read-only, reportes,
   typos); si aplicás una, declaralo. La lista de disparadores de §6 sirve para
   recordar la revisión, no para filtrarla. Ante `MAJOR`/`BLOCKER`, si la
   reparación cabe en el objetivo y el alcance y queda presupuesto, reparar y
   volver a correr `/codex` sobre el delta antes de seguir. Si exige ampliar el
   alcance, una decisión reservada (§3) o ya no queda presupuesto (§11), detener
   el cierre y devolver la decisión a Gato (`AGENTS.md` §9).
4. **Reporte de sesión.** Si el ciclo merece uno, redactá o actualizá
   `docs/historico/sesiones/<NN>-reporte.md` con la forma de los reportes
   recientes (p. ej. `52-reporte.md`): resumen ejecutivo, cambios (commits),
   hallazgos, verificación (qué se corrió y qué **no**, con motivo), auditoría
   y pendiente.
5. **BACKLOG.** Actualizá solo los ítems que esta unidad cambió. Un ítem
   cerrado se mueve a `docs/historico/BACKLOG-cerrados.md` y deja una línea en
   §"Cerrados archivados" (regla "Cómo mantener este documento"). Un hallazgo
   fuera de scope se registra y no se corrige en silencio. El reporte y el
   BACKLOG van en un commit propio, fuera de la unidad revisada (un reporte no
   dispara una revisión recursiva, `AGENTS.md` §4).
6. **Entrega.** Si hay una entrega activa en `.agentes/`, dejala coherente con
   los pasos de `/cerrar` (filas, punto de reanudación, memoria
   `entrega/<slug>`).
7. **Handoff.** Cerrá con el bloque de `AGENTS.md` §13:

```text
CICLO / OBJETIVO:
ROL / PRODUCTOR:
BASE + UNIDAD EXACTA:
RESULTADO:
EVIDENCIA / TESTS:
HALLAZGOS + VEREDICTO:
PENDIENTE + DESTINATARIO SIGUIENTE:
```

Push, PR y merge solo si el humano los autorizó explícitamente en la sesión (`AGENTS.md` §3).
