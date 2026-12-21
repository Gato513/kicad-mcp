# CONTEXT.md — kicad-mcp

Consolidado desde `docs/historico/CONTEXT-v7.md` (post-sesión 24, 2026-07-23)
en la reorganización documental de 2026-07-24. Visión de largo plazo para que
un arquitecto externo entienda el sistema, sus decisiones y su estado sin
revisar el histórico completo. No es el punto de entrada del agente ejecutor
— para eso está `CLAUDE.md` + `docs/ROADMAP.md` + `docs/BACKLOG.md` (ver
`docs/INDEX.md`).

Este documento **resume**; no duplica. El detalle de cada decisión vive en
`docs/DECISIONES.md`, la dirección estratégica vigente en `docs/ROADMAP.md` (hoja de ruta v5),
los pendientes priorizados en `docs/BACKLOG.md`. La cronología completa de
sesiones, métricas comparativas y hallazgos técnicos puntuales quedan en
`docs/historico/CONTEXT-v7.md`, `docs/historico/CONTEXT-cronologia-fases-3-4.md`
y `docs/historico/sesiones/`.

---

## Coordinación multiagente vigente

Desde 2026-08-10 el trabajo híbrido usa un ciclo orientado a objetivos:
Claude Chat propone una unidad completa; ChatGPT realiza una auditoría previa
única; Claude Code ejecuta investigación, implementación y pruebas dentro del
alcance; Codex revisa la unidad terminada; Claude recibe el estado y cierra o
propone el objetivo siguiente. Gato conserva objetivo, alcance, excepciones,
publicación, push, PR y merge.

El piloto S40–S48 se conserva como evidencia histórica. Demostró que la
separación de roles es útil, pero que auditorías recursivas, contratos extensos
y empaquetado obligatorio para trabajo read-only generan un costo
desproporcionado. Esos mecanismos no son precedentes para ciclos nuevos.

Autoridades: `AGENTS.md` para reglas institucionales y
`docs/proceso/FLUJO-HIBRIDO-MULTIAGENTE-v2.md` para el protocolo operativo.

## Qué es el sistema

Servidor MCP que permite a un agente LLM (Claude Code) operar KiCad
autónomamente: leer el estado de esquemáticos/PCB en formato comprimido
(TOON), mutar mediante herramientas atómicas, y validar con ERC/DRC. El
proyecto ya superó el estadio de MVP solo-lectura: hoy tiene **20+ tools
productivas** con un **loop de escritura de PCB cerrado** — colocación,
contorno, zonas/plano GND, ruteo vía Freerouting (autorouter headless), DRC,
recarga programática, export de gerbers — sin reverts humanos en el camino.
Validado empíricamente contra KiCad 10.0.4 real en 5 rondas de dogfooding
(ver `docs/historico/roadmaps/ROADMAP-historial-fases-1-3.md`) y luego contra
tres placas ajenas en la Validation Suite (`validation-suite/`).

**Objetivo del proyecto:** herramienta de calidad de referencia, no release
apurado. Publicar (open source u otro) solo cuando el ciclo de consolidación
actual (ver más abajo) cierre con estabilidad estadística demostrada.

## Arquitectura y principios de diseño

Diseño completo, decisiones D1–D6 y riesgos de fondo: `docs/arquitectura.md`.
Piezas clave que todo cambio debe respetar:

- **TOON v1** (`docs/specs/toon-v1.md`) — formato comprimido de contexto,
  actualizado por delta + área local en vez de resnapshot completo. Contrato
  F1: inmutable sin aprobación humana.
- **Snapshots vivos** — cache de estado en memoria; el snapshot post-mutación
  no lleva mtimes de disco (ADR-0007). Detección de cambios externos = polling
  de mtime, no eventos (el socket IPC de KiCad es request-reply, sin
  notificaciones async).
