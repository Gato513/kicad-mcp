# Índice de documentación — kicad-mcp

Mapa de qué leer y cuándo. Reescrito en la reorganización del 2026-12-21
(rama `chore/limpieza-proyecto`). El objetivo es que nadie, humano o agente,
necesite abrir `docs/historico/` para entender el estado actual del proyecto.

## Contexto mínimo para arrancar una sesión de trabajo

En este orden, y solo lo que aplique a la tarea:

1. **`AGENTS.md`** (raíz): contrato transversal de trabajo multiagente (roles,
   autoridad, independencia, ciclo de objetivo, handoffs). Su detalle
   operativo está en **`docs/proceso/FLUJO-HIBRIDO-MULTIAGENTE-v2.md`**.
2. **`CLAUDE.md`** (raíz): contrato técnico del ejecutor (comandos, fronteras
   F1–F5, reglas de código, Definition of Done). Claude Code lo carga solo.
   En OpenCode lo carga `opencode.jsonc` (`instructions`), porque un
   `AGENTS.md` en el mismo directorio oculta el fallback a `CLAUDE.md`.
3. **`docs/ROADMAP.md`**: hoja de ruta v5, la dirección estratégica vigente.
4. **`docs/BACKLOG.md`**: pendientes priorizados, para no reabrir un ítem ya
   conocido como si fuera una investigación nueva.
5. El **prompt o brief específico** de la tarea que haya dado el humano.

Eso alcanza para el 90 % de las sesiones. Lo demás se lee bajo demanda:

| Si vas a... | Leé |
|---|---|
| Tocar o agregar una tool MCP | `docs/specs/tool-catalog.md` (contrato F3; actualizar en el mismo commit) |
| Tocar el encoder TOON o el delta | `docs/specs/toon-v1.md` (contrato F1; nunca editar sin aprobación) |
| Cuestionar o extender una decisión existente | `docs/DECISIONES.md` y después el ADR puntual referenciado |
| Entrar a un módulo que no conocés | `docs/architecture-for-contributors.md` (mapa vigente del código); `docs/arquitectura.md` para el diseño original y su porqué |
| Toparte con un término de dominio EDA dudoso | `docs/glosario.md` |
| Verificar límites técnicos de KiCad | `docs/specs/restricciones-kicad.md` |
| Correr tests `integration_gui`/`integration_gui_slow` a mano | `docs/guias/pruebas-gui.md` |
| Poblar un esquemático con `add_symbol` | `docs/guias/guia-paleta.md` |
| Tocar `route_board`, `fill_zones` o `add_zone` | `docs/adr/0012-route-board-persist-contract.md` + `docs/investigacion/23-fd4-02.md` (obligatorios, ver DoD) |
| Reconstruir *por qué* se tomó una decisión o por qué falló algo | `docs/historico/` (ver mapa abajo) |

## Entorno de desarrollo con agentes (OpenCode)

Dos capas. Para preparar una máquina nueva: `entorno aplicar` (requiere la CLI
`entorno` de `Herramientas_de_entorno`). Ver `AGENTS.md` §16.

