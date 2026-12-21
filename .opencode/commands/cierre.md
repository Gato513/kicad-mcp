---
description: Cierre de ciclo — DoD, reporte de sesión, BACKLOG, Codex (/codex), entrega y handoff §13
---

Prepará el cierre del ciclo actual. Unidad o contexto indicado por el usuario: $ARGUMENTS

1. **Unidad exacta.** Identificá base y HEAD (`git log --oneline <base>..HEAD`)
   y los archivos tocados. Si la unidad no está clara, preguntá antes de seguir.
2. **DoD.** Cargá la skill `verificar-dod` y ejecutala sobre la unidad. No
   declares nada terminado sin la evidencia literal.
3. **Reporte de sesión.** Si el ciclo merece uno, redactá o actualizá
   `docs/historico/sesiones/<NN>-reporte.md` con la forma de los reportes
   recientes (p. ej. `52-reporte.md`): resumen ejecutivo, cambios (commits),
   hallazgos, verificación (qué se corrió y qué **no**, con motivo), auditoría
   y pendiente.
4. **BACKLOG.** Actualizá solo los ítems que esta unidad cambió. Un ítem
   cerrado se mueve a `docs/historico/BACKLOG-cerrados.md` y deja una línea en
   §"Cerrados archivados" (regla "Cómo mantener este documento"). Un hallazgo
   fuera de scope se registra y no se corrige en silencio.
5. **Auditoría de Codex.** Si la unidad todavía no fue revisada y aplica algún
   disparador de `AGENTS.md` §6 ("Recordatorio de auditoría"), corré `/codex`
   sobre la unidad exacta: con el relevo completo corre por defecto
   (`AGENTS.md` §16).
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