- **Bridge dual** — `kicad-python` (IPC, nanómetros) para operaciones en vivo
  y `kicad-cli` (subprocess, milímetros) para DRC/export. La conversión de
  unidades ocurre en el borde del bridge, con tipos distintos (`Nm`, `Mm`)
  para que mypy la valide — el bug off-by-10⁶ es el error de dominio #1
  histórico de este proyecto.
- **Gates de autonomía (G1–G5)** — backups, confirmación destructiva, budget
  de sesión; deterministas, no prompteados (ADR-0003). Frontera F2: la lógica
  y los umbrales no se tocan desde prompts.
- **Taxonomía de errores** `{code, message, hint}` — todo error se mapea a
  ella o se propaga; prohibido `except Exception: pass` o tracebacks crudos al
  agente. Códigos de error son API pública (frontera F3, catálogo completo en
  `docs/specs/tool-catalog.md`).
- **Fronteras inviolables F1–F5** (`docs/adr/0000-fronteras-inviolables.md`):
  specs/goldens, gates, códigos de error, versión objetivo de KiCad (10, mínimo
  9.0 — sin 11/nightlies), dependencias nuevas en `pyproject.toml`. Todas
  requieren aprobación humana explícita.

## Fases del proyecto

### Fase 1 (histórica): construcción del núcleo — sesiones 1-15
Diseño arquitectónico, primera implementación del bridge, primeras tools.
Cerrada con D1/D2 (dogfoodings tempranos).

### Fase 2 (histórica): hardening — sesiones 16-24
Cierre de bugs P0/P1 identificados en dogfoodings, contrato D-23.2 en
route_board (ADR-0012). Cerrada con generalización D-23.2 a fill_zones y
add_zone en sesión 27.

### Fase 3 (histórica): consolidación y aumento progresivo de confianza — sesiones 25-29
Ratificación estadística del contrato D-23.2 en las tres tools mediante
dogfoodings verdes sobre variable controlada. Cierre 2026-07-25 con 3
verdes consecutivos (D5=9.5, D6=9.7, D7=9.8), D-23.2 en 25/25 en producción
real, D-26.1 ratificado sin confusor, F-D6-01 y F-D5-01 cerrados.

### Fase 4 (activa): preparación para Open Source como proyecto de referencia — sesiones 30+

**Ambición estratégica:** convertir la arquitectura estable de Fase 3 en un
proyecto Open Source de alta calidad, con evidencia suficiente para respaldar
cada decisión importante. NO es expansión desordenada de capabilities.

**Criterio de decisión de Fase 4:** cada decisión se evalúa preguntando si
aumenta calidad, mantenibilidad, confianza, o experiencia de futuros
colaboradores. Ver D-30.2.

**Secuencia y estado:** la secuencia de Fase 4 (investigación P1 → Validation
Suite A/B/C → preparación de release → features por demanda) y su estado por
sesión viven en `docs/ROADMAP.md` (tabla "Secuencia estricta de Fase 4").
Los pendientes concretos están en `docs/BACKLOG.md`. La narrativa detallada
de las sesiones 30–34c que antes estaba acá se archivó en
`docs/historico/CONTEXT-cronologia-fases-3-4.md`; cada sesión tiene su
reporte en `docs/historico/sesiones/`.

**Principios metodológicos vigentes en Fase 4:**
- D-30.1: estrategia de validación explícita antes de implementar.
- D-30.2: éxito por confianza, no por código.
- D-30.3: comparación cuantitativa contra ground truth en Validation Suite.
- D-30.4: criterio de diversidad para admisión a Validation Suite.
- D-30.5: mecanismo de apotema en keepouts circulares (sesión 30, cierre P1).
- D-31.1: convenciones estructurales de la Validation Suite (sesión 31).
- D-31c.1: cross-check obligatorio contra ADRs vigentes al fijar el marco
  de un prompt de sesión (sesión 31c).
- D-32.1: criterio DRC separado por severidad (eléctrico/estructural/
  cosmético) para el criterio DRC de D-30.3 (sesión 32).
