# S53 — Rendimiento de Freerouting 2.4.1: ¿el multihilo u otros ajustes acortan el ruteo sin degradar el resultado?

- **Hecho cuando (demo):** hay una tabla en `docs/investigacion/53-freerouting-rendimiento.md` con tiempos, incompletes y DRC de un board chico/medio, a 1 hilo y con el ajuste, que muestra si hay ganancia clara, y una recomendación (adoptar, descartar o ADR).
- **Fecha límite:** sin fecha · **Entorno objetivo:** local (Freerouting headless + `pcbnew` del sistema; KiCad vivo solo para FR-03)
- **Fuera de alcance:** cambios de código en `src/` (BACKLOG: "Sin avance de código hasta tener evidencia"); exponer ajustes en `route_board` (requiere ADR, ver D2); progreso MCP de `route_board`.
- **Rama:** `sesion/53-freerouting-rendimiento` · **Verificación base:** `uv run ruff check`, `uv run ruff format --check`, `uv run mypy src/`, `uv run pytest -m "not integration and not integration_gui and not integration_gui_slow"` (igual que la CI)
- **Estado:** propuesta
- **Referencias:** `docs/BACKLOG.md` §F-V3-ROUTER-TIMEOUT-HARD (tarea S53 y corrida de 3600 s de S52); `docs/historico/sesiones/52-reporte.md`; `src/kicad_mcp/bridge/autoroute.py`; `~/.config/freerouting/freerouting.json`; `validation-suite/level-b/anavi-macro-pad-12/` (63 fp, ruteo previo de ~25–60 min)

## Pedido original (textual)

> **Tarea asignada a la sesión 53 (decisión del humano, 2026-10-11):**
> investigación de rendimiento de Freerouting 2.4.1, acotada: (1) leer
> `~/.config/freerouting/freerouting.json` y la CLI/docs de 2.4.1 para listar
> ajustes de hilos y de pass/optimizador (`-mt`, `-mp`, etc.); (2) probar en un
> board chico/medio (no HackRF) si el multihilo cambia el tiempo sin degradar el
> resultado; (3) sólo si hay ganancia clara, una corrida de HackRF One de ≤1 h
> con el ajuste. Si hay que exponerlo en `route_board`, es cambio de contrato
> (ADR). Sin avance de código hasta tener evidencia.

## Autorizaciones

- **Sin preguntar:** leer configuración y documentación; correr Freerouting headless sobre **copias** de los boards en el scratchpad (nunca sobre `working/` ni sobre fixtures); escribir `docs/investigacion/53-*.md`, el reporte de sesión y esta entrega; commits locales en `sesion/53-freerouting-rendimiento`.
- **Preguntar:** push, merge, cambios en `src/` o en `tests/`, cambios en `~/.config/freerouting/freerouting.json`, la corrida de HackRF (FR-03, hasta 1 h de cómputo).

## Slices

Estados: ☐ pendiente · → en curso · ✓ verificado · ⏸ pausado · ✗ descartado. Prioridad: Must, Should, Could. Si un slice no puede empezar sin otro, anotá `tras <ID>` en su resultado.
Elegible: ☐ o →, sin una decisión pendiente que lo bloquee y con sus `tras` en ✓; en el orden de la tabla.
Modo de prueba: **A** aceptación primero (el test se escribe y se ve fallar antes de implementar, y no se edita para pasar a verde): obligatorio si el slice toca dinero, permisos o aislamiento entre tenants, integridad de datos, idempotencia o estados difíciles de revertir · **C** caracterización: un refactor, el mismo test pasa antes y después · **D** directa: el resto, con verificación observable.

