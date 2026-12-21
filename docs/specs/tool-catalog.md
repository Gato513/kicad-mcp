# Catálogo de tools — MVP (v0.1)

**Estado:** CONTRATO parcial — frontera F3. Los **códigos de error existentes
no se renombran jamás** (los consume otro LLM en runtime). Añadir tools y
códigos nuevos está permitido y es responsabilidad del agente mantener este
documento actualizado en el mismo commit (Definition of Done #2).

Reglas transversales:
- Descripción de tool ≤ 15 palabras. Es lo que ve el modelo en `tools/list`.
- Toda respuesta de error tiene el formato `{code, message, hint}` donde
  `hint` es accionable ("nets similares: 3V3, 3V3_MCU"), no decorativo.
- Columna **Refresh**: qué devuelve la tool como contexto (`none` = solo
  datos solicitados; `confirm` ≈ 30 tok; `delta` ≈ 150–200; `full` = TOON).
- El MVP es solo-lectura: ninguna tool de este catálogo muta estado.

## Categoría `meta`

| Tool | Descripción | Parámetros | Refresh | Errores posibles |
|---|---|---|---|---|
| `health` | Estado del servidor, KiCad, kicad-cli y proyecto activo | — | none | `KICAD_NOT_RUNNING`, `KICAD_CLI_MISSING`, `PROJECT_NOT_CONFIGURED`, `PROJECT_PATH_NOT_FOUND` |

Notas de `health` (sesión 07 D-07.3): el sub-payload `kicad_ipc` reporta tres
niveles independientes con estados discriminables — un `bool` colapsaría
"KiCad respondió que no" con "no pude preguntar", que son casos de acción
distintos para el agente.

- `socket`: `"ok"` (fichero del socket existe) | `"missing"`.
- `ipc_responde`: `"ok"` (get_version respondió) | `"error"` | `"unknown"` (nivel
  superior falló y no se evaluó).
- `pcb_editor_abierto`: `"yes"` (get_open_documents(DOCTYPE_PCB) no-vacío) |
  `"no"` (vacío o `AS_UNHANDLED`) | `"unknown"`.

El `status` de nivel superior (`"ok"`/`"missing"`/`"error"`) se preserva para
consumidores que sólo lo miren. `health` NO sondea busy: cuesta un GetItems
real (~3 s en boards medianos) y el busy es transitorio; se surfacea por
operación vía `KICAD_CLI_FAILED` con `data.ipc_status="busy"` (D-07.2).

Ejemplo con KiCad abierto sobre un PCB:

```json
"kicad_ipc": {
  "socket": "ok",
  "ipc_responde": "ok",
  "version": "10.0.4",
  "pcb_editor_abierto": "yes",
  "status": "ok"
}
```

Ejemplo con KiCad cerrado:

```json
"kicad_ipc": {
  "socket": "missing",
  "ipc_responde": "unknown",
  "pcb_editor_abierto": "unknown",
  "status": "missing",
  "code": "KICAD_NOT_RUNNING",
  "hint": "Abrí KiCad y habilitá el API server ..."
}
```

Notas de `project` (F-02, dogfooding 2): distingue dos causas de ausencia con
hints distintos, antes colapsadas en un único `PROJECT_NOT_FOUND` genérico
que decía "exportá la env var" incluso cuando ya estaba exportada:

- `PROJECT_NOT_CONFIGURED`: `KICAD_MCP_PROJECT` no está exportada.
- `PROJECT_PATH_NOT_FOUND`: `KICAD_MCP_PROJECT` está exportada pero el path
  no existe o no es un directorio (config cruzada shell vs `mcpServers`, o
  proyecto movido/borrado).

`PROJECT_NOT_FOUND` (taxonomía general, §Taxonomía) sigue siendo el código
que usan las demás tools cuando fallan al resolver el proyecto durante su
propia ejecución — no cambia; esta distinción es específica del sub-payload
`project` de `health`.

## Categoría `world`

| Tool | Descripción | Parámetros | Refresh | Errores posibles |
|---|---|---|---|---|
| `get_world_context` | Estado del proyecto (sch de disco o pcb vivo) en TOON v1 | `max_tokens?=800`, `focus_ref?`, `radius_mm?`, `kind?="sch"`, `confirm_reloaded?=false` | full | `KICAD_TIMEOUT`, `KICAD_NOT_RUNNING`, `KICAD_CLI_FAILED`, `PROJECT_NOT_FOUND`, `INVALID_PARAMS`, `CONTEXT_BUDGET_IMPOSSIBLE`, `UNSUPPORTED_HIERARCHY` |
| `get_context_delta` | Delta TOON entre un `base_snap` y el estado actual | `base_snap`, `focus_ref`, `radius_mm`, `max_tokens?` | delta | `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `CONTEXT_BUDGET_IMPOSSIBLE`, `PROJECT_NOT_FOUND`, `UNSUPPORTED_HIERARCHY` |

Notas de `get_world_context` (parámetro `kind`, sesión 09 D-09.1):

- `kind="sch"` (default, retrocompatible): ancla en el `.kicad_sch` raíz de
  disco (netlist vía kicad-cli + posiciones parseadas). Cabecera `SCH|…`.
  Multi-hoja → `UNSUPPORTED_HIERARCHY`. Es el path histórico.
- `kind="pcb"`: lee el **board VIVO** de KiCad en UNA pasada IPC
  (`read_board_context`), sin necesidad de haber mutado antes. Registra un
  snapshot vivo (`mtimes=None`, ADR-0007) y devuelve el TOON con `kind="pcb"`
  y el `snap_id` en la cabecera (`PCB|…|snap:N`) — el agente puede mutar o
  pedir `get_context_delta` inmediatamente con ese `snap_id` como `base_snap`.
- `focus_ref`/`radius_mm`/`max_tokens` aplican igual en ambos kinds: la
  cascada de degradación §4 es agnóstica del kind.
- **`focus_ref` sin `radius_mm` NO recorta (sesión 11, F-01).** El recorte por
  área es una palanca de degradación §4: sólo entra cuando el estado no cabe en
  `max_tokens` Y hay `focus_ref` **y** `radius_mm`. Pasar `focus_ref` solo (sin
  `radius_mm`) no recorta nada por sí mismo. Para que el agente sepa qué recibió,
  la cabecera lleva un indicador de área cuando se pidió foco: `area:full` si NO
  hubo recorte, `area:rN@ref` si sí. Sin `focus_ref` no hay token de área.
- **Cabecera pcb con geometría de board (sesión 11, F-03).** En `kind="pcb"` la
  cabecera incluye `bbox:minX,minY;maxX,maxY` (bbox del board) y
  `outline:none` | `outline:WxHmm` (contorno Edge.Cuts si existe; con contorno
  el bbox es el de Edge.Cuts, sin contorno es la envolvente tight de footprints).
  Los tokens opcionales van SIEMPRE **antes** de `snap:` (que permanece último):
  `PCB|v1|189c|588n|bbox:53.6,56.5;365.6,163.2|outline:312.0x106.7mm|area:full|snap:5`.
- Errores propios de `kind="pcb"`:
  - KiCad cerrado → `KICAD_NOT_RUNNING` (fast-fail del bridge, sin esperar
    el timeout de 2 s).
  - KiCad abierto pero **sin PCB Editor** → `KICAD_CLI_FAILED` con
    `data.ipc_status="unhandled"` (mapeo D-07.2); el hint dirige a abrir el
    PCB Editor.
  - `kind` distinto de `"sch"`/`"pcb"` → `INVALID_PARAMS`.
- **`confirm_reloaded` (sesión 14, D-14.1).** Sólo relevante con `kind="pcb"`.
  Tras `route_board`, el DISCO tiene el ruteo y el editor vivo quedó detrás
  (flag `live_stale` en el store). Con el flag activo:
  - `confirm_reloaded=false` (default): la lectura viva **funciona** pero el
    TOON lleva una primera línea de aviso
    `[AVISO] editor vivo detras del disco (route_board)`.
  - `confirm_reloaded=true`: el agente afirma que el humano recargó el board en
    KiCad (File→Revert); limpia el flag y la lectura sale sin aviso. Es el
    destrabe de las mutaciones/`save_board` que el flag bloquea (ver §pcb).
  Para `kind="sch"` el parámetro se ignora (las lecturas de disco no se ven
  afectadas por el flag).
- Ejemplo `kind="pcb"` (board de prueba, cabecera):

  ```
  PCB|v1|202c|…|snap:5
  U19  <valor>  x… y…  1>… 2>… …
  …
  ```

Notas de `get_context_delta` (sesión 05 T4):

- Registra el estado actual como snapshot fresco antes de emitir el delta;
  el `snap_id` nuevo va en la cabecera TOON como `snap:`. El `base_snap`
  del pedido va como `base:`. El área local sigue el formato
  `area:r{radius_mm}@{focus_ref}` (spec §3).
- `SNAPSHOT_STALE` incluye en su payload estructurado `data.base_snap` y
  `data.retention` para que el agente correlacione el fallo sin parsear
  el mensaje (F3 intacta: código no renombrado).
- Cuando el `base_snap` corresponde a un snapshot vivo (ADR-0007), el
  chequeo de `EXTERNAL_EDIT_DETECTED` se omite deliberadamente.
- **Kind-aware (sesión 06, D-06.1v2).** El kind del `base_snap` gobierna
  cómo se construye el estado actual:
  - Base vivo `kind="pcb"` (T5 sesión 05): el estado actual se reconstruye
    desde el board de kipy vía `build_state_from_board`; el snapshot nuevo
    también se registra vivo (`mtimes=None`). No se lee disco.
  - Base vivo `kind="pcb"` pero KiCad sin board disponible: `SNAPSHOT_STALE`
    con `data.reason="live_chain_lost"` (la cadena viva se perdió: cerraron
    el PCB o KiCad se reinició sin reabrir). El hint dirige a
    `get_world_context` para re-sincronizar. NO es `KICAD_NOT_RUNNING`: el
    socket puede estar OK; el problema es del snapshot del llamador.
  - Base de disco `kind="sch"` (path histórico): se sigue leyendo del
    `.kicad_sch` vía `build_state_cached` (con mtimes de disco). Kinds
    cruzados (base pcb vs curr sch o viceversa) son bug interno: la tool
    lo detecta y responde `KICAD_CLI_FAILED` con hint explícito antes de
    emitir un delta semánticamente basura.
- `max_tokens` opcional: si se pasa, se aplica la misma cascada de
  degradación §4 que en `get_world_context` (colapso de nets de poder,
  omisión de posiciones), en el mismo orden y con `CONTEXT_BUDGET_IMPOSSIBLE`
  como fallback (D-05.5).
- Ejemplo de salida (delta contra el golden 003):

  ```
  DTOON|v1|snap:8|base:7|area:r40@U1
  [+] C3  100nF  x105.0 y50.0  1>3V3 2>GND
  [~N] 3V3: C1.1 C2.1 C3.1 R1.1 U1.1
  [~N] GND: C1.2 C2.2 C3.2 U1.8
  [AREA]
  C1 ok
  C2 ok
  R1 ok
  U1 ok
  ```

## Categoría `validate`

| Tool | Descripción | Parámetros | Refresh | Errores posibles |
|---|---|---|---|---|
| `run_erc` | ERC del esquemático, violaciones estructuradas | `min_severity?=warning` | none | `KICAD_CLI_FAILED`, `PROJECT_NOT_FOUND` |
| `run_drc` | DRC del PCB **presupuestado**: resumen por tipo (default) o detalle paginado | `min_severity?=warning`, `exclude_types?`, `detail_type?`, `offset?=0`, `limit?=20` | none | `INVALID_PARAMS`, `KICAD_CLI_FAILED`, `PROJECT_NOT_FOUND` |

**`run_erc`** — formato de violación: `{rule, severity, message,
items: [{ref?|net?|pos?}]}` — posiciones en **mm**. `kicad-cli` 10.0.x
reporta `pos` del ERC ÷100 (F-03); el bridge lo compensa ×100 sólo en esa serie
(`bridge/rules.py::_erc_pos_scale`). Otras versiones pasan crudas.

**`run_drc` presupuestado (F-10, D-12.6).** La respuesta cruda medía 18 956 tok
/ 42 s (sesión 11, 47× el techo D4). Rediseño:

- **Modo default = RESUMEN.** Agrupa por tipo de violación, ordena por
  frecuencia, y por cada tipo emite `count`, `severity`, un `message`
  representativo y hasta **N=5 muestras** compactas (`pos` + `items` con los
  objetos/nets involucrados). Presupuesto verificado: **~1 491 tok con 608
  violaciones** (target ≤2 000 con 283 → cumplido con margen). Forma:
  `{mode:"summary", total, counts, coordinate_units, kicad_version, by_type:[{type,count,severity,message,samples}], hint}`.
- **`exclude_types`** (p. ej. `["unconnected_items"]`) y **`min_severity`**
  EXCLUYEN de verdad del payload (recomputan `total`/`counts`), no sólo ocultan.
- **Detalle paginado**: `detail_type=<tipo>` + `offset`/`limit` (1..100, default
  20) devuelve violaciones COMPLETAS de UN tipo por páginas
  (`{mode:"detail", type, total, offset, limit, returned, violations:[...], hint}`).
  Tipo inexistente → `total:0` + hint con los tipos disponibles.
- **Compatibilidad:** el Gate G3 (F2) **no** consume esta tool — corre
  `bridge.rules.run_drc` directo sobre el `RulesReport`, así que su semántica
  (conteo de errores) no cambia. `offset`/`limit` inválidos → `INVALID_PARAMS`.

## Categoría `export`

**Rutas absolutas en la respuesta (sesión 11, F-02).** TODAS las tools de
export devuelven la ruta ABSOLUTA final en `output_path` / `output_dir` (no el
basename relativo). El agente la lee directo sin un `ls`/`find` para ubicarla
(dogfooding F-02). Aplica también al confirm de `save_board`.

| Tool | Descripción | Parámetros | Refresh | Errores posibles |
|---|---|---|---|---|
| `export_manufacturing` | Gerbers + drill a directorio del proyecto. Gate G3 | `output_dir?=fab/` | none | `EXPORT_BLOCKED_BY_DRC`, `KICAD_CLI_FAILED`, `PATH_OUTSIDE_PROJECT`, `PROJECT_NOT_FOUND` |
| `export_bom` | BOM en CSV | `output_path?` | none | `KICAD_CLI_FAILED`, `PATH_OUTSIDE_PROJECT` |
| `export_netlist` | Netlist del esquemático | `output_path?` | none | `KICAD_CLI_FAILED`, `PATH_OUTSIDE_PROJECT` |
| `export_render` | Render del proyecto: sch_pdf, pcb_pdf o pcb_png (3D) | `kind: "sch_pdf"\|"pcb_pdf"\|"pcb_png"`, `output_path?` | none | `KICAD_CLI_FAILED`, `INVALID_PARAMS`, `PATH_OUTSIDE_PROJECT`, `PROJECT_NOT_FOUND` |

Notas de `export_render`:
- `sch_pdf` → PDF del esquemático (una hoja por página).
- `pcb_pdf` → PDF del PCB en modo single-page con capas por defecto
  `F.Cu, B.Cu, F.SilkS, B.SilkS, Edge.Cuts`. Aceptado desde v0.1.
- `pcb_png` → **render 3D REAL** del board vía `kicad-cli pcb render`
  (verificado presente en 10.0.4, sesión 09 D-09.3). **NO es un plano de
  capas** — es la vista 3D renderizada del board (propósito: feedback visual
  para el cliente MCP, que acepta imágenes, D-R5). Defaults fijos: vista
  `top`, proyección ortográfica, calidad `basic`, 1600×900. El CLI expone
  además `--perspective`, `--zoom`, `--rotate`, `--side`, etc.; su exposición
  como parámetros de la tool queda diferida (no se necesitó en el MVP). El
  formato lo fija la extensión de salida (`.png`). Respuesta: `{kind,
  output_path, bytes}` como los demás exports.

## Categoría `pcb` (v0.2 — primeras mutaciones, sesión 03)

Detrás del Gate G1 (backup + git checkpoint una vez por sesión) y con
audit line JSONL por cada mutación aceptada o rechazada.

| Tool | Descripción | Parámetros | Refresh | Errores posibles |
|---|---|---|---|---|
| `move_footprint` | Mueve un footprint del PCB a (x_mm, y_mm) — NO dispara refill de zonas; llamar `fill_zones()` antes de interpretar `run_drc()` si se movieron pads sobre un plano (sesión 26, investigación 26) | `ref`, `x_mm`, `y_mm`, `base_snap?` | confirm | `COMPONENT_NOT_FOUND`, `INVALID_PARAMS`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `PROJECT_NOT_FOUND` |
| `set_footprint_ref` | Renombra UNA instancia de un reference designator duplicado/sin anotar (ADR-0013, sesión 31b, F-V1-02) — sólo opera si `ref` está compartido por 2+ footprints; sin `kiid` lista candidatos (`data.candidates`), nunca resuelve a ciegas. Sin cascada (tracks/zonas intactos) | `ref`, `new_ref`, `kiid?`, `base_snap?` | confirm | `COMPONENT_NOT_FOUND`, `INVALID_PARAMS`, `DUPLICATE_REFS`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `PROJECT_NOT_FOUND` |
| `add_track` | Track entre punto/pad y punto/pad (`REF.PAD`), mezclables por extremo | `net`, `start_x_mm?`, `start_y_mm?`, `end_x_mm?`, `end_y_mm?`, `from_pad?`, `to_pad?`, `width_mm?=0.25`, `layer?="F.Cu"`, `base_snap?` | confirm | `NET_NOT_FOUND`, `COMPONENT_NOT_FOUND`, `INVALID_PARAMS`, `NET_ASSIGNMENT_MISMATCH`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `PROJECT_NOT_FOUND` |
| `add_via` | Via pasante en (x_mm, y_mm) asignada a un net | `x_mm`, `y_mm`, `net`, `size_mm?=0.8`, `drill_mm?=0.4`, `base_snap?` | confirm | `NET_NOT_FOUND`, `INVALID_PARAMS`, `NET_ASSIGNMENT_MISMATCH`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `PROJECT_NOT_FOUND` |
| `delete_track` | Borra track/arco por `id` (de `get_tracks`) o el más cercano a `(net, near_x_mm, near_y_mm)` | `id?`, `net?`, `near_x_mm?`, `near_y_mm?`, `base_snap?` | confirm | `NET_NOT_FOUND`, `INVALID_PARAMS`, `TRACK_ID_STALE`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `PROJECT_NOT_FOUND` |
| `delete_via` | Borra una via por `id` (de `get_tracks`) o la más cercana a `(net, x_mm, y_mm)` | `id?`, `net?`, `x_mm?`, `y_mm?`, `base_snap?` | confirm | `NET_NOT_FOUND`, `INVALID_PARAMS`, `TRACK_ID_STALE`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `PROJECT_NOT_FOUND` |
| `save_board` | Persiste el board vivo del PCB Editor a disco | `base_snap?` | confirm | `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `KICAD_CLI_FAILED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED` |
| `reload_board_from_disk` | Fuerza al PCB Editor vivo a re-leer el `.kicad_pcb` de disco (descarta el estado vivo no guardado) | — | JSON | `RELOAD_FAILED`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `KICAD_CLI_FAILED` |
| `get_component_detail` | Detalle de un footprint: posición, rotación, bbox/courtyard y pads absolutos | `ref`, `kind?="pcb"` | detail | `COMPONENT_NOT_FOUND`, `INVALID_PARAMS`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED` |
| `get_tracks` | Lista tracks/vías filtrados por `net`/`bbox`/`layer`, con `id` estable | `net?`, `bbox?`, `layer?`, `max_tokens?` | detail | `NET_NOT_FOUND`, `INVALID_PARAMS`, `CONTEXT_BUDGET_IMPOSSIBLE`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED` |
| `delete_tracks_bulk` | Borra tracks/vías por filtro (`net`/`bbox`/`layer`) en un round-trip; `dry_run` lista sin mutar (sesión 19d) — devuelve JSON `{tracks_deleted, vias_deleted, snap_id, zones_refilled}`. Si el borrado toca ≥1 zona de cobre, sesión 34a-fix-1 (D-23.2, ADR-0012) persiste a disco el refill+enforce_hole_clearance del vivo antes de retornar — mismo contrato que `add_zone`/`fill_zones` (sesión 27) | `net?`, `bbox?`, `layer?`, `include_vias?=true`, `dry_run?=false`, `base_snap?` | JSON | `NET_NOT_FOUND`, `INVALID_PARAMS`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `POST_ZONE_PERSIST_FAILED` |
| `draw_board_outline` | Crea un contorno rectangular en Edge.Cuts | `x_mm`, `y_mm`, `width_mm`, `height_mm`, `base_snap?` | confirm | `INVALID_PARAMS`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED` |
| `add_zone` | Crea una zona de cobre conectada a un net en una capa (sesión 19, P4.1) — devuelve JSON `{zone_id, filled, area_mm2, snap_id}`. Con `fill=true`, sesión 27 (D-23.2, ADR-0012) persiste a disco el refill+enforce_hole_clearance del vivo antes de retornar | `net`, `layer`, `bbox?`, `polygon?`, `priority?=0`, `fill?=true`, `base_snap?` | JSON | `NET_NOT_FOUND`, `INVALID_ZONE_GEOMETRY`, `INVALID_PARAMS`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `POST_ZONE_PERSIST_FAILED` |
| `add_keepout_zone` | Crea una zona keepout (rule area, sin net) que bloquea tracks/vías/pours/footprints (sesión 19, P4.2) — devuelve JSON `{zone_id, keepout_flags, area_mm2, snap_id}` | `layer` (o `"all"`), `bbox?`, `polygon?`, `no_tracks?=true`, `no_vias?=true`, `no_pours?=true`, `no_footprints?=false`, `base_snap?` | JSON | `INVALID_ZONE_GEOMETRY`, `INVALID_PARAMS`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED` |
| `get_zones` | Lista zonas de cobre y keepouts filtradas por `layer`/`net`/`kind`, con `id` estable (sesión 19, P4.1) | `layer?`, `net?`, `kind?="copper"\|"keepout"`, `max_tokens?` | detail | `NET_NOT_FOUND`, `INVALID_PARAMS`, `CONTEXT_BUDGET_IMPOSSIBLE`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED` |
| `fill_zones` | Refill de TODAS las zonas de cobre del board; `zone_id?` sólo valida existencia, no acota el refill (kipy no tiene fill selectivo — sesión 19, P4.3) — devuelve JSON `{zones_filled, duration_ms, snap_id}`. Sesión 27 (D-23.2, ADR-0012): persiste a disco el refill+enforce_hole_clearance del vivo, incondicionalmente, antes de retornar | `zone_id?`, `base_snap?` | JSON | `ZONE_ID_STALE`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `POST_ZONE_PERSIST_FAILED` |
| `delete_zone` | Borra una zona (cobre o keepout) por `id` (de `get_zones`) — sesión 19, P4.4 | `id`, `base_snap?` | confirm | `ZONE_ID_STALE`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED` |
| `route_board` | Autoroutea el PCB con Freerouting (headless) y escribe el ruteo a DISCO — devuelve JSON estructurado (sesión 17, P2.2; campo `zones` añadido sesión 19, P4.3), no un confirm de texto. Sesión 24 (D-23.2, ADR-0012): `drc.err_post` se mide y persiste post refill+enforce. Sesión 31b (ADR-0013): pre-check `DUPLICATE_REFS` corre ANTES del subprocess de exportación DSN — refs de footprint duplicados hacen fallar `pcbnew.ExportSpecctraDSN` enteramente, se detectan temprano con `data.duplicates` en vez de un `KICAD_CLI_FAILED` opaco. Sesión 32b (F-V2-REFILL-SILENCIOSO, extensión D-23.2/ADR-0012): si la recarga automática del editor vivo falla y había ≥1 zona de cobre, el refill de seguridad NO puede correr sin riesgo de pisar el ruteo — en vez de completar en silencio, levanta `POST_ROUTE_REFILL_SKIPPED`. Sesión 32d (F-D5-01, extensión ADR-0012): pads GND huérfanos post-refill sobre nets con zona propia se stitchean automáticamente (`add_via`) bajo 5 guardrails geométricos, o se exponen en `orphan_pads` con la razón si un guardrail rechaza — ver campos `stitched_vias`/`orphan_pads` | `max_passes?`, `timeout_s?=600`, `refill?=true` | confirm | `KICAD_CLI_MISSING`, `KICAD_CLI_FAILED`, `KICAD_TIMEOUT`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_RESTARTED`, `POST_ROUTE_PERSIST_FAILED`, `POST_ROUTE_REFILL_SKIPPED`, `DUPLICATE_REFS` |
| `get_footprint_neighbors` | Vecinos de un footprint en un radio: pads/tracks/vías/holes ajenos + distancia al borde del board (sesión 21, P1, F-D3-04) | `ref`, `radius_mm?=5.0`, `include_pads?=true`, `include_tracks?=true`, `include_vias?=true`, `include_holes?=true`, `include_edge?=true`, `max_tokens?` | JSON | `COMPONENT_NOT_FOUND`, `INVALID_PARAMS`, `CONTEXT_BUDGET_IMPOSSIBLE`, `PROJECT_NOT_FOUND`, `KICAD_NOT_RUNNING`, `KICAD_TIMEOUT`, `KICAD_RESTARTED` |

**Flag `live_stale` (sesión 14, D-14.1; recarga automática sesión 18, P3.1,
D-V3.1).** Mientras `route_board` haya dejado un ruteo en disco que el editor
vivo no refleja, `move_footprint`, `set_footprint_ref`, `add_track`, `add_via`,
`delete_track`, `delete_via` y `save_board` FALLAN con `EXTERNAL_EDIT_DETECTED` (código
existente, F3 intacta: el disco cambió por fuera del editor vivo). Desde la
sesión 18, `route_board` intenta destrabar el flag **automáticamente**
llamando a `reload_board_from_disk()` justo después de escribir el ruteo (ver
más abajo) — en el camino feliz (editor abierto sobre el mismo `.kicad_pcb`
que se ruteó) el flag ni llega a activarse y no hace falta ningún contacto
humano. Sólo si esa recarga automática no aplica o falla (editor cerrado,
proyecto distinto abierto, IPC caído) el flag se activa como antes y el
destrabe vuelve a ser manual: hint fijo "el disco tiene el ruteo y el editor
vivo no; recargá el board en KiCad (File→Revert) y confirmá con
`get_world_context(kind='pcb', confirm_reloaded=true)`", o llamar
`reload_board_from_disk()` directamente si el editor sigue abierto (mismo
efecto que el File→Revert manual, sin salir de la sesión del agente). Las
tools de DISCO (`run_drc`, `export_*`, tools `sch`) NO se bloquean: leen el
estado correcto. Ver ADR-0011.

**`reload_board_from_disk` (sesión 18, P3.1, D-V3.1).** Fuerza al PCB Editor
vivo a re-leer el `.kicad_pcb` de disco vía `Board.revert()` de kipy (comando
IPC `RevertDocument`) — descarta cualquier estado vivo no guardado y hace
converger el editor exactamente con los bytes actuales del disco.
Verificado en vivo contra KiCad 10.0.4
(`docs/investigacion/18-recarga-ipc.md`): idempotente, no invalida el board
handle, agnóstico del origen del diff (sirve tanto para el caso de
`route_board` como para cualquier edición externa futura del `.kicad_pcb`).
Corrige el alcance de D-12.4 (sesión 12), que había descartado la recarga
programática evaluando sólo el documento *schematic* (IPC de KiCad 11) — el
PCB Editor sí la soporta en KiCad 10. Devuelve JSON:
`{"reloaded": true, "snap_id": N, "tracks": T, "vias": V}` (`tracks` incluye
arcos, como `Board.get_tracks()` de kipy). Idempotente a nivel tool: llamarla
dos veces seguidas no falla. Limpia el flag `live_stale` (D-14.1) y registra
un snapshot de **disco** con `mtimes` frescos (mismo patrón que `save_board`:
tras la recarga, vivo y disco convergen). Si no hay PCB Editor abierto →
`RELOAD_FAILED` con hint accionable ("no hay board abierto; abrí el
`.kicad_pcb` en KiCad y reintentá, o hacé File→Revert manualmente"). Otros
fallos IPC (busy/timeout/reinicio) propagan su código propio
(`KICAD_CLI_FAILED`/`KICAD_TIMEOUT`/`KICAD_RESTARTED`) sin reenvolver — ya son
accionables por sí mismos.

Respuestas de éxito son confirmaciones cortas (≤ 50 tokens, ADR-0004),
p. ej. `OK move_footprint R5 -> (102.5, 44.0) [snap:12]`.

Sesión 05 T5: el `snap` del confirm es el **snapshot post-mutación** que
registra la tool (vivo, ADR-0007). El agente lo usa como `base_snap` de la
próxima mutación encadenada; el `base_snap` pasado como parámetro se
preserva en `.kicad-mcp/audit.jsonl` para trazabilidad.

**Sesión 08 D-08.1/D-08.2 — pipeline rápido de mutaciones.** El pre-work
del tool (validación de refs, validación de bbox, localización del target)
se colapsa en UNA sola pasada `get_footprints()` vía la operación
compuesta interna del bridge (`read_board_context`). El post-snapshot se
DERIVA localmente aplicando la mutación conocida y se verifica por KIID
con `get_items_by_id` (filtrado del lado de KiCad, O(1) de red). Si la
verificación diverge de lo derivado (más allá de ±1 nm), la tool cae a
re-lectura completa (fallback) y loguea `post_snapshot_fallback`. El log
JSON de la tool incorpora `extra.read_ms` (pre), `extra.lookup_ms`
(escritura), `extra.verify_ms` (KIID) y `extra.post_fallback` cuando se
dispara.

Contrato de errores intacto: la superficie es la misma; solo cambia la
economía interna. Latencia medida contra el board de 202 refs: ~13.6 s
(sesión 07) → ~3.5 s (sesión 08), bajo el techo de 4 s de D-08.4.

**`add_via` (sesión 09, B3, D-09.3).** Crea una via **pasante** (through, drill
F.Cu→B.Cu) vía `kipy.board_types.Via` + `create_items` — el mismo pipeline
rápido que `add_track`. Validaciones pre-mutación: net existe
(`NET_NOT_FOUND` con similares), posición dentro del bbox (`INVALID_PARAMS`),
y `0 < drill_mm < size_mm` (`INVALID_PARAMS`: un drill ≥ diámetro es una via
imposible). Defaults sanos: `size_mm=0.8`, `drill_mm=0.4` (los clásicos de
KiCad). Post-estado: una via **no** vive en `NormalizedState` (que modela
footprints + pines), así que —igual que `add_track`— el estado post es
idéntico al pre y se DERIVA del snapshot leído (cero pasadas post, sin
verificación puntual por KIID). G1 + audit + confirm ≤50 tokens con
`snap_id`; sin retry en la escritura (D-07.1). Confirm:
`OK add_via GND @(150.0,80.0) d0.80/0.40 [snap:N]`.

**`draw_board_outline` (sesión 12, D-12.5).** Crea un contorno rectangular en
`Edge.Cuts` vía `kipy.board_types.BoardRectangle` + `create_items` — mismo
pipeline que `add_track`/`add_via` (verificado en vivo: create sube el conteo
de shapes Edge.Cuts y devuelve KIID). Superficie mínima: un rectángulo
(`x_mm, y_mm` esquina superior-izquierda + `width_mm, height_mm`); formas
complejas fuera de scope. Validaciones: dimensiones positivas
(`INVALID_PARAMS`), coords razonables (±10 000 mm), y **rechazo si ya existe
contorno** — usa la lectura `board_outline` (la cabecera `outline:` de la
sesión 11) para no apilar bordes (`INVALID_PARAMS` con hint). El contorno
**no** vive en `NormalizedState`, así que —igual que `add_track`— el post-estado
se DERIVA del snapshot vivo (mtimes=None). G1 + audit + confirm ≤50; sin retry
(D-07.1). El loop cierra con `save_board`. Confirm:
`OK draw_board_outline @(10.0,10.0) 80.0x60.0mm Edge.Cuts [snap:N]`.
Sesión 34a (auditoría de contratos de escritura, asimetría A7): agrega
`_guard_live_stale()` (D-14.1) y `check_no_external_disk_edit()` (P3.2,
independiente de `base_snap`) al inicio — mismo guard incondicional que
`add_track`/`add_via`, faltante hasta esta sesión (`EXTERNAL_EDIT_DETECTED`
ya estaba en la taxonomía de la tool, ahora también se dispara por este
camino, no sólo vía `base_snap` stale).

**`save_board` (sesión 11, D-11.1).** Persiste el board vivo (mutado por IPC)
al `.kicad_pcb` de disco vía `Board.save()` (comando IPC `SaveDocument`).
Cierra el split-brain live/disco (dogfooding F-05): tras el save,
`export_render` / `run_drc` / `export_manufacturing` —que leen **disco** vía
kicad-cli— reflejan exactamente lo que el agente mutó. A diferencia de las
mutaciones IPC (que registran snapshots **vivos**, `mtimes=None`, ADR-0007),
`save_board` registra un snapshot de **disco** con `mtimes` frescos: disco y
vivo convergen y la cadena de snapshots lo refleja. G1 aplica. Sin retry en la
escritura (busy → se propaga). Confirm con ruta ABSOLUTA:
`OK save_board video.kicad_pcb -> /ruta/abs/video.kicad_pcb [snap:N]`.

**`delete_track` / `delete_via` (sesión 11, D-11.2, ADR-0010; ids sesión 16,
D-16.2).** Borrado dirigido de cobre **sin Gate G2** (el cobre es re-agregable
en un call y está protegido por G1+git; ver ADR-0010 para la asimetría con
footprints). Dos formas mutuamente excluyentes de identificar el target:

1. **Por `id`** (sesión 16, preferida): el `id` de `get_tracks` — resuelve
   directo por KIID, sin matching geométrico ni ambigüedad posible. `id`
   inexistente, o de otro `kind` (p. ej. pasar un id de via a `delete_track`)
   → `TRACK_ID_STALE` con hint "re-listá con get_tracks". Es también el error
   si el ítem se borró por otra vía entre el `get_tracks` que emitió el id y
   este call (borrado concurrente).
2. **Por coordenadas** (D-11.2, compatibilidad): `delete_track` borra la
   track/arco del net cuyo segmento pasa más cerca de
   `(near_x_mm, near_y_mm)`; `delete_via` la via de ese net más cercana a
   `(x_mm, y_mm)`. Tolerancia 0.5 mm. Ante **ambigüedad** (2+ candidatos
   dentro de tolerancia) → `INVALID_PARAMS` con los candidatos en
   `data.candidates` (posiciones/endpoints, **con su `id`** — sesión 16: antes
   se prometía en el hint y no llegaba, ver el fix de `data` en la Taxonomía
   más abajo) para refinar el punto **o** resolver por `id` — **nunca** se
   borra "el más cercano" a ciegas. Nada dentro de tolerancia →
   `INVALID_PARAMS`.

Mezclar `id` con `net`/coordenadas → `INVALID_PARAMS`. Ambas formas convergen
en el mismo cierre: `remove_items` sobre el KIID resuelto, post-estado
derivado del pre (el cobre no vive en `NormalizedState`, patrón `add_track`),
confirm ≤50 tok con snap. Confirm: `OK delete_track GND @(150.0,80.0) [snap:N]`
(la posición y el net del confirm salen del ítem resuelto, sea cual sea la
forma usada para identificarlo).

**`add_track` — endpoints (sesión 11 D-11.4, mixtos sesión 16 D-16.3).**
Parámetros alternativos `from_pad` / `to_pad` con formato `"REF.PAD"` (p. ej.
`"U1.8"`). La exclusión pad↔coordenadas es **por endpoint**, no global: cada
extremo (`start_x_mm`+`start_y_mm` vs. `from_pad`; `end_x_mm`+`end_y_mm` vs.
`to_pad`) elige su propia forma independientemente. Mezclar pad y coordenadas
crudas en el MISMO extremo → `INVALID_PARAMS`; combinar un extremo con pad y
el otro con coordenadas es válido (caso real de reparación: `from_pad="U1.1",
end_x_mm=.., end_y_mm=..` desde un pad hasta un punto en el cobre existente).
La resolución pad→coordenada absoluta usa la misma lógica de
`get_component_detail` (los pads ya vienen absolutos/rotados de kipy). `REF`
inexistente → `COMPONENT_NOT_FOUND`; `PAD` inexistente en ese footprint →
`INVALID_PARAMS` con los pads disponibles en el hint.

**`add_track` — validación de colisiones (sesión 16, D-16.4).** Antes de
mutar, rechaza el track si invade un pad de **otro net** en una capa aplicable
(la del track, o `*.Cu` si el pad es pasante) — `INVALID_PARAMS` con
`data.pad_net`/`data.pad_pos`/`data.clearance_mm`. Pads del MISMO net que el
track se excluyen del chequeo (se espera que el track los toque: son los
pads que conecta). Geometría: una única fórmula de rectángulo-con-esquinas-
redondeadas (`r = ratio·min(w,h)`, ratio∈[0,0.5]) cubre rect (`ratio=0`),
roundrect (`ratio` real del padstack) y circle/oval (`ratio=0.5`, degenera en
círculo/estadio exactos) — soluciona la fricción del dogfooding donde un
verificador casero trataba todo pad como rectángulo completo y sobre-rechazaba
cerca de esquinas redondeadas (2 iteraciones DRC perdidas). **Aproximación
documentada:** el clearance asumido es un piso fijo (`0.2 mm`, default clásico
de KiCad) — el server no lee reglas de netclass todavía (no hay plumbing IPC
para eso); es el fallback explícitamente aceptado si la vía completa (leer la
regla real) resulta de costo alto. Fuente de pads: `Board.get_pads()` — una
sola pasada IPC para todo el board, sin iterar footprint por footprint.

**`get_tracks` (sesión 16, D-16.1).** Tool de **solo lectura** — visibilidad
del cobre (P1 de la hoja de ruta v3, fricción más cara del dogfooding: ~50%
de una sesión fue "cirugía a ciegas" parseando el `.kicad_pcb` con Python
externo). **Al menos un filtro es obligatorio** (`net`, `bbox` o `layer`) —
sin filtros, `INVALID_PARAMS` (una placa real puede tener cientos/miles de
segmentos). `bbox=[min_x,min_y,max_x,max_y]` (mm); un segmento aparece si
**cruza** el bbox (no sólo si un endpoint cae adentro — clipping Liang-Barsky).
`layer` filtra por capa de cobre; una via pasante cuenta para cualquier capa
de su span. No es TOON (F1 intacto): formato compacto propio, tool separada.

Formato (cabecera + una línea por ítem; `T`=track, `A`=arco con punto medio,
`V`=via):

```
TRACKS|v1|net:GND|3s|1v
T <id> GND F.Cu w0.250 (10.000,10.000)->(20.000,10.000)
A <id> GND F.Cu w0.250 (20.000,10.000)->(25.000,15.000)~(22.500,12.500)
V <id> GND (50.000,50.000) d0.800/0.400 F.Cu-B.Cu
```

**Contrato de estabilidad del `id` (D-16.2, documentado acá — única fuente
normativa).** `id` es el **KIID nativo de KiCad** (`str(item.id.value)` vía
kipy), no un hash calculado por el server. Es determinista mientras el board
no cambie. **Se invalida tras CUALQUIER mutación de cobre** (`add_track`,
`add_via`, `delete_track`, `delete_via`, `route_board`) **o recarga del
board** — el agente debe re-listar con `get_tracks` tras mutar antes de reusar
un `id` en `delete_track(id=)`/`delete_via(id=)`. Un `id` que ya no resuelve
→ `TRACK_ID_STALE`.

Presupuesto de tokens: mismo mecanismo/default que `get_world_context`
(D4, 800 tok si `max_tokens` no se pasa) — si el listado filtrado no entra,
`CONTEXT_BUDGET_IMPOSSIBLE` con el mínimo estimado en el hint. A diferencia
del TOON completo, `get_tracks` no aplica una cascada de degradación de
niveles: al ser inherentemente recortable por `net`/`bbox`/`layer`, la
recomendación del hint es achicar el filtro (documentado como simplificación
deliberada frente al mecanismo de `encode()`). Sujeto al aviso `live_stale`
como toda lectura de mundo (D-14.1): si `route_board` dejó el disco adelante
del editor vivo, la salida lleva `[AVISO] editor vivo detras del disco
(route_board)` — no bloquea, sólo avisa (patrón `get_world_context`, no el de
las mutaciones).

**`route_board` (sesión 14, D-14.1..D-14.4, ADR-0011; contrato JSON + reglas
de proyecto + causa de bloqueo: sesión 17, P2.1/P2.2, D-V3.4/D-V3.5).**
Autorouting headless con **Freerouting** (jar, subprocess java) vía round-trip
Specctra con `pcbnew` SWIG del python del **SISTEMA** (NO el venv; `pcbnew` lo
instala KiCad, F5 intacta). **Muta cobre en masa SIN gate interactivo** (D-14.2,
coherente con D-R8/ADR-0010: es cobre re-ruteable, G1+git protegen). Pipeline:
`save_board` implícito (live→disco, **sólo si el board abierto ES el target**)
→ DRC pre-route (para `drc.err_preexistentes`) → export DSN → **inyección de
reglas del proyecto al DSN** (P2.1: netclasses ya viajaban solas vía
`pcbnew.LoadBoard()`; `min_copper_edge_clearance` se post-procesa al `.dsn`
como `(clearance_class "board_edge")` en el `boundary` + una `(class
"board_edge" (rule (clearance V)))` sin nets en `network` — mecanismo de
Freerouting sin equivalente documentado, confirmado por bytecode del jar
2.1.0; best-effort, nunca rompe el pipeline si el `.dsn` no tiene la forma
esperada) → Freerouting (acotado por `timeout_s`) → import SES → **reemplazo
atómico** del `.kicad_pcb` → DRC post-route (`bridge.rules`, como G3) →
snapshot de DISCO + **flag `live_stale`** (D-14.1, ver arriba). El router corre
como subprocess, no por IPC: no toca la cola IPC de profundidad 1 (contención
D-12.7 intacta). Requisitos de **sistema** (no de `pyproject`, estilo
kicad-cli): Java ≥17, `KICAD_MCP_FREEROUTING_JAR` apuntando al jar, `pcbnew`
en el python del sistema.

Resultado: **JSON estructurado**, no un confirm de texto (rompe el límite de
≤50 tok de D-14.2 original — trade-off aceptado explícitamente: sigue siendo
1 sola llamada, no contexto caliente repetido).

```json
{
  "route_ms": 101800.0,
  "nets": {
    "total": 588,
    "ruteables": 371,
    "ruteadas": 368,
    "parciales": [{"net": "/SDA", "faltan": 1}],
    "bloqueadas": [
      {"net": "/RESET", "code": "ROUTE_NET_BLOCKED",
       "causa": "sin camino aparente; revisar manualmente"}
    ]
  },
  "drc": {
    "err_preexistentes": 0, "err_post": 0, "err_introducidos": 0,
    "err_resueltos": 0, "por_tipo": {}, "por_tipo_introducidos": {}
  },
  "tracks_added": 640, "vias_added": 42, "snap": 17,
  "session_dsn": ".../route.dsn", "session_ses": ".../route.ses",
  "reloaded": true
}
```

- `route_ms` (F-08): ya se medía desde sesión 14 (`AutorouteResult.route_ms`)
  pero nunca llegaba al agente — sólo se logueaba. Ahora siempre presente en
  éxito. **Nota:** en un fallo del pipeline (jar ausente, timeout, etc.) el
  error tipado se propaga como antes (D-14.4) — `route_ms` en esos casos queda
  fuera de alcance de esta sesión (diferido a 17b), salvo el `data.timeout_s`
  que `KICAD_TIMEOUT` ya trae como proxy.
- `nets.total`/`ruteables` (F-09): ya NO salen del `unconnected` del DRC (esa
  cuenta mezclaba conexiones de ratsnest con `unconnected-*` de 1 pin — el
  "24/64" engañoso del Dogfooding 2). Se leen del `.dsn` (`(network (net
  <nombre> (pins ...)))`): `total` = todas las nets, `ruteables` = con ≥2
  pines.
- `nets.ruteadas`/`parciales`/`bloqueadas`: heurística sobre el `.ses`
  (`(routes (network_out (net <nombre> (wire ...))))`) — net con N pines
  necesita ~N-1 wires en una cadena simple; 0 wires ⇒ bloqueada, `1..N-2` ⇒
  parcial (`faltan` = conexiones que quedan). No reconstruye el grafo de
  conectividad real.
- `bloqueadas[].causa` (F-12): mínimo honesto por decisión de sesión 17 — SIN
  A* de bloqueador concreto (diferido a 17b si hace falta). Siempre `"sin
  camino aparente; revisar manualmente"`.
- `drc.por_tipo`: sólo violaciones de severidad `error` del reporte
  post-route, agrupadas por `rule` — el desglose que permite verificar "0
  violaciones sistemáticas de `copper_edge_clearance`" sin parsear texto.
- **`drc.err_introducidos`/`err_resueltos`/`por_tipo_introducidos` — CAMBIO DE
  SEMÁNTICA (sesión 21, fix F-D3-03,
  `docs/historico/dogfooding/dogfood3-fricciones.md` F-03).** Hasta sesión 20,
  `err_introducidos` era `err_post - err_preexistentes` (resta de totales) —
  el Dogfooding 3 encontró un caso real donde 56 `unconnected_items`
  pre-route fueron reemplazadas por 56 `clearance`/`hole_clearance`/
  `copper_edge_clearance` post-route: mismo total, composición 100%
  distinta, y el campo reportó `err_introducidos:0` siendo **falso** — el
  contrato existe justo para que el agente no tenga que re-verificar con
  `run_drc()`, y mentir anula ese propósito. Desde sesión 21,
  `err_introducidos` se computa por **identidad de violación**
  (`bridge.rules.diff_violations`): dos violaciones son "la misma" si
  coinciden en `(rule, posición redondeada a 0.1mm, ítems involucrados)` —
  la tolerancia de posición absorbe que un track ofensor se desplace
  levemente al re-rutear sin considerarse una violación nueva.
  `err_introducidos` = violaciones en el reporte post-route cuya identidad
  no estaba en el pre-route (multiset, no set — duplicados genuinos
  cuentan cada uno). **`err_resueltos`** (nuevo) = el complemento: cuántas
  violaciones pre-route ya no aparecen post-route. **`por_tipo_introducidos`**
  (nuevo) = desglose de `err_introducidos` por `rule`, mismo espíritu que
  `por_tipo` pero sólo sobre las violaciones nuevas. Los 3 campos nuevos
  coexisten con `err_preexistentes`/`err_post`/`por_tipo` (sin cambios) —
  ningún código de error se renombra (F3).
- `reloaded` (sesión 18, P3.1, D-V3.1): `true` si `route_board` logró
  recargar automáticamente el editor vivo tras escribir el ruteo (vía
  `reload_board_from_disk()` interno — ver arriba); `false` si el intento
  falló (busy/timeout/kipy roto — el flag `live_stale` se activa como red de
  seguridad) o si había un board de OTRO proyecto abierto (el reload ni se
  intenta); `"skipped_editor_closed"` si no había PCB Editor abierto sobre
  el mismo archivo (tampoco hubo `save_board` implícito — ver `live_saved`
  en el audit log). Con `reloaded=true`, `get_tracks` inmediatamente después
  ve el cobre nuevo sin ningún paso manual — ese es el gate de cierre de la
  sesión 18 (D-V3.1). Sesión 32b (F-V2-REFILL-SILENCIOSO): si `reloaded=false`
  por una excepción real de la recarga (no por "otro proyecto abierto") Y
  había ≥1 zona de cobre preexistente, el fallo YA NO es silencioso — ver
  `POST_ROUTE_REFILL_SKIPPED` en la Taxonomía y el campo
  `zones.refill_skipped_reason` más abajo.

Errores tipados (D-14.4, F3 — cero códigos nuevos en la ruta de fallo del
pipeline): jar/java/`pcbnew` ausentes → `KICAD_CLI_MISSING`; export DSN falla
(típico: sin Edge.Cuts → hint `draw_board_outline`), Freerouting exit≠0/SES
vacío, import SES falla → `KICAD_CLI_FAILED`; Freerouting timeout →
`KICAD_TIMEOUT`. `ROUTE_NET_BLOCKED` (código nuevo, sesión 17) es
**informativo, no aborta**: viaja embebido en `nets.bloqueadas[].code`, nunca
como excepción — ver Taxonomía de errores más abajo.

**Campo `zones` de `route_board` (sesión 19, P4.3; extendido sesión 32b).**
Añadido al payload JSON sin romper el contrato existente (campos previos
intactos): `{"existentes": N, "refilladas": M, "fill_ms": T,
"refill_skipped_reason"?: S}`. `existentes` = zonas (cobre + keepout) del
board **antes** de rutear — sólo se puede leer vía IPC (kipy), así que es `0`
si el editor no tenía el board target abierto (mismo best-effort que
`pre_footprints`). `refilladas` = zonas de **cobre** recalculadas post-route
(las keepout no tienen fill) — sólo ocurre si `refill=true` (default), había
≥1 zona, y la recarga automática post-route (P3.1) tuvo éxito
(`reloaded=true`); si el editor estaba cerrado, había otro proyecto abierto,
o la recarga falló, `refilladas=0` y `fill_ms=0.0` (no hay board vivo
confiable sobre el cual llamar `refill_zones()`). **No se inyecta nada al DSN
para esto** — investigación P4.0 (`docs/investigacion/19-zonas-ipc.md` §2)
confirmó empíricamente que Freerouting 2.1.0 respeta nativamente el `(plane
<net> ...)` que `pcbnew.ExportSpecctraDSN` emite del outline de cada zona de
cobre (test decisivo: pads dentro del plano quedan sin ruteo explícito — 0
vías vs 1 vía del control sin plano). El refill post-route existe porque los
**tracks nuevos** pueden requerir recalcular el fill (clearance contra el
cobre recién agregado), no porque Freerouting ignore las zonas.

`refill_skipped_reason` (sesión 32b, F-V2-REFILL-SILENCIOSO) sólo aparece
cuando `refill=true`, había ≥1 zona existente y el refill de seguridad NO
corrió — nunca cuando `existentes=0` (ya lo dice ese campo) ni cuando el
refill sí corrió. Tres valores, dos legítimos y uno que rompe contrato:
`"editor_closed"` y `"cross_project"` son caminos de diseño ya documentados
en `reloaded` (sin error); `"reload_failed"` significa que la recarga se
intentó y lanzó una excepción real — antes de sesión 32b esto se descartaba
en silencio (`reloaded: false, refilladas: 0` sin ningún error visible,
dejando el plano GND sin el clearance de D-19.1 indefinidamente). Desde
sesión 32b, `"reload_failed"` con zonas presentes levanta
`POST_ROUTE_REFILL_SKIPPED` en vez de completar en silencio (ver Taxonomía).
El guard no se relaja para "arreglarlo solo": si la recarga falló, el board
vivo todavía refleja el estado **pre-ruteo** (el `save_board` implícito bajó
live→disco antes de que Freerouting escribiera) — refillear y guardar ese
vivo pisaría el ruteo recién persistido en disco, así que el error explícito
es la única opción segura (ver ADR-0012 §"Extensión F-V2 (sesión 32b)").

**Campos `stitched_vias` / `orphan_pads` de `route_board` (sesión 32d,
F-D5-01, ADR-0012 §"F-D5-01 stitching").** Ausentes del payload cuando no
aplican (camino feliz: sin pads huérfanos tras el refill final, ningún
campo nuevo, ningún costo adicional). Requieren `reloaded=true` y
`zones.existentes > 0` — sin board vivo sincronizado no hay IPC con el que
evaluar geometría ni crear vías.

- `stitched_vias`: `[{pad, net, x_mm, y_mm, layers: [capa_pad, capa_opuesta],
  kiid}]` — una entrada por cada vía que `route_board` creó automáticamente
  para cerrar un pad huérfano. `pad` es la descripción cruda del DRC
  (dependiente del locale de KiCad, sólo para lectura humana — el matching
  interno es por posición, nunca por texto). Cuando se stitchea ≥1 vía,
  `route_board` vuelve a refillear/`enforce_hole_clearance`/`save_board` y a
  medir DRC — `drc.err_post`/`por_tipo` del payload reflejan el estado FINAL
  persistido (D-23.2 se mantiene: disco == memoria == `err_post`).
- `orphan_pads`: `[{pad, net, x_mm, y_mm, reason}]` — pads huérfanos post-
  refill que NO se stitchearon porque algún guardrail geométrico rechazó
  (ver ADR-0012 para las 5 condiciones). `reason` identifica cuál: `"sin
  zona de cobre propia"`, `"fuera del outline de la zona"`, `"sin zona en
  capa opuesta"`, `"cobre ajeno en la región inmediata"`. **Nunca es un
  error** — es información para que el llamador decida (p. ej. mover el
  pad, ensanchar el corredor, stitchear manualmente con `add_via` si
  considera aceptable el riesgo que el guardrail evitó).
- Fallo real: si `add_via` falla técnicamente, propaga su código existente
  sin reintento (D-07.1). Si el `save_board()` del re-persist post-stitching
  falla, `POST_ROUTE_PERSIST_FAILED` (mismo código de sesión 24, mismo
  `data.live_has_fix: true`) — ningún código de error nuevo se agregó al
  catálogo (F3 intacta).

**`add_zone` / `add_keepout_zone` / `get_zones` / `fill_zones` / `delete_zone`
(sesión 19, P4.1-P4.4, investigación `docs/investigacion/19-zonas-ipc.md`).**
Zonas de cobre (plano GND, típicamente) y keepouts (rule areas sin net) sobre
el board vivo, vía `kipy.board_types.Zone` (un solo tipo cubre ambos —
distinguidos por `Zone.type`: `ZT_COPPER` vs `ZT_RULE_AREA`). Geometría: MVP
soporta **una capa de cobre por zona**, polígono simple (no auto-intersectante)
de 3 a 20 vértices, o `bbox=[min_x,min_y,max_x,max_y]` como atajo para el caso
rectangular común (se expande a 4 vértices internamente — mismo formato que
`get_zones` reconoce al decidir si imprime `bbox=` o `verts=N`). Un círculo
(p. ej. keepout ~15mm bajo una antena) se aproxima con 12-16 vértices.

- `add_zone(net, layer, bbox=|polygon=, priority?=0, fill?=true, base_snap?)`:
  refill automático por defecto (`fill=true` — caso común "quiero un plano
  funcional ya"); `fill=false` difiere el costo (`refill_zones()` de kipy es
  **bloqueante con polling**, hasta 30s). Devuelve JSON `{zone_id, filled,
  area_mm2, snap_id}`.
- `add_keepout_zone(layer, bbox=|polygon=, no_tracks?=true, no_vias?=true,
  no_pours?=true, no_footprints?=false, base_snap?)`: `layer="all"` aplica a
  todas las capas de cobre habilitadas del stackup (no asume 2 capas fijas).
  Devuelve JSON `{zone_id, keepout_flags, area_mm2, snap_id}`.
- `get_zones(layer?, net?, kind?, max_tokens?)`: al menos un filtro
  obligatorio (mismo patrón D-16.1 que `get_tracks`), mismo presupuesto de
  tokens. Formato compacto propio (NO TOON, F1 intacto):
  `ZONES|v1|<filtro>|N` + una línea `Z <id> <kind> <net|-> <layer> bbox=...|verts=N area=... filled=0|1`
  por zona. `kind` distingue `"copper"`/`"keepout"` en la salida.
- `fill_zones(zone_id?, base_snap?)`: **kipy 0.7.1 no tiene fill selectivo por
  zona** (`Board.refill_zones()` siempre recalcula TODAS las zonas de cobre
  del board — confirmado en la investigación P4.0 §3). `zone_id`, si se pasa,
  sólo **valida que exista** (`ZONE_ID_STALE` si no) — no acota qué se
  refillea. Idempotente. Devuelve JSON `{zones_filled, duration_ms, snap_id}`.
- `delete_zone(id, base_snap?)`: simétrico a `delete_track`/`delete_via` pero
  **sólo por id** — a diferencia del cobre, una zona no tiene un "punto
  cercano" natural para matching geométrico ambiguo. `ZONE_ID_STALE` si el
  KIID no resuelve.

Las 4 mutaciones (`add_zone`, `add_keepout_zone`, `fill_zones`, `delete_zone`)
pasan por el guard reforzado `check_no_external_disk_edit` (P3.2) — mismo
tratamiento que `add_track`/`add_via`/`save_board` (ver más abajo). Fuera de
alcance del MVP (defaults de KiCad, sin lógica propia): pad connection style
(solid/thermal/none), clearance override por zona, prioridad de resolución
entre zonas superpuestas (se expone `priority` pero sin árbitro propio),
zonas multi-capa en una sola llamada, polígonos >20 vértices o con huecos.

**Workaround `enforce_hole_clearance` (sesión 21, fix F-D3-01,
`docs/historico/dogfooding/dogfood3-fricciones.md` F-01/F-03,
`docs/investigacion/21-fill-zones-holes.md`).** El fill de zona de kipy 0.7.1
podía dejar 0.0000mm de clearance contra agujeros PTH/NPTH o vías de otro net
(short físico real invisible en el `.kicad_pcb`) — la investigación de sesión
21 (motor sintético + 3 reproducciones vía el pipeline real de kicad-mcp) no
logró aislar la condición exacta que lo dispara (posibles candidatos: fill
inicial sobre board vacío, o el round-trip real de Freerouting — ver la
investigación §4), así que el fix es un **workaround post-fill defensivo**
(decisión humana explícita, no una corrección del cómputo interno de kipy,
que no expone esa superficie): tras **todo** `refill_zones()` — en
`add_zone(fill=true)`, `fill_zones()`, y el refill interno de `route_board` —
se protege PROACTIVAMENTE cada pad con drill (PTH/NPTH) o vía de net distinto
al de la zona con un **keepout de cobre** circular (radio = radio del
agujero + `min_hole_clearance` del proyecto + margen de 0.02mm), mecanismo ya
confirmado correcto por el workaround manual que el agente del D3 aplicó a
mano (`delete_zone`+`add_zone` con muescas), y se refillea de nuevo.

**Efecto secundario visible en `get_zones`:** tras cualquier fill/refill,
pueden aparecer keepouts nuevos con nombre `__kicadmcp_hc__pad_<ref>_<pad>` o
`__kicadmcp_hc__via_<kiid>` — auto-generados, no creados por el agente.
Idempotente: cada pasada borra sus propios keepouts de la pasada anterior
antes de recalcular (no acumulan duplicados entre llamadas repetidas de
`route_board`). No afecta el contrato JSON de ninguna tool (ni `add_zone` ni
`fill_zones` cambian su forma de retorno) — sólo agrega geometría de
protección al board, visible únicamente si se lista `get_zones`.

**Persistencia D-23.2 (ADR-0012, extendido sesión 27).** `fill_zones` y
`add_zone(fill=true)` guardan el board a disco (`save_board()` interno,
incondicional en `fill_zones`; dentro del `if fill:` en `add_zone`)
inmediatamente después del bloque refill+`enforce_hole_clearance` — mismo
contrato que `route_board` desde sesión 24: al retornar OK, disco == vivo,
sin que el llamador tenga que invocar `save_board()` aparte. Si esa escritura
falla, la tool levanta `POST_ZONE_PERSIST_FAILED` (el vivo ya tiene el fix; el
disco no). `add_zone(fill=false)` no persiste — no hay nada que fillar, mismo
comportamiento que antes de sesión 27.

**`get_component_detail` (sesión 11, D-11.3).** Detalle geométrico de un
footprint **bajo demanda** (sale de reservados; ver más abajo). Devuelve, en
TOON compacto: posición y rotación del footprint, bbox (courtyard si el
footprint lo define, si no la envolvente de pads; `src:courtyard|pads`), y la
lista de pads con número, net, **posición ABSOLUTA** (ya rotada por kipy —
elimina la cuenta a mano del dogfooding F-04), tamaño y capa. Fuente: el board
vivo. `kind="pcb"` es lo soportado; `kind="sch"` → `INVALID_PARAMS` con hint
honesto (futuro). Presupuesto: un IC de ~30 pads ≈ ≤~350 tok; un conector de
75 pads (U19) ≈ ~900 tok; una R de 2 pads ≈ ~50 tok. Formato:
`DETAIL|U19|pcb|at:234.3,64.1|rot:0|bbox:115.9x8.1|box:...|src:courtyard`
seguido de `[PADS] N` y una línea `num net x,y WxH capa` por pad.

**`get_footprint_neighbors` (sesión 21, P1, F-D3-04
`docs/historico/dogfooding/dogfood3-fricciones.md`).** Tool de **solo lectura** —
"qué hay alrededor de un footprint en un radio dado", sin tener que
reconstruir el mapa a mano con `get_tracks(bbox=)` iterativo (el D3 gastó 35
min/5 intentos rutéando cerca de J1 exactamente por esto). Reutiliza
`get_component_detail` (bbox/pads del target y de cada vecino candidato),
`list_all_copper` (tracks/arcos/vías, mismo pass que `get_tracks`),
`list_pad_holes` (nuevo, compartido con el workaround de F-D3-01 — agujeros
PTH/NPTH con ref/net/diámetro) y `board_outline` (bbox de Edge.Cuts) — no
reinventa geometría de colisión.

Devuelve JSON:
```json
{
  "ref": "J1", "center": [190.0, 48.0], "bbox": [186.5, 46.0, 193.5, 50.0],
  "neighbors": {
    "pads": [{"ref": "R3", "pad": "1", "at": [196.0, 48.0], "net": "+3V3", "dist_mm": 2.5}],
    "tracks": [{"id": "...", "net": "/MOSI", "layer": "F.Cu", "closest_point": [x, y], "dist_mm": 1.8}],
    "vias": [{"id": "...", "net": "GND", "at": [x, y], "dist_mm": 0.9}],
    "holes": [{"kind": "npth", "at": [192.5, 47.0], "diameter_mm": 0.99, "belongs_to": "J1", "dist_mm": 0.5}],
    "edge": {"closest_edge": "right", "dist_mm": 0.5}
  }
}
```

`ref` inexistente → `COMPONENT_NOT_FOUND` (mismo que `get_component_detail`).
**Distancia = mínimo entre el bbox del footprint target y el ítem vecino**
(no punto-a-punto): geometría punto-a-AABB para pads/holes/vías, y una
aproximación por extremos del segmento (no el segmento-a-rectángulo exacto)
para tracks/arcos — mismo nivel de rigor ya aceptado en otras partes del
catálogo (p. ej. `bloqueadas[].causa` de `route_board`). `holes` incluye
tanto los agujeros PROPIOS del target (p. ej. los 3 NPTH mecánicos de un
conector Tag-Connect) como los AJENOS dentro del radio — `belongs_to`
distingue. `edge` es `null` si el lado más cercano del board está más lejos
que `radius_mm` (el board se asume rectangular, mismo supuesto que
`board_outline`). Cada categoría es desactivable (`include_pads`,
`include_tracks`, `include_vias`, `include_holes`, `include_edge`) para
acotar el presupuesto. Mismo mecanismo de `CONTEXT_BUDGET_IMPOSSIBLE` que
`get_tracks`/`get_zones` (D4, 800 tok default) — hint sugiere achicar
`radius_mm` o desactivar categorías. Sujeto al aviso `live_stale` (clave
`aviso` en el JSON si el disco está adelante del editor vivo — no bloquea).
Read-only: no pasa por G1 ni por `check_no_external_disk_edit`.

## Categoría `sch` (v0.2 — mutaciones de esquemático, sesión 08)

Superficie de mutación complementaria a `pcb`: opera sobre archivos
`.kicad_sch` con `kicad-skip`, no vía IPC. Mismo Gate G1 + audit JSONL.

| Tool | Descripción | Parámetros | Refresh | Errores posibles |
|---|---|---|---|---|
| `add_symbol` | Clona un símbolo (de la hoja, o de una paleta con `source`) y lo coloca con nueva ref | `sheet`, `lib_id`, `ref`, `x_mm`, `y_mm`, `base_snap?`, `source?` | confirm | `INVALID_PARAMS`, `PATH_OUTSIDE_PROJECT`, `PROJECT_NOT_FOUND`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `KICAD_CLI_FAILED` |
| `set_value` | Cambia el `Value` de un símbolo existente (localiza la hoja por ref) | `ref`, `value`, `base_snap?` | confirm | `INVALID_PARAMS`, `COMPONENT_NOT_FOUND`, `PROJECT_NOT_FOUND`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `KICAD_CLI_FAILED` |
| `set_footprint` | Asigna el `Footprint` (`lib:name`) de un símbolo existente | `ref`, `footprint_id`, `base_snap?` | confirm | `INVALID_PARAMS`, `COMPONENT_NOT_FOUND`, `PROJECT_NOT_FOUND`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `KICAD_CLI_FAILED` |
| `connect_pins` | Conecta dos pines (`REF.PIN`) por labels locales homónimos | `pin_a`, `pin_b`, `net_name`, `base_snap?` | confirm | `INVALID_PARAMS`, `COMPONENT_NOT_FOUND`, `PROJECT_NOT_FOUND`, `SNAPSHOT_STALE`, `EXTERNAL_EDIT_DETECTED`, `KICAD_CLI_FAILED` |

`connect_pins` — decisiones vinculantes (D-12.2):

1. **Semántica:** coloca un label LOCAL con nombre `net_name` en la posición
   absoluta de cada pin (`SymbolPin.location` de kicad-skip ya resuelve
   origen+offset+rotación). Dos labels locales homónimos netean los pines —
   práctica estándar de KiCad, verificada por netlist en el spike sesión 12.
2. **Scope de hoja:** los labels locales conectan sólo dentro de una hoja →
   `pin_a` y `pin_b` deben vivir en la MISMA hoja. Refs en hojas distintas →
   `INVALID_PARAMS` (labels globales/jerárquicos quedan fuera de scope).
3. **`net_name` obligatorio:** el agente LLM elige nombres significativos;
   autogenerar invita a basura. Vacío / mismo pin dos veces → `INVALID_PARAMS`.
   Pin inexistente en el símbolo → `INVALID_PARAMS` con los números disponibles.
4. **Caveat de prioridad:** si un pin ya carga un label global/jerárquico, el
   netlist real conserva ese nombre (prioridad global) y `connect_pins` sólo
   mergea los nets; sobre pines flotantes, el net resultante lleva `net_name`
   (con prefijo de sheet-path `/`). El snapshot derivado marca `net_name` en
   ambos pines — es una vista; el netlist es la verdad.
5. **Snapshot / G1 / audit / verificación:** idénticos a `add_symbol`. La
   verificación de efecto (D-06.3) re-lee la hoja y confirma un label
   `net_name` en cada posición.

Confirmación (≤ 50 tokens):
`OK connect_pins R1.2<->R2.2 net=I2C_SDA in fixture.kicad_sch [snap:5]`.

`set_value` / `set_footprint` — decisiones vinculantes (D-12.1):

1. **Localización por ref:** las refs son únicas por proyecto, así que ambas
   tools ubican la hoja del símbolo recorriendo todos los `.kicad_sch` del
   root (no piden `sheet`). Ref inexistente → `COMPONENT_NOT_FOUND` con
   refs similares por edit-distance.
2. **`set_footprint` valida FORMATO, no existencia:** exige `lib:name`
   (`^[A-Za-z0-9_.\-]+:[A-Za-z0-9_.\-]+$`) pero NO comprueba que la huella
   exista en las librerías del sistema (el MVP no tiene acceso). KiCad marca
   la huella faltante al asignar/actualizar el PCB. El agente elige nombres
   válidos; la responsabilidad de existencia es del humano/KiCad.
3. **Regla 6 (borde de escritura):** `value` y `footprint_id` se rechazan si
   traen caracteres de control/saltos de línea o exceden 40 chars
   (`INVALID_PARAMS`) antes de tocar disco. `value` vacío se rechaza. El
   encoder TOON re-sanitiza `value` al leerlo (§5), así que los caracteres
   estructurales no se rechazan en escritura (footprint lleva `:` legítimo).
4. **Snapshot / G1 / audit:** idénticos a `add_symbol` — G1 backup 1ª vez,
   verificación de efecto re-leyendo la hoja (D-06.3), snapshot de DISCO
   post-write con mtimes frescos (D-06.2). `set_value` deriva el post-estado
   reemplazando el `value` del Component; `set_footprint` no altera el
   `NormalizedState` (el footprint no se modela) pero registra igual un
   snapshot fresco para encadenar `base_snap`.

Confirmaciones (≤ 50 tokens):
`OK set_value R1 '10k'->'22k' in fixture.kicad_sch [snap:3]` ·
`OK set_footprint R1 ->Resistor_SMD:R_0805_2012Metric in fixture.kicad_sch [snap:4]`.

`add_symbol` — decisiones vinculantes (D-08.5, ampliadas por D-12.3):

1. **Librería**: clonado desde un símbolo/template ya instanciado. Fuente
   (`source`, D-12.3): explícito > `paleta.kicad_sch` en la raíz si existe >
   la hoja destino (clone intra-archivo, comportamiento histórico si no hay
   paleta). El clone **cross-file** copia la definición de librería (dedup si
   el destino ya la tiene) y anexa una instancia con ref/uuid/posición nuevos
   vía el árbol S-expr crudo (kicad-skip bloquea el clone entre archivos por
   sus wrappers; spike sesión 12 lo verificó a nivel de árbol). `source`
   inexistente → `PROJECT_NOT_FOUND`; `lib_id` ausente en la fuente →
   `INVALID_PARAMS` con los lib_ids disponibles. La `paleta.kicad_sch` es un
   archivo SEPARADO (no parte de la jerarquía de diseño): sus refs de template
   NO cuentan como colisión ni aparecen en hints de hojas. Ver
   `docs/guias/guia-paleta.md`. Pick desde librerías del SISTEMA sigue fuera de scope.
2. **Cableado**: `add_symbol` **coloca**, no conecta. El símbolo nuevo
   sale con todos sus pines como `net=None` (§2 TOON: `">-"`). Conexión
   de pines en `connect_pins` (v0.5).
3. **Superficie**: toca SOLO el `.kicad_sch` indicado. No genera
   footprint ni toca el `.kicad_pcb`. La re-anotación/sync sch↔pcb la
   hace KiCad (F5 → File → Update PCB from Schematic o similar).
4. **Snapshot Store**: registra un snapshot de DISCO post-write con
   `mtimes` frescos del proyecto (D-06.2). El patrón vivo
   (`mtimes=None`) es exclusivo de mutaciones IPC. El `snap_id` del
   confirm es válido como `base_snap` de la próxima mutación.

Confirmación de éxito (≤ 50 tokens): `OK add_symbol R99 FIXLIB:R2
@(175.0,60.0) in fixture.kicad_sch [snap:1]`.

**Hazard del editor abierto (documentado, no resuelto en MVP).** Si el
usuario tiene el `.kicad_sch` abierto en KiCad al momento de la
mutación, KiCad detectará el cambio en disco cuando vuelva a la ventana
y le mostrará "El archivo cambió en disco, ¿recargar?". Cerrar el
archivo en KiCad antes de mutar es la práctica segura; sync sch↔pcb en
KiCad exige que el usuario haga la re-anotación.

Validaciones pre-mutación:

- Ref sanitizada (regla 6): `^[A-Za-z][A-Za-z0-9_]{0,14}[0-9]$`, ≤16
  chars. Refs con backticks, pipes, espacios o chars de control se
  rechazan con `INVALID_PARAMS` antes de tocar disco.
- Ref sin colisión en NINGUNA hoja del proyecto (recorre todos los
  `.kicad_sch` del root). Colisión → `INVALID_PARAMS` + hint con la hoja
  donde ya vive el ref.
- `lib_id` instanciado en la hoja destino. Si no, `INVALID_PARAMS` con
  hint listando los primeros 5 lib_ids disponibles.
- Coordenadas dentro del bbox de la hoja (bounding box de los símbolos
  existentes + 200 mm de margen). Fuera → `INVALID_PARAMS`.
- `base_snap` opcional: mismo contrato que las tools de `pcb`
  (`SNAPSHOT_STALE` / `EXTERNAL_EDIT_DETECTED`).

Verificación de efecto (D-06.3): re-lee el archivo escrito con
`kicad-skip` y confirma que el símbolo aparece con el `lib_id` y las
coordenadas pedidas (tolerancia 1e-3 mm). Divergencia → `KICAD_CLI_FAILED`
(bug interno, mutación quedó en estado inconsistente).

Parámetro común `base_snap` (sesión 04 T4, aditivo):
- Ausente → la mutación procede sin verificación de coherencia con el
  estado que vio el agente (comportamiento pre-v0.3) — **excepto** en
  `save_board`/`add_track`/`add_via`/`delete_track`/`delete_via`/
  `set_footprint_ref` (sesión 31b), donde el guard de mtime de P3.2
  (abajo) corre igual, con o sin `base_snap`.
- Presente y no está en el Snapshot Store → `SNAPSHOT_STALE`; el hint
  instruye pedir `get_world_context` de nuevo (retención = 10 snapshots
  por proceso servidor).
- Presente pero el `mtime` de algún archivo del proyecto difiere del
  registrado en ese snapshot → `EXTERNAL_EDIT_DETECTED`; el usuario
  editó fuera del agente y hay que re-sync antes de mutar.
- Presente y todo coincide → la mutación procede; `snap_id` del confirm
  ecoa `base_snap`.

**Guard de mtime sin `base_snap` (sesión 18, P3.2, red de seguridad
complementaria a D-14.1; extendido sesión 19 P4 a las tools de zonas).**
`save_board`, `add_track`, `add_via`, `delete_track`, `delete_via` y —desde
la sesión 19— `add_zone`, `add_keepout_zone`, `fill_zones`, `delete_zone` y
—desde sesión 31b— `set_footprint_ref`
(las tools de mayor riesgo de pisar disco) comparan el mtime ACTUAL del
`.kicad_pcb` contra el último snapshot de
**disco** que cualquier tool de este proceso registró (`route_board`,
`save_board`, `reload_board_from_disk`, `get_world_context`...) — corre
SIEMPRE, no sólo cuando el agente pasa `base_snap` explícitamente. Si el
proceso todavía no registró ningún snapshot de disco (nada contra qué
comparar) el guard no hace nada — mismo criterio que un snapshot vivo
(`mtimes=None`) en `validate_base_snap`. Divergencia → `EXTERNAL_EDIT_DETECTED`
con hint "recargá el board vivo con `reload_board_from_disk()` (o
File→Revert) y reintentá". Complementario, NO sustituto, del flag
`live_stale`: ese flag vive en memoria de UN proceso y modela "sé que
`route_board` dejó el vivo atrás"; este guard sobrevive a que la recarga
automática de P3.1 falle algún día (bug de kipy, versión distinta de KiCad)
y cubre ediciones externas silenciosas del `.kicad_pcb` que el flag no
puede ver por sí solo.

