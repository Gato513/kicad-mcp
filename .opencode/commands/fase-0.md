---
description: Fase 0 obligatoria — verifica el entorno al iniciar una sesión de trabajo
---

Ejecutá la Fase 0 de `CLAUDE.md` §"Comandos":

1. Corré `python3 scripts/verificar_entorno.py` desde la raíz del repo con tu
   herramienta de shell (no adivines su salida).
2. Resumí el resultado: modo detectado (`unit` / `integration` /
   `integration_gui`), y cada FAIL y WARN con su remediación literal.
3. Aplicá la regla de `CLAUDE.md`:
   - FAIL con remediación dentro de tus permisos (p. ej. `uv sync`): resolvé y
     volvé a correr el script.
   - FAIL fuera de tus permisos (instalar KiCad, habilitar el API server):
     detené las tareas que dependen de eso y entregá al humano la instrucción
     exacta que imprimió el script.
   - Los WARN no bloquean: anotalos para el reporte de sesión.
4. Mostrá rama actual, base y estado dirty (`git status -sb`), separando el
   estado dirty previo de lo que vaya a producir esta sesión (`AGENTS.md` §12).
5. Si la tarea va a tocar KiCad vivo o Freerouting, cargá la skill
   `preparar-kicad-vivo`: el script no verifica el `KICAD_MCP_JAVA_EXE` efectivo.

Contexto adicional del usuario (puede estar vacío): $ARGUMENTS