| ID | Prioridad | Modo | Resultado visible | Aceptación → prueba (dónde) | Rol | Estado | Commit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| FR-01 | Must | D | Tabla de ajustes de Freerouting 2.4.1 (hilos, pass, optimizador) con valor actual, efecto y fuente | Cada opción citada sale de `--help` del jar 2.4.1, de `freerouting.json` o de la documentación oficial, con su línea o URL; incluye qué pasa hoy en `autoroute.py` (qué flags se pasan) → lectura + `java -jar … --help` (local) | build | ☐ | |
| FR-02 | Must | D | Medición en un board chico/medio (`anavi-macro-pad-12`, o `anavi-dev-mic` si el primero no completa en 60 min) a 1 hilo frente al ajuste | Al menos 2 corridas por configuración, por la variabilidad de F-D6-01; registra tiempo total, incompletes por pass y DRC final; un ajuste con menos tiempo pero más incompletes o más DRC cuenta como "degrada" → corridas headless sobre copias (local). Tras FR-01 | build | ☐ | |
| FR-03 | Should | D | Corrida de HackRF One ≤1 h con el ajuste ganador | Solo si FR-02 da ganancia clara (D1); compara incompletes por pass contra la corrida de S52 (pass 1: 1018 → pass 2: 703 a ~34 min) → `route_board(timeout_s=3600)` o Freerouting headless (en vivo). Tras FR-02 | build | ☐ | |
| FR-04 | Could | D | Recomendación final: adoptar (con ADR para `route_board`), configurar solo en `freerouting.json`, o descartar | Documento con la decisión pendiente D2 resuelta o planteada con evidencia → revisión de Codex (`/codex`). Tras FR-02 | profundo | ☐ | |

## Punto de reanudación

- **Último verificado:** ninguno · **En curso:** ninguno — siguiente acción: aprobar la entrega y `/hacer FR-01` · **Sin commit:** nada
- **Modelo efectivo:** a definir al ejecutar · **Bloqueos:** ninguno (JAR 2.4.1 y JDK 27 configurados en `~/.zshenv`; Fase 0 sin FAIL)

## Decisiones pendientes (del usuario)

- D1 · Qué cuenta como "ganancia clara" para pasar a FR-03 · opciones: (a) ≥30 % menos tiempo con incompletes y DRC iguales o mejores, en todas las corridas; (b) cualquier mejora consistente · recomendación: (a), porque la variabilidad entre corridas observada en F-D6-01 hace que una mejora chica no se distinga del ruido · bloquea FR-03.
- D2 · Si el ajuste ganador se expone en `route_board` (parámetro nuevo, requiere ADR y entra en F3 si suma códigos) o queda como configuración de máquina en `freerouting.json` · recomendación: decidir con la evidencia de FR-02; si alcanza con `freerouting.json`, no tocar el contrato · bloquea la parte de implementación posterior a FR-04 (fuera de esta entrega).

## Decisiones tomadas

<!-- <fecha> <ID>: <decisión> — <evidencia: archivo:línea, fuente o prueba> -->

## Log

- 2026-12-21: entrega creada como propuesta a partir del BACKLOG (tarea S53, decisión de Gato del 2026-10-11).
- 2026-12-21 (antes de FR-01, investigación de herramientas, corregido tras la revisión de Codex): el `--help` del jar 2.4.1 describe `-mt <n>` como hilos de la optimización, pero el bytecode del camino headless dice otra cosa (`javap` sobre el jar instalado): `CliSettings` traduce `mt` → `router.max_threads`, y ese campo lo lee `AutoroutePassRunner` (pases de ruteo). El optimizador usa `router.optimizer.max_threads`. Hoy `freerouting.json` tiene **`router.max_threads: 1`** y `router.optimizer.max_threads: 1`, y `autoroute.py:700-702` solo pasa `-mp`. Eso es coherente con el ~105 % de CPU (un núcleo) que midió S52 durante el pass 1. **Hipótesis para FR-02:** subir `router.max_threads` (vía `-mt` o `freerouting.json`) acorta el pass 1. FR-01 confirma en el log qué valor queda efectivo; FR-02 mide por separado los pases y la optimización.