## Nombres reservados (fases futuras — no implementar, no renombrar)

v0.2: `place_footprint` (los ya implementados —`move_footprint`,
`add_track`, `add_via`, `add_symbol`, `set_value`, `set_footprint`,
`connect_pins`, `draw_board_outline`— se mueven a las secciones `pcb` y `sch`).
`add_zone` SALIÓ de reservados en la sesión 19 (P4.1) — implementado en la
categoría `pcb` junto con `add_keepout_zone`, `get_zones`, `fill_zones` y
`delete_zone` (ver arriba y `docs/investigacion/19-zonas-ipc.md`).

`reload_in_gui` — **sigue no factible para el Schematic Editor en KiCad 10
(diferido a KiCad 11).** La IPC de esquemático (documento + `revert()`) es
`versionadded 0.7.0 (KiCad 11)`; el objeto `KiCad` de esta versión no expone
reload agnóstico del editor y KiCad 10.0.4 responde `no handler available` a
peticiones de documento de tipo schematic (spike sesión 12, D-12.4). El
hazard "tras mutar el sch con KiCad abierto, el humano acepta el aviso de
recarga" queda documentado (`docs/guias/guia-paleta.md`); no se construye nada para
`sch`.

**Corrección de alcance (sesión 18, P3.0):** D-12.4 nunca se probó contra el
**PCB Editor**, que sí tiene IPC completo en KiCad 10 — `Board.revert()` (a
diferencia de `Schematic.revert()`) NO es `versionadded 0.7.0` y funciona
verificado en vivo contra KiCad 10.0.4
(`docs/investigacion/18-recarga-ipc.md`). Esa mitad del problema quedó
resuelta con la tool `reload_board_from_disk` (categoría `pcb`, ver arriba) —
`reload_in_gui` como nombre reservado queda acotado exclusivamente al caso
`sch`, que sigue sin solución programática en KiCad 10.
v0.3: `get_session_summary`, `checkpoint` (el ya implementado
`get_context_delta` se mueve a la categoría `world`).
v0.4: `suggest_positions`. (`route_with_freerouting` se realizó como
`route_board` en la sesión 14 — categoría `pcb`, D-14.1..D-14.4/ADR-0011.)