- D-32b.1: `POST_ROUTE_REFILL_SKIPPED` — error explícito sin retry (D-07.1
  intacta) cuando el refill de seguridad de `route_board` se salta por
  fallo real de `reload_board_from_disk` (sesión 32b, cierre
  F-V2-REFILL-SILENCIOSO).
- D-32b.2: alcance del fix F-V2 acotado a `route_board` — H2 (¿afecta
  también a `fill_zones`/`add_zone`?) refutada por inspección (sesión 32b).
- D-32c.1: el objetivo de una investigación es reducir incertidumbre, no
  producir un fix (formaliza directriz de Fase 4, sesión 32c).
- D-32c.2: mecanismo raíz de F-D5-01 aislado y confirmado causalmente
  (clearance de copper de otro net estrangulando el corredor de un pad
  GND al plano, refinamiento de D-19.1); fix diferido a sesión 32d
  (sesión 32c).
- D-32d.1: fix de F-D5-01 — stitching automático de vías (`add_via`) bajo
  5 guardrails geométricos estrictos dentro de `route_board`, fallback a
  exposición explícita (`orphan_pads`) si un guardrail rechaza (sesión
  32d, extiende ADR-0012).
- D-32d.2: rechazo de guardrail nunca es error — sólo fallo técnico de
  `add_via` o de `save_board()` post-stitching lo son, con códigos ya
  existentes, sin códigos nuevos (sesión 32d).
- D-33.1: principio de refutación — toda hipótesis/explicación se
  formula preguntando primero "¿qué resultado la refuta?", generaliza a
  todo el proyecto lo que D-30.1/D-31c.1 ya exigían en sus contextos
  específicos (sesión 33, metodológico, permanente).
- D-34a.1: los 4 ejes del contrato de escritura del bridge (persistencia,
  propagación de errores, sincronización disco↔memoria, manejo de
  reload) — checklist estándar para auditorías futuras y para
  `CONTRIBUTING.md §How to add a write tool` (sesión 34a, metodológico,
  permanente).
- D-34a.2: hallazgos de asimetría de la auditoría 34a —
  `delete_tracks_bulk`/`delete_zone`/`add_keepout_zone` no aplican el
  pipeline refill+enforce+save de D-23.2/ADR-0012 pese a tocar geometría
  que interactúa con zonas; ADR-0012 se ratifica correcto en su alcance
  declarado (sesión 34a).
- ADR-0013: refs duplicados/sin anotar se resuelven por anotación, no
  borrado — `set_footprint_ref` + pre-check `DUPLICATE_REFS` en
  `route_board` (sesión 31b, cierre F-V1-02). ADR-0010 intacta.
- D-27.1: restore no destructivo del entorno GUI vivo (heredada).
- D-28.1: cambios de orden de fases requieren AskUserQuestion (heredada).
- D-28.2: barrido completo al generar diffs de decisiones (heredada).

**Interpretación de resultados en Fase 4** (ratificada por sesión 31):
la interpretación "un P0 nuevo se sospecha regresión hasta prueba en
contrario" fue apropiada durante Fase 3 (consolidación sobre variable
controlada). En Fase 4, con placas ajenas al despertador, un P0 nuevo
puede ser gap legítimo del flujo sobre decisiones de diseño no
ejercitadas antes — no regresión por default. Sesión 31 confirmó esta
interpretación en la práctica: `F-V1-02` (refs de footprint duplicados
bloquean `route_board`) es un gap real del flujo, expuesto por una
condición de diseño (refs sin anotar) que el despertador —única placa de
Fase 1-3— nunca ejercitó, no una regresión del código.

## Decisiones vigentes

Índice completo con ADR y decisiones informales: `docs/DECISIONES.md`. Las que
más condicionan trabajo futuro:

