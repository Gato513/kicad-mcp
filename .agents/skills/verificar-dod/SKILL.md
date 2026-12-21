---
name: verificar-dod
description: Corre y reporta la Definition of Done de kicad-mcp (ruff, format, mypy, pytest offline, igual que la CI, más los tests de integración que correspondan al cambio). Usar antes de cada commit y antes de declarar terminada una unidad.
---

# Verificar la Definition of Done

Fuente normativa: `CLAUDE.md` §"Definition of Done" y `.github/workflows/ci.yml`.
Esta skill no agrega reglas: ejecuta esas y exige reportar evidencia literal.

## 1. Los cuatro controles de la CI (siempre)

Correr desde la raíz del repo, en este orden, y anotar el resultado literal
(última línea de cada uno):

```bash
uv run ruff check
uv run ruff format --check
uv run mypy src/
uv run pytest -m "not integration and not integration_gui and not integration_gui_slow"
```

- La suite offline incluye `tests/test_tool_catalog_parity.py`, que compara las
  tools expuestas con las filas de `docs/specs/tool-catalog.md`. Si falla,
  falta actualizar el catálogo en el mismo commit (DoD 3).
- **Para iterar más rápido (no reemplaza los controles de arriba):**
  `uv run --no-sync dmypy run -- src/` mantiene mypy en caliente entre
  corridas (`dmypy stop` al terminar). Para cerrar, `uv run mypy src/`.
- La CI corre con `uv sync --frozen` sobre Python 3.11. Si falla algo
  localmente que en la CI no fallaría (o al revés), decilo; no lo tapes.
- `ruff check --fix` y `ruff format` solo se aplican sobre archivos de la
  unidad en curso. Si un archivo ajeno falla, es un hallazgo fuera de scope
  (`AGENTS.md` §12): se registra y no se corrige en silencio.
- Un golden que falla **no** se arregla editándolo (F1). Reportá el diff.

## 2. Integración según lo que tocó el cambio

| El cambio toca... | Además correr | Requisito |
|---|---|---|
| `bridge/` o cualquier tool que habla con KiCad | `uv run pytest -m integration` | KiCad abierto (ver skill `preparar-kicad-vivo`) |
| `route_board`, `fill_zones`, `add_zone`, zonas o keepouts | el test `integration_gui_slow` de regresión correspondiente: **es gate del merge** | KiCad GUI + Freerouting |
| Solo docs, o solo comentarios y docstrings (aunque estén en un `.py` de `bridge/` o de `route_board`) | nada más | — |

La tabla mira **qué comportamiento cambió**, no en qué archivo cayó el cambio:
la DoD exige las pruebas de integración que correspondan a la tool tocada
(`CLAUDE.md` §"Definition of Done" punto 2). Si la diferencia en un `.py` no
altera código ejecutable, declaralo en el reporte ("solo comentarios") y no
corras el gate con KiCad.

Si el requisito no está disponible (KiCad cerrado, sin JAR), **no** se
mockea el bridge para que pase: se declara "no corrido" con el motivo, como en
`docs/historico/sesiones/51-reporte.md` §Verificación.

## 3. Chequeos de contrato

- ¿Se agregó o cambió una tool? `docs/specs/tool-catalog.md` se actualiza en el
  mismo commit. Los códigos existentes no se renombran (F3). Smoke del
  ejecutable real por stdio (handshake + `tools/list`, sin KiCad):
  `npx -y @modelcontextprotocol/inspector@2.20.0 --cli uv run --no-sync kicad-mcp -- --method tools/list`.
  Con `--method tools/call --tool-name health` se prueba una llamada.
- ¿Se introdujo o modificó un contrato arquitectónico? Hace falta un ADR en
  `docs/adr/`, citado desde el código. El criterio es la naturaleza del cambio,
  no su tamaño.
- ¿`pyproject.toml` cambió para agregar dependencias? Eso requiere aprobación
  humana (F5): detener y proponer.

## 4. Formato del reporte

```text
DoD — <unidad: commit o rango>
- ruff check: <resultado literal>
- ruff format --check: <resultado literal>
- mypy src/: <resultado literal>
- pytest offline: <N passed, ...>
- integration: <resultado | no corrido: motivo>
- integration_gui_slow: <resultado | no aplica | no corrido: motivo>
- catálogo/ADR/F1–F5: <ok | detalle>
```

Después, si corresponde, recordar la auditoría de Codex según los
disparadores de `AGENTS.md` §6 ("Recordatorio de auditoría").