| Archivo | Qué es |
|---|---|
| `opencode.jsonc` | Capa versionada: carga `CLAUDE.md`; base permisiva; pide confirmación al editar lo que protegen F1–F5 y la configuración de agentes, y para push, merge, `rm -r` y dependencias; niega credenciales |
| `.agentes/entorno.json` | Perfil del entorno (`base-agente`, solo OpenCode, engram local). Es lo único del entorno que se versiona, junto con las entregas de `.agentes/` |
| `.opencode/opencode.jsonc` y el resto generado en `.opencode/` | Capa local (la genera `entorno aplicar`, excluida de git): bloquea lo irreversible, conecta engram, agentes `planificar` y `revisor`, plugins de estado y memoria, comandos `/entrega`, `/hacer`, `/estado`, `/revisar`, `/cerrar` y `/entorno` |
| `.opencode/commands/fase-0.md` | `/fase-0`: verificación de entorno obligatoria al iniciar sesión |
| `.opencode/commands/codex.md` | `/codex`: revisión independiente con Codex de la unidad exacta (relevo completo, por defecto) |
| `.opencode/commands/cierre.md` | `/cierre`: DoD, reporte, BACKLOG, `/codex`, entrega y handoff §13 |
| `.agents/skills/verificar-dod/` | Skill: los controles de la Definition of Done, iguales a la CI, más el smoke del servidor con MCP Inspector y `dmypy` para iterar |
| `.agents/skills/preparar-kicad-vivo/` | Skill: checklist para corridas contra KiCad vivo, Freerouting (incluido cómo comparar ajustes) y el JDK |
| `.agents/skills/sharp-edges/` | Skill de Trail of Bits (CC BY-SA 4.0, ver `NOTICE`): revisar APIs y configuraciones propensas a errores |
| MCP `kicad-mcp` en `opencode.jsonc` | El propio servidor, apagado por defecto; se conecta en `/mcps` para hacer dogfooding con KiCad abierto |
| `.agentes/s53-*.md` | Entrega de la sesión 53 (rendimiento de Freerouting), en estado propuesta |
| `tests/test_tool_catalog_parity.py` | Control de la CI: las tools expuestas coinciden con `tool-catalog.md` |

## Documentos activos (conocimiento vigente)

| Archivo | Qué es | Mantenido por |
|---|---|---|
| `AGENTS.md` | Contrato de coordinación multiagente | Humano, cuando cambian las reglas de coordinación |
| `CLAUDE.md` | Contrato técnico del ejecutor | Humano (el agente lo edita con aprobación explícita) |
| `README.md` / `README.es.md` | Entrada pública (el español es un resumen deliberado, no una traducción línea a línea) | Humano/agente al DoD |
| `CONTRIBUTING.md` | Guía para colaboradores externos | Humano/agente |
| `docs/proceso/FLUJO-HIBRIDO-MULTIAGENTE-v2.md` | Único protocolo operativo de coordinación | Humano |
| `docs/proceso/JUICIO-CRUZADO-CODEX-v1.md` | Variante opcional de doble juicio Codex (excepción §13 del flujo) | Humano |
| `docs/proceso/TRIAGE-SISTEMICO-DE-HALLAZGOS-v1.md` | Criterio de clasificación de hallazgos y de selección de fix | Humano |
| `docs/proceso/DELEGACION-A-SUBAGENTES-v1.md` | Disciplina del Escritor al delegar en subagentes | Humano |
| `docs/ROADMAP.md` | Hoja de ruta v5: dirección estratégica de Fase 4 y estado de su secuencia | Humano/agente |
| `docs/BACKLOG.md` | Pendientes priorizados, más un índice de una línea de los cerrados | Humano/agente |
| `docs/CONTEXT.md` | Síntesis del sistema: fases, principios, decisiones vigentes, riesgos | Humano |
| `docs/DECISIONES.md` | Índice de ADR + decisiones vigentes no formalizadas | Humano/agente |
| `docs/architecture-for-contributors.md` | Mapa vigente del código, verificado contra `src/` (inglés) | Humano/agente |
| `docs/arquitectura.md` | Diseño inicial v0.2: decisiones D1–D6 y riesgos de fondo (§3–§4 diferidos, ver ADR-0009) | Estable |
| `docs/glosario.md` | Dominio EDA/KiCad | Estable |
| `docs/componentes-pcb.md` | Referencia del PCB de prueba (202 componentes) | Estable |
| `docs/guias/*.md` | Protocolos humanos: paleta de símbolos y pruebas GUI | Humano |
| `docs/specs/*.md` | **Contratos** (TOON, catálogo de tools, restricciones, fixtures); frontera F1/F3 | El agente solo actualiza el catálogo como parte del DoD |
| `docs/adr/*.md` | Decisiones de arquitectura, una por archivo | Se agregan; no se reescriben retroactivamente |
| `docs/investigacion/*.md` | Investigaciones de causa raíz; lectura obligatoria antes de volver a hipotetizar sobre un bug ya investigado | Se agregan por sesión |
| `docs/analisis/auditoria-contratos-bridge.md` | Auditoría viva de contratos de escritura del bridge (D-34a.1) | Humano/agente |
| `docs/analisis/validation-suite-sintesis-A-B-C.md` | Síntesis de la Validation Suite A+B+C, citada por el README | Estable |
| `docs/analisis/manual-desarrollo-ia-software.md` | Manual metodológico portable | Humano |
| `validation-suite/` | Placas de validación A/B/C con ground truth y métricas | Por sesión de validación |