- **D-23.2 (ratificado en 3 tools, criterio de convergencia cumplido):**
  contrato disco==memoria aplicado a `route_board` (sesión 24, ADR-0012),
  `fill_zones` (sesión 27, extensión ADR-0012), `add_zone(fill=True)`
  (sesión 27, extensión ADR-0012). **Acumulado 25/25 corridas verdes en
  producción real** (route_board 12/12 + fill_zones 7/7 + add_zone 6/6),
  0 divergencias, Fase 3 cerrada con 3 verdes consecutivos (D5/D6/D7) —
  drift corregido en sesión 31c (esta entrada seguía citando el conteo
  intermedio 15/15 pre-D7, ya desactualizado desde el cierre de Fase 3 en
  sesión 29). **Caveat sesión 32b:** ese 25/25 cuenta corridas donde el
  refill efectivamente corrió; no cubre el modo de falla
  F-V2-REFILL-SILENCIOSO (refill saltado en silencio por fallo de
  `reload_board_from_disk`), cerrado en sesión 32b con `POST_ROUTE_REFILL_SKIPPED`
  (D-32b.1). Ver `docs/DECISIONES.md` §2 y ADR-0012 §"Extensión de
  alcance (sesión 27)" + §"Extensión F-V2 (sesión 32b)" para detalles.
- **KIID sobre coordenadas/radio** para desambiguar cobre (`delete_track`,
  `delete_via`) — D-V3.3.
- **Reglas del board viajan al DSN de Freerouting** (edge clearance vía
  ingeniería inversa de bytecode) — D-V3.5.
- **Nunca `add_keepout_zone` antes de un `route_board` autorruteado desde
  cero** — bloquea nets sistemáticamente (D-19c.1). Aplicar keepouts después
  del ruteo. Re-ratificado en D5 (sesión 25, Fase 7): keepout redundante
  agregado POST-route sobre ANT1 no generó errores DRC nuevos.
- **`get_footprint_neighbors` inclusivo, no acotado a conectores** (D-D4.1,
  origen sesión 22): aplicar a cualquier footprint denso o con incertidumbre
  geométrica antes de colocar. Re-ratificado con impacto real en D5: detectó
  BT1/U4 con bbox fuera del contorno del board antes de invertir tiempo en
  ruteo.
- **Fixture helper runtime > directorio estático con coords hardcodeadas**
  para tests que dependen de geometría del board (D-24.1) — la copia de
  trabajo real puede tener origen absoluto distinto del fixture crudo.
- **Baseline dinámico + delta > allowlist estática** para verificar que un
  cambio no introduce errores nuevos en placas con DRC preexistente (D-24.2):
  `run_drc()` inicial registra el residual, mediciones posteriores comparan
  solo deltas.
- **D-26.1 (ratificado sin confusor, sesión 29 D7):** refill obligatorio
  post-colocación pre-baseline DRC. `move_footprint` no dispara refill de
  zonas — sin `fill_zones()` explícito entre colocación masiva y baseline
  DRC, el baseline mide fill rancio. Ratificación empírica limpia en D7
  (V4.a=6 violaciones fantasma, V4.b=0 tras `fill_zones()`), con layout
  distinto de D5/D6 y orden de fases correcto (D-28.1). El fenómeno
  depende del orden de fases y del footprint set, no del layout específico
  — aplicable a cualquier flujo con este patrón. Ver `docs/DECISIONES.md`
  y C7 abajo.
- **D-28.1 — Cambios de orden de fases requieren AskUserQuestion**
  (operacional, ver `docs/DECISIONES.md`). Cambio de orden de fases en un
  brief es cambio de metodología, no de implementación, y contamina el
  experimento si se hace sin consultar. Origen: D6 invirtió el orden
  plano-vs-colocación respecto al brief sin AskUserQuestion, introduciendo
  confusor en la ratificación de D-26.1.
- **D-28.2 — Deuda del arquitecto: barrido completo al generar diffs de
  decisiones.** Cuando se actualiza una decisión en el proyecto, hacer
  barrido de TODOS los sitios donde la decisión puede aparecer
  (CONTEXT.md, ADR, BACKLOG, ROADMAP, hoja-de-ruta), no solo el más
  obvio. Origen: consolidación post-sesión 27 actualizó D-23.2 en
  DECISIONES.md y "estado en una línea" del CONTEXT, pero omitió la
  sección §"Decisiones vigentes" del mismo CONTEXT — un dogfooding lo
  detectó como drift. Ver `docs/DECISIONES.md`.