**Consultas de detalle (D-09.4 / D-R7 — reservadas, no implementadas):**
`get_net_detail`, `list_unconnected`. Se implementan **sólo** si el dogfooding
demuestra que el agente las necesita. `get_component_detail` SALIÓ de reservados
en la sesión 11 (D-11.3, D-R9): el dogfooding demostró la necesidad (F-04/F-06/
F-07 exigían parsear el `.kicad_pcb` crudo para obtener pads absolutos); ahora
vive en la categoría `pcb`.

Reservarlos ahora evita que el agente invente nombres divergentes en prompts,
docs o tests intermedios.

**Eliminada del diseño (no reservada):** `discover_tools` / router por
categorías. Resolvía "100+ schemas queman la ventana"
(`arquitectura.md §4.1`), pero este server expone ~13 tools y el roadmap
realista suma <10 más: 12-13 tools no justifican un router (D-R7,
`ADR-0009 §nota relacionada`). Nunca se escribió código; se retira del
catálogo para no prometer una superficie que no existe.

## Taxonomía de errores (completa, F3)

| Código | Significado | ¿Reintentable? | Guía del hint |
|---|---|---|---|
| `KICAD_NOT_RUNNING` | No hay socket IPC disponible | Sí, tras acción del usuario | Instruir: abrir KiCad y habilitar API en Preferences→Plugins |
| `KICAD_TIMEOUT` | Request IPC excedió el timeout (2 s) | Sí, 1 reintento | Sugerir reducir alcance de la operación |
| `KICAD_RESTARTED` | `KICAD_API_TOKEN` cambió a mitad de sesión | Sí | Instruir: pedir `get_world_context` (snapshots invalidados) |
| `KICAD_CLI_MISSING` | kicad-cli no está en PATH | No | Instrucción de instalación |
| `KICAD_CLI_FAILED` | kicad-cli devolvió error | Depende | Incluir stderr resumido y saneado (≤ 200 chars) |
| `PROJECT_NOT_FOUND` | No hay proyecto activo o la ruta no existe | No | Listar qué se buscó y dónde |
| `PROJECT_NOT_CONFIGURED` | F-02. Específico de `health`: `KICAD_MCP_PROJECT` no está exportada | No | Instruir: exportar la env var con la ruta del proyecto activo |
| `PROJECT_PATH_NOT_FOUND` | F-02. Específico de `health`: `KICAD_MCP_PROJECT` exportada pero el path no existe o no es un directorio | No | Instruir: corregir la env var — no repetir "exportá la variable", ya lo está |
| `COMPONENT_NOT_FOUND` | Ref inexistente en el snapshot vigente | No | Refs similares por distancia de edición (máx 3) |
| `NET_NOT_FOUND` | Net inexistente | No | Nets similares (máx 3) |
| `SNAPSHOT_STALE` | `base_snap` expiró o fue invalidado | No | Instruir: pedir contexto completo, no reintentar el delta |
| `EXTERNAL_EDIT_DETECTED` | El usuario editó fuera del agente (mtime) | No | Instruir: re-sync completo antes de continuar |
| `CONTEXT_BUDGET_IMPOSSIBLE` | El estado no cabe ni degradado | No | Sugerir presupuesto mínimo calculado o reducir radio |
| `UNSUPPORTED_HIERARCHY` | Esquemático multi-hoja (fuera del alcance MVP) | No | Declarar la limitación; nunca procesar parcialmente en silencio |
| `EXPORT_BLOCKED_BY_DRC` | Gate G3: hay violaciones de severidad error | Sí, tras resolver | Incluir el conteo y las 3 primeras violaciones |
| `GATE_DENIED` | Gate interactivo (G2/G4) rechazado por el usuario | No | Explicar qué gate y por qué se disparó |
| `BUDGET_EXCEEDED` | Gate G4: techo de sesión alcanzado | No | Requiere acción explícita del usuario |
| `INVALID_PARAMS` | Parámetros no validan contra el schema | No | Nombrar el campo exacto y el valor recibido |
| `PATH_OUTSIDE_PROJECT` | Ruta fuera de la raíz del proyecto | No | Mostrar la raíz permitida; jamás la ruta canónica del sistema |
| `TRACK_ID_STALE` | El `id` de `get_tracks` no resuelve (board mutado/recargado) o apunta a otro `kind` | No | Instruir: re-listar con `get_tracks` y usar un id vigente |
| `ROUTE_NET_BLOCKED` | Sesión 17, P2.2. Net que `route_board` no pudo rutear (0 wires en el `.ses`) | Sí, tras cambios manuales | **Informativo, nunca se lanza como excepción** — viaja embebido en `route_board`'s `nets.bloqueadas[].code`/`causa` (mínimo honesto: "sin camino aparente; revisar manualmente", sin identificar el bloqueador concreto — diferido a 17b) |
| `RELOAD_FAILED` | Sesión 18, P3.1. `reload_board_from_disk()` no pudo recargar el PCB Editor vivo (típicamente: no hay board abierto) | Sí, tras abrir el editor / reintentar | Instruir: abrir el `.kicad_pcb` en KiCad y reintentar, o hacer File→Revert manualmente si ya estaba abierto |
| `INVALID_ZONE_GEOMETRY` | Sesión 19, P4.1. `bbox`/`polygon` de `add_zone`/`add_keepout_zone` inválidos: ni uno ni el otro, ambos, polígono con <3 o >20 vértices, o auto-intersectante | No | Especialización de `INVALID_PARAMS` para geometría de zonas; nombrar el problema concreto (conteo de vértices, min>max, etc.) |
| `ZONE_ID_STALE` | Sesión 19, P4.4. El `id`/`zone_id` de `get_zones` no resuelve (`delete_zone`, `fill_zones(zone_id=)`) — board mutado/recargado desde el `get_zones` que lo emitió | No | Instruir: re-listar con `get_zones` y usar un id vigente (espejo de `TRACK_ID_STALE`) |
| `NET_ASSIGNMENT_MISMATCH` | Sesión 19d. `add_track`/`add_via` verifican el net real post-creación contra lo pedido — KiCad reasigna el ítem al net del cobre físico bajo su geometría (confirmado en vivo, 19c Bloque 1 + 19d.0); en mismatch la tool revierte la creación (el board queda sin cambio neto) | No | El punto/trazado pisa cobre de otro net; verificar coordenadas con `get_tracks(bbox=...)` o borrar el cobre ajeno primero. `data`: `requested_net`, `actual_net`, `at` (mm) |
| `POST_ROUTE_PERSIST_FAILED` | Sesión 24 (D-23.2, ADR-0012, cierre F-D4-02). `route_board` ruteó y corrió su refill+enforce interno con éxito (el board VIVO ya tiene el clearance arreglado) pero `save_board()` falló al persistirlo a disco — distinto de `EXTERNAL_EDIT_DETECTED` (que indica una edición externa; acá el propio proceso no pudo escribir) | Sí, tras liberar KiCad | El board vivo tiene el estado correcto; reintentar `save_board()` manual o descartar los cambios. `data`: `pcb`, `live_has_fix` |
| `POST_ZONE_PERSIST_FAILED` | Sesión 27 (extensión de D-23.2, ADR-0012), sesión 34a-fix-1 (extensión a `delete_tracks_bulk`). `fill_zones`, `add_zone(fill=true)` o `delete_tracks_bulk` (cuando el borrado toca ≥1 zona de cobre) corrieron su refill+enforce interno con éxito (el board VIVO ya tiene el clearance arreglado) pero `save_board()` falló al persistirlo a disco — semánticamente equivalente a `POST_ROUTE_PERSIST_FAILED`; discriminado por origen del llamador, no por semántica (unificar los dos códigos queda como deuda de bajo impacto post-Fase 3) | Sí, tras liberar KiCad | El board vivo tiene el estado correcto; reintentar `save_board()` manual o descartar los cambios. `data`: `pcb`, `live_has_fix` |
| `DUPLICATE_REFS` | Sesión 31b (ADR-0013, F-V1-02). Dos usos: (1) pre-check de `route_board` — 2+ footprints comparten reference designator en el board, `pcbnew.ExportSpecctraDSN` falla enteramente en ese estado; (2) `set_footprint_ref` sin `kiid` (o con uno stale) sobre un `ref` ya duplicado — ambigüedad, nunca se resuelve a ciegas | Sí, tras anotar/elegir kiid | (1) Instruir: `set_footprint_ref(ref, new_ref, kiid=...)` para cada ref duplicado, `data.duplicates: [{ref, kiids}]`. (2) Elegir un kiid de `data.candidates: [{kiid, x_mm, y_mm, value}]` y reintentar |
| `POST_ROUTE_REFILL_SKIPPED` | Sesión 32b (F-V2-REFILL-SILENCIOSO, extensión D-23.2/ADR-0012). `route_board(refill=true)` ruteó y escribió el board a disco, pero la recarga automática del editor vivo (`reload_board_from_disk`) falló con ≥1 zona de cobre preexistente: el refill de seguridad contra el plano GND (D-19.1) NO corrió — refillear el vivo desactualizado pisaría el ruteo recién escrito. Antes de sesión 32b esto se descartaba en silencio (`reloaded: false, zones.refilladas: 0` sin ningún error); reproducido en sesiones 31c y 32. Sesión 50 (F-RELOAD-STALE-POST-ROUTE, extensión ADR-0012): si la recarga falla específicamente con `KICAD_NOT_RUNNING` (causa exacta no confirmada — parece intermitente, no una conexión que muere por inactividad simple, ver ADR-0012), se reintenta UNA vez con un handle completamente fresco antes de llegar acá — D-07.1 sigue intacto (no se reintenta la MISMA conexión, la reconexión ya la fuerza `_supervise`); otros códigos de error no reintentan | Sí, tras recuperación manual | El ruteo en disco es válido pero le falta el clearance contra la zona; correr `reload_board_from_disk()` y después `fill_zones()`. `data`: `pcb`, `snap`, `zones_existentes`, `zones_refilladas`, `tracks_added`, `vias_added`, `drc_err_post`, `reload_error_code` |

