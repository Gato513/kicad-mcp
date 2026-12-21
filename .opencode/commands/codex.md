---
description: Revisión independiente con Codex de la unidad terminada (relevo completo, AGENTS.md §6 y §16)
---

Corré la revisión independiente de Codex. Unidad o foco indicado por el usuario: $ARGUMENTS

1. **Unidad exacta.** Si el usuario no la dio, tomá `<base>..HEAD`, donde `<base>`
   es `git merge-base origin/master HEAD`. Confirmá que el árbol esté limpio
   (`git status --short`); si hay cambios sin commit, decilo e incluilos en el pedido.
2. **Pedido.** Escribí en el scratchpad un archivo de pedido con:
   - la unidad (`base..head` con hashes) y qué se quiso lograr;
   - los criterios de aceptación (de la entrega en `.agentes/` si existe, o los
     del ciclo);
   - qué verificaste vos (DoD, con resultados literales);
   - si es una re-revisión, los hallazgos que el delta pretende cerrar, con
     la instrucción de juzgar solo eso y los defectos nuevos dentro del delta;
   - el formato de respuesta de `docs/proceso/FLUJO-HIBRIDO-MULTIAGENTE-v2.md`
     §5 (VEREDICTO, UNIDAD REVISADA, …, HALLAZGOS con severidad y
     `archivo:línea`) y "Modo read-only: no modifiques nada".
3. **Ejecución.** El binario está en nvm y no en el PATH. Corrélo en segundo
   plano, sin esperar en un bucle:
   `PATH="$(dirname "$(ls -1 ~/.nvm/versions/node/*/bin/codex | tail -1)"):$PATH" codex review - < <pedido> > <salida> 2>&1`
   Cuando termine, mostrá el bloque final (`sed -n '/^codex$/,$p' <salida>`).
4. **Resultado.** Informá el veredicto y los hallazgos en pocas líneas. Ante
   `MAJOR`/`BLOCKER` dentro del alcance, repará según `AGENTS.md` §9 y volvé a
   correr `/codex` sobre el delta. Los `MINOR`/`NOTE` se registran y no abren
   ronda. Registrá el veredicto en el reporte de sesión o en el Log de la
   entrega.