## Caveats operacionales

Hallazgos de proceso puntuales, vinculantes para quien redacte briefs de
sesión o ejecute dogfoodings — complementan los "Errores de dominio" de
`CLAUDE.md` (esos son técnicos/de API; estos son de secuencia/protocolo).

### C7 — Refill obligatorio antes de baseline DRC

Ver D-26.1 completo. En resumen: `move_footprint` no dispara refill. Todo
dogfooding que use baseline dinámico + delta (D-24.2) debe invocar
`fill_zones()` explícito entre colocación masiva y lectura del baseline.
Sin ese paso, el baseline mide fill rancio, no la geometría real.

## Riesgos abiertos

Detalle priorizado y esfuerzo estimado: `docs/BACKLOG.md`. Los que más
condicionan decisiones de arquitectura o pueden bloquear un dogfooding futuro:

| # | Riesgo | Estado |
|---|---|---|
| R12 | Tools de escritura de esquemático son puramente aditivas (sin CRUD) | Abierto, no ejercitado en D3/D4/24 |
| R13 | `get_world_context(kind="sch")` falla con símbolos `#PWR*`/`#FLG*` | **CERRADO** — sesión 51 (`e086328`), ignora pseudo-símbolos `#PWR`/`#FLG` |
| R14 | `fill_zones`/`add_zone(fill=True)` no garantizaban el contrato disco==memoria | **CERRADO** — D-23.2 ratificado 25/25 en producción real tras Fase 3 (D5+D6+D7), ninguna corrida con divergencia |
| R16 | Loop de vías de `enforce_hole_clearance` posiblemente código muerto | Causa raíz confirmada (sesiones 48/49); fix diferido (D-23.3), ver `docs/BACKLOG.md` P3 |
| R9 | `Freerouting gui.enabled=true` cuelga la JVM | Mitigado en código, issue upstream pendiente |
| R17 | `route_board(refill=true)` podía saltar su refill de seguridad en silencio si `reload_board_from_disk` fallaba (F-V2-REFILL-SILENCIOSO) | **CERRADO** — sesión 32b, `POST_ROUTE_REFILL_SKIPPED` (D-32b.1); `fill_zones`/`add_zone` no afectadas (D-32b.2) |

## Precondiciones y conocimiento para decisiones futuras

Errores de dominio recurrentes — cualquiera que toque el bridge o mutaciones
de PCB/esquemático debe conocerlos (fuente completa: `CLAUDE.md` §"Errores de
dominio", `docs/glosario.md`):

- IPC usa **nanómetros**; los archivos usan **mm**. Convertir siempre en el
  borde del bridge.
- Pines de esquemático fuera de la grilla de **1,27 mm (50 mil)** no conectan.
- Dos wires cruzados sin junction **no están conectados** — proximidad ≠
  conexión. El neteo de esquemático es por coincidencia de texto de label, no
  por geometría (D-19b.2).
- El socket IPC es **request-reply, sin eventos async** — nada de loops de
  polling contra el socket. Todo request se procesa en el hilo de UI de KiCad:
  timeout duro de 2s, cola de profundidad 1.
- `KICAD_API_TOKEN` cambia por instancia — úsalo para detectar reinicios.

Disciplina de proceso para quien opere en Fase 3 (arquitecto o agente):
resistir la tentación de forzar hallazgos donde no los hay o escalar
complejidad prematuramente "para que la sesión valga la pena". La convergencia
estadística es evidencia positiva incluso cuando se siente aburrida.

Antes de aceptar "X escala mal" o "X no funciona" como conclusión, exigir
prueba de que X aislado también falla — dos veces una conclusión así resultó
estar causada por un factor externo combinado, no por X en sí.