Reglas de la taxonomía: los códigos son SCREAMING_SNAKE en inglés (estables
ante cambios de idioma de la UI); `message` y `hint` en el idioma de la
sesión; un error nunca incluye tracebacks, rutas absolutas del sistema ni
texto sin sanear proveniente del proyecto.

**Campo `data` del envelope (estándar opcional, F3 intacta).** El envelope
completo es `{code, message, hint, data?}`, donde `data: dict[str, Any] |
None` es un payload estructurado que enriquece el hint sin romper la
taxonomía: el código y su semántica siguen intactos, y el agente puede
correlacionar el fallo con su plan sin parsear el mensaje. Reglas:

- `data` es opcional; su ausencia equivale a `null` y se omite del envelope
  serializado. Consumidores tolerantes: nunca asumir presencia.
- Las claves de `data` son `snake_case` y estables por código de error (una
  vez publicadas no se renombran). Su semántica se documenta en la entrada
  del código o de la tool que las emite.
- Los códigos no cambian por decidir emitir `data`. Cualquier código puede
  ganar un payload estructurado en una sesión futura sin quebrar F3.

**Bug corregido en sesión 16: `data` no llegaba al agente.** `KicadMcpError`
lleva `data` desde su creación, pero el SDK `mcp` vendorizado colapsa **toda**
excepción de una tool a `str(e)` antes de responder (`ToolError`/
`_make_error_result`) — `to_dict()` (que sí serializa `data`) nunca se
invocaba en el camino real. El síntoma reportado en el dogfooding 2
(`delete_track` prometía `data.candidates` en el hint y no llegaba) era en
realidad un bug **de cualquier emisor de `data`**, no sólo de `delete_track`.
Fix: `KicadMcpError.__init__` ahora embebe `data` como JSON al final del
mensaje de la excepción (`... hint: <hint> data: {"clave": ...}`) — el único
canal que de verdad cruza la frontera MCP hoy. No requirió tocar el SDK
vendorizado (F5 intacta). Todo emisor de `data` preexistente (`SNAPSHOT_STALE`,
`KICAD_CLI_FAILED`, los de `route_board`) se beneficia del fix sin cambios de
código propio.