## `docs/historico/`: evidencia del proceso, no operativa

No hace falta leer esto para trabajar hoy. Sirve para arqueología: entender
por qué se tomó una decisión, qué se probó y falló, o reconstruir el contexto
exacto de un bug ya cerrado. **Los archivos históricos no se reescriben:** sus
rutas internas reflejan el momento en que se escribieron.

| Ruta | Contenido |
|---|---|
| `sesiones/` | Reportes de sesión 01–52 (no todas las sesiones tienen reporte; incluye sub-sesiones como 16b, 19b–19e, 31b–31c, 32b–32d y 34a–34d) |
| `prompts/` | Prompts de sesión y de dogfooding; evidencia de cómo evolucionó el proceso, no plantillas |
| `analisis/` | Análisis de checkpoints cerrados: estado/backlog (sesión 08), caracterizaciones DT1 (40, 42), auditoría técnica integral y retrospectiva metodológica (2026-08), chequeo de honestidad del README, handoff `CONTEXTO_CHAT` (pre-sesión 40) y el briefing de la reorganización del 2026-07-24 |
| `auditorias/` | Auditorías puntuales pre-sesión (PRE-06, PRE-07) |
| `roadmaps/` | Hojas de ruta v2, v3 y v4, y el historial de Fases 1–3 (`ROADMAP-historial-fases-1-3.md`, el antiguo `docs/ROADMAP.md`) |
| `spikes/` | Spikes versionados: autorouting D-R11 (sesión 13, origen de `bridge/autoroute.py`), barrido de solder mask (sesión 30), instrumentación F-D5-01 (sesión 32c) y el spike kicad-skip (sesión 06) |
| `dogfooding/` | Logs de fricciones D1–D4 + brief del proyecto de referencia (despertador ATtiny85) |
| `drafts/` | Borradores técnicos de la sesión 35 |
| `piloto-multiagente/S47-S48/` | Evidencia congelada del piloto S47–S48; no es normativa ni plantilla |
| `BACKLOG-cerrados.md` | Texto completo de las entradas cerradas que se sacaron de `docs/BACKLOG.md` |
| `CONTEXT-cronologia-fases-3-4.md` | Narrativa sesión por sesión (30–34c) y cierre de Fase 3, sacada de `docs/CONTEXT.md` |
| `CONTEXT-v7.md` | Handoff monolítico post-sesión 24, fuente de la consolidación de 2026-07-24 |

**Regla:** si vas a citar algo de `historico/` en una decisión activa, promové
el resumen a `DECISIONES.md`, `ROADMAP.md` o `BACKLOG.md` y dejá el puntero. No
repitas el detalle completo fuera de `historico/`.

## Trabajo futuro (no hacer todavía)

- `docs/metodologia/`: consolidar, a partir de `historico/prompts/` y
  `historico/sesiones/`, los patrones que funcionaron o fallaron en el trabajo
  asistido por IA. Es un objetivo secundario del proyecto y espera evidencia
  suficiente. No es lo mismo que `AGENTS.md`, que es el contrato operativo.