Emisores actuales:

- `SNAPSHOT_STALE` → `data.base_snap: int`, `data.retention: int`. El agente
  usa `base_snap` para saber cuál de sus snaps expiró y `retention` para
  entender cuántos hacia atrás puede cachar.
- `SNAPSHOT_STALE` con `data.reason: "live_chain_lost"` → se emite cuando el
  base es vivo pero el board de KiCad no está disponible al pedir el delta
  (sesión 06, D-06.1v2). El agente distingue esta variante del expirado por
  retención sin parsear el mensaje.
- `KICAD_CLI_FAILED` con `data.ipc_status: "busy" | "unhandled"` → clasifica
  fallos IPC de KiCad sin renombrar el código (sesión 07, D-07.2). Valores:
  - `"busy"` — KiCad devolvió `ApiStatusCode.AS_BUSY`: la UI está procesando
    otra operación (refill de zonas, DRC realtime, router auto). Hint fijo:
    "KiCad está ocupado con una operación en curso; reintentá en unos
    segundos." Reintentable por el agente; el bridge ya reintenta lecturas
    idempotentes (D-07.1) antes de propagar.
  - `"unhandled"` — KiCad devolvió `ApiStatusCode.AS_UNHANDLED`: el editor
    requerido no está abierto. Hint fijo: "El editor requerido no está
    abierto en KiCad (abrí el PCB Editor)." No reintentable sin acción del
    usuario.

  Los demás fallos IPC (incluido `ApiError` con código no distinguido) siguen
  emitiendo `KICAD_CLI_FAILED` sin `data.ipc_status`; el hint incluye el
  detalle sanitizado del mensaje original.
- `INVALID_PARAMS` de `delete_track`/`delete_via` (ambigüedad por
  coordenadas) → `data.candidates: list[{id, kind, net, pos|start/end, layer}]`
  (sesión 11, D-11.2; `id` agregado en sesión 16, D-16.2). El agente resuelve
  el candidato correcto con una segunda llamada `delete_track(id=...)` /
  `delete_via(id=...)` en vez de refinar coordenadas a ciegas.
- `INVALID_PARAMS` de `add_track` (colisión con pad de otro net) →
  `data.pad_net: str | None`, `data.pad_pos: [x_mm, y_mm]`,
  `data.clearance_mm: float` (sesión 16, D-16.4). El agente ubica el pad
  ofensor sin volver a pedir `get_component_detail`.
- `DUPLICATE_REFS` de `route_board` (pre-check) →
  `data.duplicates: list[{ref: str, kiids: list[str]}]` (sesión 31b,
  ADR-0013) — uno o más grupos de refs duplicados detectados antes del
  subprocess de exportación DSN. `DUPLICATE_REFS` de `set_footprint_ref`
  (ambigüedad, mismo espíritu que `delete_track`/`delete_via`) →
  `data.candidates: list[{kiid: str, x_mm: float, y_mm: float, value:
  str}]` — todas las instancias que comparten el `ref` pedido; el agente
  elige el `kiid` correcto en vez de resolver a ciegas.
