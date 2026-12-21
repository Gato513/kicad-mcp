# BACKLOG — entradas cerradas (archivo)

> Movidas sin cambios desde `docs/BACKLOG.md` en la reorganización del
> 2026-12-21, según la regla del propio BACKLOG ("Cómo mantener este
> documento": no acumular cerrados). Cada entrada conserva su texto y su
> evidencia originales; sus rutas y números de línea reflejan su época.
> El índice de una línea por entrada vive en `docs/BACKLOG.md`
> §"Cerrados archivados".

---

## F-PCBNEW-SWIG-PY314 — `pcbnew.py` (SWIG, del paquete `kicad`) rompe bajo Python 3.14 del sistema: `GetTracks()`/`GetDrawings()` fallan — ✅ CERRADO sesión 49, fix aplicado

**Origen:** hallazgo colateral durante la investigación de F-C4-01
(arriba), al intentar exportar un DSN real vía
`pcbnew.ExportSpecctraDSN` (el mismo script que usa
`bridge/autoroute.py:_EXPORT_DSN_SCRIPT`) con `/usr/bin/python3` (el
python del SISTEMA que `kicad-mcp` usa explícitamente, F5 — no es el venv
del proyecto).

**Síntoma:** `board.GetDrawings()` y `board.GetTracks()` (entre otros —
no se auditó la lista completa) fallan con
`AttributeError: 'SwigPyIterator' object has no attribute 'next'`.
`GetFootprints()` SÍ funciona (probado, 13 footprints OK). Causa exacta:
`/usr/lib/python3.14/site-packages/pcbnew.py` (generado por SWIG,
empaquetado por `kicad`, no es código de `kicad-mcp`) define su propio
`__iter__` que llama manualmente `it.next()` sobre un
`pcbnew.SwigPyIterator` — ese objeto expone `__next__` (protocolo Python
3 estándar, confirmado con `hasattr`) pero NO el alias `next` de
compatibilidad Python 2 que versiones anteriores de las bindings SWIG sí
incluían.

**Impacto en `kicad-mcp`:** `bridge/autoroute.py` usa exactamente este
patrón en `_EXPORT_DSN_SCRIPT` (`has_outline()` itera `GetDrawings()`) e
`_IMPORT_SES_SCRIPT` (`counts()` itera `GetTracks()`) — el pipeline real
de `route_board`/`fill_zones` sobre disco (paso 1 y 3 del round-trip de
autoroute, ver docstring del módulo) probablemente falla en esta máquina
tal como está, con una excepción Python cruda en el subprocess (no un
`NO_OUTLINE` limpio) — no confirmado end-to-end contra `route_board` real
en esta sesión (no había KiCad abierto), pero sí confirmado el fallo
puntual de los dos iteradores que esos scripts usan.

**Fix aplicado (sesión 49, `bridge/autoroute.py`):** monkeypatch de una
línea, guardado (sólo aplica si falta, no toca builds de `pcbnew` donde
`next` ya funciona), agregado al inicio de `_EXPORT_DSN_SCRIPT` e
`_IMPORT_SES_SCRIPT`:

```python
if not hasattr(pcbnew.SwigPyIterator, "next"):
    pcbnew.SwigPyIterator.next = pcbnew.SwigPyIterator.__next__
```

**Confirmado end-to-end contra el código real (no un script aparte):**
llamando directamente `kicad_mcp.bridge.autoroute._run_export_dsn` y
`_run_import_ses` (las funciones exactas que usa `route_board`) contra
`validation-suite/level-a/anavi-dev-mic/working/anavi-dev-mic.kicad_pcb`
— **antes** del fix ambas fallaban con `KicadMcpError(KICAD_CLI_FAILED)`
cuyo hint traía el traceback de `SwigPyIterator`; **después**, ambas
completan (`EXPORT SUCCEEDED: 2463044 bytes`,
`IMPORT SUCCEEDED: (79, 98, 6, 6)`). Confirma que esto SÍ bloqueaba
`route_board` real en esta máquina, no sólo el script standalone de la
investigación original.

**Cobertura de test (sesión 49, `tests/test_autoroute.py`):**
- `test_export_and_import_scripts_carry_the_swig_iterator_guard`
  (`unit`): el guard sigue presente como texto en ambos scripts — corre
  siempre, sin pcbnew real.
- `test_export_dsn_survives_py314_swig_iterator_bug` /
  `test_import_ses_counts_survives_py314_swig_iterator_bug`
  (`integration`, motor real): regresión directa contra
  `tests/fixtures/005_pcb_limpio`. Verificado manualmente (revirtiendo el
  fix temporalmente) que los 3 tests detectan la regresión si el guard se
  borra.

**Hallazgo colateral de esta confirmación, NO cerrado — ver entrada
nueva `F-DUPREFS-SILENT-NETLIST` más abajo:** al correr la suite
`integration` completa tras el fix, `test_pcb_session31b_duplicate_refs.py`
pasó a fallar — no por el fix en sí, sino porque destapó que su premisa
("pcbnew falla enteramente con refs duplicados") ya no es cierta en esta
versión de KiCad. Test dejado tal cual, sin tocar — es evidencia real de
un hallazgo nuevo, no una regresión de este fix.

**No investigado en esta sesión:** si el bug de `SwigPyIterator` ya
rompía antes de sesión 49 (regresión reciente del sistema, p. ej. un
`pacman -Syu` que subió Python a 3.14) o si es la primera vez que se
ejercita este código exacto en esta máquina; alcance completo (qué otras
llamadas `Get*()` de `pcbnew` en el resto del código de `kicad-mcp`
podrían compartir el mismo patrón, aunque ninguna otra fue encontrada al
grepear `import pcbnew` en `src/`).

**Fuente:** sesión 49. Fix en `src/kicad_mcp/bridge/autoroute.py`, tests
en `tests/test_autoroute.py`.

---

## F-V2-REFILL-SILENCIOSO — `route_board(refill=true)` puede no persistir el refill sin ningún error visible — ✅ CERRADO sesión 32b

**Origen:** sesión 32, segunda Validation Suite (Nivel B, ANAVI Macro Pad 12).

**Mecanismo confirmado** (`src/kicad_mcp/tools/pcb.py`): el bloque
post-ruteo de refill+`enforce_hole_clearance`+`save_board`
(`pcb.py:2728-2733`, activado por `refill=true`) sólo se ejecuta si
`reloaded is True`. `reloaded` depende de que
`bridge.reload_board_from_disk(open_board)` no lance `KicadMcpError`
(`pcb.py:2701-2710`) — una operación de **mutación**, deliberadamente
**sin reintento** ante `AS_BUSY` transitorio (D-07.1). Si falla una sola
vez, la excepción se descarta en silencio
(`except KicadMcpError: reloaded = False`) y **todo** el paso de
seguridad que corrige que "Freerouting NO respeta el plano GND como
zona de exclusión" (D-19.1) se salta — sin `POST_ROUTE_PERSIST_FAILED`,
sin ningún error, `route_board` devuelve un payload de éxito normal con
`refill: true` solicitado pero silenciosamente no honrado.

**Reproducible en 2 sesiones independientes, no un fluke:** el audit log
de `/tmp/gui-test-project` conserva la llamada `route_board` original de
**sesión 31c** (`2026-07-29T11:13:58`) mostrando el mismo patrón exacto:
`"reloaded": false, "zones_refilladas": 0`. Sesión 31c ejecutó su propio
"Refill final" explícito pocos minutos después sin cruzar estos campos
contra la promesa de `refill=true` — el hallazgo nunca se documentó
porque el paso ya prescripto en el flujo canónico (D-23.2) lo
enmascaraba. En sesión 32, esto dejó 259 violaciones DRC reales (236
`clearance` + 23 `hole_clearance`, 100% contra la zona GND) sin resolver
hasta recuperación manual (`reload_board_from_disk()` + `fill_zones()`
explícitos).

**Por qué es P0 y no sólo P2:** rompe la garantía D-23.2/ADR-0012
("disco == memoria == err_post reportado") — el caso exacto que ese
contrato existe para prevenir — sin ninguna señal de error. Cualquier
uso de `route_board(refill=true)` que confíe en esa promesa sin un paso
de refill explícito adicional recibiría un board con clearance real
contra el plano GND sin saberlo.

**Recomendación de fix original** (sesión intermedia, patrón 31b, antes de
sesión 33): (a) desacoplar el refill+persistencia en disco de
`reload_board_from_disk` — son operaciones lógicamente independientes
(una sincroniza el editor vivo, la otra corrige y persiste el archivo);
(b) si se mantiene la dependencia, surfacear un código de error
explícito (ej. `POST_ROUTE_REFILL_SKIPPED`) en vez de éxito silencioso;
(c) evaluar si esta mutación en particular (re-sincronizar estado, no
aplicar un cambio de diseño) amerita excepción documentada al criterio
general de D-07.1 de no reintentar mutaciones.

**Cierre (sesión 32b):** la opción (a) resultó ser PELIGROSA, no sólo
descartable por preferencia — investigación previa al fix (Bloque 0)
encontró que si la recarga falló, el board vivo todavía refleja el
estado **pre-ruteo** (el `save_board` implícito bajó live→disco antes de
que Freerouting escribiera); refillear y guardar ese vivo desactualizado
pisaría el ruteo recién persistido en disco. Se aplicó la opción (b): la
excepción de `reload_board_from_disk` ya no se descarta
(`src/kicad_mcp/tools/pcb.py`, bloque de recarga automática post-route),
y cuando el refill prometido (`refill=true`, `zones_existentes > 0`) no
corre por esa razón concreta, `route_board` levanta
`POST_ROUTE_REFILL_SKIPPED` (adición pura al `StrEnum`, F1/F3 intacta) en
vez de completar en silencio. El raise se pospone hasta después del DRC
post-route + snapshot + `store.mark_live_stale` (no en el guard), para no
abrir una ventana donde un `fill_zones()` posterior pisara el ruteo. La
opción (c) NO se tomó — D-07.1 (mutación sin reintento) queda intacta,
`reload_board_from_disk` se sigue llamando una sola vez.

**H2 refutada (alcance del fix):** el prompt de sesión 32b hipotetizaba
que `fill_zones()`/`add_zone(fill=true)` podían compartir el mismo bug
(cobertura simétrica D2). Inspección del código lo refutó: ninguna de las
dos llama `reload_board_from_disk` — no tienen este camino silencioso, su
único modo de falla (`save_board()`) ya levanta `POST_ZONE_PERSIST_FAILED`
desde sesión 27. El fix quedó acotado a `route_board`.

**Ver:** `docs/adr/0012-route-board-persist-contract.md`
§"Extensión F-V2 (sesión 32b)", `docs/DECISIONES.md` D-32b.1/D-32b.2,
`docs/historico/sesiones/32b-reporte.md`,
`tests/test_pcb_session32b_refill_silencioso_canary.py` (canario
permanente), y `validation-suite/level-b/anavi-macro-pad-12/validation-report.md`
§Fricciones para el hallazgo original.

---

## F-V1-02 — `route_board` falla enteramente con refs de footprint duplicados/sin anotar — ✅ CERRADO sesión 31b

**Origen:** sesión 31, primera Validation Suite (Nivel A, ANAVI Dev Mic).
El diseño del autor trae 4 mounting holes con el reference designator
literal `REF**` compartido (footprints sólo-mecánicos, sin símbolo de
esquemático — nunca fueron anotados; patrón real y no infrecuente en
proyectos KiCad externos).

- **Síntoma 1 (ya conocido, P2 histórico — ver abajo, ahora resuelto):**
  `move_footprint(ref="REF**", ...)` resolvía por `fp.ref == ref` (primer
  match) — sólo podía mover UNA de las 4 instancias.
- **Síntoma 2 (root cause aislado con experimento controlado en sesión
  31):** `pcbnew.ExportSpecctraDSN()` — invocada por `_run_export_dsn`,
  paso 1 de `route_board` — **devuelve `ok=False, size=0` cuando el
  board tiene refs de footprint duplicados**, sin importar la posición
  de esos footprints. Confirmado quitando 3 de las 4 instancias `REF**`
  en una copia de prueba: la exportación pasó de fallar a `ok=True,
  size=2.4MB`. Bloqueaba `route_board` **por completo**.
- **Decisión de diseño (sesión 31b, investigación previa al fix):** el
  fix obvio (`delete_footprint(ref, kiid)` general) se descartó — ADR-0010
  dice explícitamente que borrar footprints sigue detrás de Gate G2 (que
  no existe en código), y esa asimetría con `delete_track`/`delete_via`
  es **deliberada**, no un vacío. Acotar el trigger a "ref duplicado" NO
  cambia el argumento de ADR-0010: un footprint con ref duplicado es
  igual de caro de reinstanciar que uno con ref único. Además, en el
  caso real de ANAVI Dev Mic, las 4 `REF**` son mounting holes
  **legítimas**, no basura — borrar 3 habría destruido el ground truth
  de 13 footprints que sesión 31 ya midió.
- **Fix real: anotar, no borrar.** Verificado con un spike GUI contra
  KiCad 10.0.4 real (sesión 31b, Paso 0) que `fp.reference_field.text.value`
  usa semántica de escritura en vivo en kipy (`proto_ref=`, sin
  `CopyFrom` — a diferencia de `fp.position`, la trampa de ADR-0008).
  Tool nueva: `set_footprint_ref(ref, new_ref, kiid=None)` — sólo opera
  sobre refs YA duplicados (no puede usarse como delete_footprint
  disfrazado), lista candidatos con `data.candidates` si `kiid` no se
  especifica (nunca resuelve a ciegas, mismo espíritu que la ambigüedad
  de `_delete_copper`). Complementado con un pre-check `DUPLICATE_REFS`
  en `route_board` (falla ANTES del subprocess de exportación DSN, con
  mensaje legible en vez del `KICAD_CLI_FAILED` opaco anterior).
- **Ver ADR-0013** para el contrato completo (incluye el hallazgo
  arquitectónico de la semántica `proto_ref=` de `reference_field`,
  contraparte de ADR-0008).
- **Verificación:** 12 tests unit (`_find_duplicate_refs`, pre-check de
  `route_board`, tool `set_footprint_ref` — ambigüedad, kiid stale, ref
  único rechazado, happy path) + 1 test `integration` contra pcbnew real
  (`tests/fixtures/006_pcb_refs_duplicados/`) que congela el experimento
  controlado de sesión 31 como regresión permanente.
- **Impacto en sesión 31:** H1a (estabilidad del flujo canónico) fue
  refutada honestamente en su momento — la validación Nivel A (ANAVI Dev
  Mic) cerró SIN completar el ruteo. Con este fix, el reintento de
  sesión 31 queda desbloqueado sobre el mismo `working/` ya preparado.
  Ver `validation-suite/level-a/anavi-dev-mic/validation-report.md` y
  `docs/historico/sesiones/31-reporte.md`.

Ningún P0 abierto hoy (F-V1-02 arriba cerrado en sesión 31b). **F-D4-02
cerrado y ratificado con evidencia 5/5**
(2/2 test de regresión sesión 24 + 3/3 corridas de D5, sesión 25 —
`err_post` coincidió exacto con `run_drc()` independiente, mtime cambió
post-save, cero `EXTERNAL_EDIT_DETECTED` espurio, sin ninguna excepción en
las 5 corridas). El cierre generaliza al board vivo en producción real, no
solo al contrato JSON del test controlado — ver
`docs/historico/sesiones/25-reporte.md`. **Alcance de la ratificación
ampliado en sesión 27**: el contrato D-23.2 ya cubre las tres tools
(`route_board`, `fill_zones`, `add_zone(fill=True)`) — ver P2 cerrado
abajo. **Ratificado 25/25 en producción real hasta cierre D7 (sesión 29),
sin divergencias.** Reabrir como P0 solo si una sesión futura lo ratifica
como regresión.

---

## P1 — `delete_tracks_bulk` no respeta D-23.2/ADR-0012 sobre zonas tocadas — ✅ CERRADO sesión 34a-fix-1

**Origen:** observado en sesión 32b (`docs/BACKLOG.md` §Higiene menor,
histórico), no accionado por estar fuera del alcance quirúrgico de esa
sesión. **Confirmado con severidad P1** (no P3/higiene) en la auditoría
sistemática de contratos de escritura de sesión 34a.

`delete_tracks_bulk` (`src/kicad_mcp/tools/pcb.py:2039`) llamaba
`bridge.refill_zones(board)` cuando el borrado tocaba tracks de una zona
de cobre, pero **sin** `enforce_hole_clearance()` ni `save_board()`
posteriores — a diferencia de `route_board`, `fill_zones` y
`add_zone(fill=True)`, que corren las tres juntas (contrato D-23.2/
ADR-0012). Dos consecuencias concretas: (1) el clearance contra holes
podía quedar roto (mismo bug conceptual que F-D3-01, sin su workaround
acá); (2) el refill vivía sólo en memoria — el payload reportaba
`zones_refilled: 1` pero el disco nunca se actualizaba, así que un
`run_drc()` inmediato medía el estado viejo. El propio docstring de
`enforce_hole_clearance` (`ipc.py:2016`) exige llamarlo **siempre**
inmediatamente después de `refill_zones()` — esta tool violaba esa
invariante directamente.

**No fixeado en sesión 34a** (fuera de alcance: la sesión es auditoría
pura, fixes triviales <20 líneas únicamente). Fix agendado como
`34a-fix-1` y cerrado en esa sesión.

**Fix (sesión 34a-fix-1, rama R-A):** cuando el borrado toca ≥1 zona de
cobre, `delete_tracks_bulk` corre `refill_zones` → `enforce_hole_clearance`
→ `save_board`, con fallo de persistencia visible
(`POST_ZONE_PERSIST_FAILED` reusado tal cual de sesión 27, sin código
nuevo) y mtimes registrados post-save (patrón `add_zone`, hallazgo #31
sesión 24). La hipótesis original del BACKLOG (reusar
`_refill_enforce_and_save`, el helper de `route_board`) se descartó por
inspección: el helper está acoplado a `route_board` en su mensaje de
error y en `POST_ROUTE_PERSIST_FAILED`; se implementó inline, paralelo a
`add_zone`/`fill_zones` (sus hermanos semánticos, también inline).

**Evidencia:** 2 tests unit nuevos (orden estricto `refill → enforce →
save`; fallo de `save_board()` visible y auditado) en
`tests/test_pcb_delete_bulk.py`, sin editar los 8 preexistentes; 1 test
GUI nuevo (`tests/test_pcb_session34afix1_delete_bulk_persist_gui.py`,
`integration_gui_slow`, gate del merge), 1/1 verde contra KiCad 10.0.4
real: `zones_refilled == 1`, `run_drc()` independiente sin
`hole_clearance` ni `clearance` contra Zone GND, sin
`EXTERNAL_EDIT_DETECTED` espurio post-save, keepouts en rango esperado.
Suite offline 408 passed, `ruff`/`mypy` limpios. Revisión independiente de
Codex: **APROBAR, 0 hallazgos**. Detalle completo:
`docs/historico/sesiones/34a-fix-1-reporte.md`,
`docs/analisis/auditoria-contratos-bridge.md` §3 (ficha
`delete_tracks_bulk`) y §5.3.

---

## P2 — Generalización D-23.2 a fill_zones y add_zone(fill=True) [CERRADO sesión 27]

- **Estado:** cerrado 2026-07-24, mergeado a master.
- **Evidencia:** test de regresión GUI 2/2 verde contra KiCad 10.0.4
  real (`tests/test_pcb_session27_zone_persist_gui.py`, 69s por
  corrida). ADR-0012 extendido con sección "Extensión de alcance
  (sesión 27)".
- **Cambio:** `POST_ZONE_PERSIST_FAILED` compartido para las dos tools.
  Contrato D-23.2 ahora aplica a tres tools (`route_board`,
  `fill_zones`, `add_zone(fill=True)`).
- **Ratificado en Fase 3** con 3 dogfoodings verdes consecutivos (D5, D6,
  D7); Fase 3 cerrada 2026-07-25.
- **Reporte:** `docs/historico/sesiones/27-reporte.md`.

---

## P1 — bbox de validación no leía Edge.Cuts — ✅ CERRADO sesión 31b

**Origen:** sesión 31, Bloque 2 (colocación sobre ANAVI Dev Mic).
`board_bbox_mm` (`src/kicad_mcp/bridge/ipc.py`) tenía un docstring que
decía *"Preferencia: usar la superficie declarada del board (Edge.Cuts).
Fallback: unión de bounding boxes de todos los footprints"* — pero el
código **nunca leía Edge.Cuts**, iba directo al fallback (margen de
±100mm alrededor del enjambre de posiciones de footprints).

- **Corrección de sesión 31b (investigación previa al fix):**
  `board_bbox_mm` **no tiene ningún consumidor en `src/`** — el bug real
  que sesión 31 pisó vivía en una copia inline **independiente** del
  mismo cálculo dentro de `read_board_context` (el método que
  `move_footprint`/`add_track`/`add_via` realmente usan vía
  `ctx.bbox`). La entrada original de este ítem nombraba la función
  equivocada por la misma razón estructural que causó el bug: dos
  copias divergentes de la misma lógica.
- **Cuándo importaba:** si todos los footprints están agrupados lejos
  del contorno real (ej. todos en `(0,0)`, la convención de estado
  inicial de `working/` en la Validation Suite —
  `validation-suite/tools/prepare_working.py`), el bbox calculado
  (`swarm ± 100mm`) podía no cubrir el contorno Edge.Cuts real, y
  `move_footprint`/`add_track` rechazaban con `INVALID_PARAMS` cualquier
  coordenada dentro del board real. Sesión 31 lo confirmó con ANAVI Dev
  Mic: contorno en x∈[109,144], bbox aceptado x∈[-100,100] — sin
  intersección.
- **Fix (sesión 31b):** helper lock-free `_edge_cuts_bbox_nm` extraído
  de `board_outline` (evita re-adquirir `self._lock`, no reentrante —
  `ipc.py:999-1003`), consumido por `board_outline`, `board_bbox_mm` Y
  `read_board_context` vía el helper puro `_bbox_with_margin`. Semántica
  final: **unión** de Edge.Cuts (±10mm) y enjambre de footprints
  (±100mm), no "preferir uno u otro" — estrictamente no regresivo, nunca
  devuelve un rango más chico que el código anterior.
- **Verificación:** 12 tests unit nuevos en `tests/test_ipc.py`
  (incluye un canario de deadlock que reemplaza `self._lock` por un
  wrapper que lanza en re-entrada) + suite offline completa sin
  regresiones.
- **Sin ADR** — implementa comportamiento ya documentado, sin cambiar
  contrato externo (DoD #4, "aclaración de comportamiento").

---

## P1-2 — `kiid` sin sanitizar en los encoders ad hoc — ✅ CERRADO sesión 44, REFUTADO CON EVIDENCIA

**Origen:** decisión #4 de sesión 36, verificado y promovido a entrada propia
en sesión 38 (el resto de esa decisión se cerró en la misma sesión, ver
`P1-1` arriba).

**Ubicación auditada:** `it.kiid` en `_encode_tracks` y `z.kiid` en
`_encode_zones`, ambos en `tools/pcb_encoders.py` y re-exportados desde
`tools/pcb.py`. Ambos vienen de
`str(it.id.value)`/`str(z.id.value)` (`bridge/ipc.py`) — el KIID nativo de
KiCad, no texto arbitrario de archivo.

**Veredicto: refutado, no requiere sanitización.** Dos piezas de evidencia
independientes, la segunda ejecutada porque una garantía documental sola no
alcanza cuando el origen es un archivo editable a mano:

1. **Contrato de kipy (upstream, no de este repo):** `base_types_pb2.pyi`
   (`kipy/proto/common/types/base_types_pb2.pyi:276-290`) declara el tipo
   `KIID` — usado uniformemente para tracks, vías, zonas, footprints y pads,
   no sólo para las dos superficies auditadas — con el comentario textual
   *"The KIID's value in standard UUID format, stored as a string for easy
   portability"*. Un UUID estándar sólo usa `[0-9a-fA-F-]`: nunca un espacio
   ni `|`, los dos delimitadores de las tres gramáticas ad hoc.
2. **Verificación empírica propia (offline, vía `pcbnew`, mismo motor de
   carga que usa el IPC):** se tomó `tests/fixtures/007_pcb_multicapa` en
   `/tmp` (nunca se tocó el fixture commiteado) y se reemplazó el `(uuid
   ...)` de la vía por una cadena maliciosa con espacio, `|` y tab. Al
   cargar con `pcbnew.LoadBoard()`, el uuid inyectado **no sobrevive**: KiCad
   lo descarta al parsear y genera uno nuevo, válido, al azar
   (`cc200f04-593b-4f1c-a25e-c62b244a64f8`). Control: el mismo experimento
   con un uuid bien formado (el original del fixture,
   `5e4b1000-0000-4000-8000-000000000004`) sí se preserva exacto — confirma
   que el comportamiento es rechazo de formato inválido, no reemplazo
   incondicional. Conclusión: ni siquiera un `.kicad_pcb` editado a mano de
   forma adversarial puede lograr que un `kiid` con caracteres estructurales
   llegue al object model en memoria que expone el IPC — el string
   malicioso muere en el parser de KiCad, antes de que `kicad-mcp` lo vea.

Para un ítem creado por `kicad-mcp` (`add_via`, `add_track`, `add_zone`) el
argumento es aún más directo: el KIID lo genera KiCad internamente
(`KIID()` por defecto), nunca se deriva de texto de archivo.

**Por qué no aplicaba un fix mecánico (razonamiento original, preservado):**
`kiid` es un identificador de round-trip — el agente lo recibe de
`get_tracks`/`get_zones` y lo devuelve tal cual a `delete_track(id=...)`,
`get_copper_by_kiid`, etc. `_sanitize`/`_sanitize_space_delimited` (truncan a
40 chars, reemplazan caracteres) lo habrían mutilado, rompiendo esa
resolución sin necesidad — la evidencia de arriba confirma que nunca hacía
falta.

**Sin cambio de código.** DT1 Slice 1 (sesión 41) trasladó `kiid` mecánicamente
sin sanitizarlo; esta sesión confirma que esa decisión era correcta y cierra
el candidato. Detalle completo del experimento en
`docs/historico/sesiones/44-reporte.md`.

---

## DT1 — Partición de `tools/pcb.py` — ✅ CERRADA sesión 48 (estado actual), reapertura condicional

La caracterización de sesión 40 (`docs/historico/analisis/40-dt1-caracterizacion.md`)
autorizó un primer slice mecánico y reversible. **DT1 Slice 1 — encoders ad
hoc: CERRADA en sesión 41**, mediante PR #13 y merge
`8d3696b890b4719ef19a96db26735b25da0214b5`. El cluster vive en el nuevo
módulo `src/kicad_mcp/tools/pcb_encoders.py`; `tools/pcb.py` conserva siete
re-exports explícitos. Ver `docs/historico/sesiones/41-reporte.md`.

**Siguiente paso:** recaracterizar `tools/pcb.py` después del Slice 1 y
seleccionar el segundo cluster mediante cohesión, dependencias, consumidores,
monkeypatches, ciclos, re-exports, cobertura y reversibilidad. No seleccionar
únicamente por LOC. La sesión concreta requiere decisión humana.

**Caracterización DT1 Slice 2 (S47 v6 + extensión H11) — CERRADA,
`NO_GO_POR_PRESUPUESTO`, `ALCANCE_SUPERVIVIENTES_21`:** aplicando gates
S1-S8 (AND) / R1-R14 (OR) (contrato `S47-DT1-SLICE2-CARACTERIZACION_v6.md`)
a los 12 candidatos originales y, tras `EVIDENCIA_INSUFICIENTE`, a los 9
pendientes (contrato `S47-H11-AMPLIACION-13-21_v1.md`), el universo completo
de 21 símbolos supervivientes de `register()` en `tools/pcb.py` resultó
**21/21 `NO_APTO`** bajo el diseño de extracción mínimo evaluado (mover +
wrapper delgado). Patrón dominante: los símbolos pequeños fallan S7 (tamaño
insuficiente, <80 LOC); los pocos con tamaño suficiente (`add_via`,
`get_tracks`, `set_footprint_ref`) fallan S1/S8 por fan-in alto hacia
helpers compartidos (`_delete_copper`/`_resolve_board`/`_via_params`).
Revisado independientemente (Codex, `APROBAR_CON_CAMBIOS` → 4 hallazgos
documentales sin impacto en veredicto, reconciliados) y aprobado por la
Autoridad (`APROBAR`, 2026-08-08). Unidad final `S47-EXT-13-21-CORREGIDO`,
manifiesto
`d564029b1eea5e6bd3da648cbdb615c3b6cec6f5195fdbf73ea12d2261f65074`, en
custodia histórica versionada
(`docs/historico/piloto-multiagente/S47-S48/archivos_temporales_contrato/custodia/S47-EXT-13-21-CORREGIDO/`).
`NO_GO_POR_PRESUPUESTO` **no** autoriza S48 ni ningún paso
de implementación (contrato §1/§8.6); tampoco refuta los 8 clusters
excluidos institucionalmente, que nunca se evaluaron.

**Consecuencia para el siguiente paso arriba:** el universo de símbolos
individuales de `tools/pcb.py` evaluable bajo extracción mínima
(mover + wrapper delgado) está agotado — no queda ningún candidato "por LOC"
ni por cohesión de símbolo único pendiente de caracterizar con este método.
Retomar DT1 Slice 2 requiere una unidad de extracción distinta (cluster
cohesivo de varias funciones relacionadas, no un símbolo aislado) o un
diseño de extracción distinto al evaluado. Decisión de diseño, exclusivamente
humana.

**Recaracterización sesión 42 (docs-only) — cluster propuesto:**
`docs/historico/analisis/42-dt1-slice2-caracterizacion.md` cambió la unidad de
análisis de "símbolo aislado" a "cluster cohesivo", tal como pedía el
párrafo anterior. Identificó por AST un subconjunto de **13 funciones de
geometría pura / 252 LOC** (`_dist_point_segment` … `_find_track_pad_collision`,
`pcb.py:253-437` + `pcb.py:760-848`) cuyas únicas dependencias externas son
`math` y tipos de anotación — cero aristas hacia `bridge`, hacia el trío
`_audit_error`/`_resolve_board`/`_similars`, ni hacia la taxonomía de
errores. Excluyó deliberadamente 3 funciones adyacentes
(`_polygon_is_simple`, `_segments_intersect`, `_point_in_polygon`) por
solapamiento con clusters institucionalmente excluidos (F-DT.1, familia de
zonas y stitching). Cumple los gates S1/S2/S3/S5/S6/S7/S8 reconstruidos;
declaró un único punto débil real (S4 — ninguna de las 13 funciones estaba
nombrada en `tests/`) con mitigación propuesta (tests unitarios directos).
También caracterizó y descartó, con motivo, el trío de helpers compartidos
(fan-in demasiado alto para extraer solo, LOC insuficiente para extraer
agrupado — el bucket genérico que ADR-0014 ya rechazó) y los 8 clusters
institucionales (~1060 LOC, no refutados, arrastran ADR-0012/D-23.2).

**DT1 Slice 2 — geometría pura: ✅ CERRADA en sesión 42**, misma sesión que
la recaracterización (Autoridad aprobó el cluster propuesto sin cambios).
Las 13 funciones viven ahora en `src/kicad_mcp/tools/pcb_geometry.py`;
`tools/pcb.py` conserva trece re-exports explícitos con alias redundante
(mismo patrón que el Slice 1). Equivalencia AST verificada función por
función contra el commit base (`11f4918`) — cero cambio de comportamiento.
Mitigación del riesgo S4 aplicada: `tests/test_pcb_geometry_unit.py` cubre
las 13 funciones con casos directos (32 tests). Suite offline completa
verde, `ruff`/`mypy` limpios. Ver `docs/historico/sesiones/42-reporte.md`.

**Hallazgo colateral (revisión Codex sobre el slice, no de esta
caracterización): `_copper_on_layer` no reconoce capas internas de una vía
pasante — ✅ CERRADO sesión 43.** `CopperItem.via_layers` sólo guarda
`(capa_inicio, capa_fin)` — para un board multicapa, una vía pasante real
conecta también las capas internas entre esos dos extremos, pero
`_copper_on_layer(via, "In1.Cu")` devolvía `False` aunque
`docs/specs/tool-catalog.md:437` promete "una via pasante cuenta para
cualquier capa de su span". Bug preexistente (AST idéntico desde antes de
sesión 42, no introducido por el slice).

**Decisión de diseño tomada:** poblar el span real desde el bridge, dejar
el filtro puro. `pcb_geometry.py` (geometría pura, sin acoplamiento a
`bridge` desde el Slice 2) no debía ganar ese acoplamiento — así que el
stackup del board se resuelve donde ya vive (`bridge/ipc.py`) y viaja como
dato nuevo en `CopperItem.via_span_layers: tuple[str, ...] | None` (default
`None`). `via_layers` queda intacto (sigue siendo el par de extremos que
el encoder renderiza en la línea `V ... F.Cu-B.Cu`, formato F1). Helper
puro nuevo `_via_span_layer_names` (slice ordenado del stackup habilitado
entre los dos extremos, reusando `_copper_layer_values` ya existente para
`add_keepout_zone`); `_kipy_copper_to_item` y los tres productores
(`list_net_copper`/`list_all_copper`/`get_copper_by_kiid`) lo pueblan **una
vez por llamada, sólo si el resultado contiene al menos una vía**.
`_copper_on_layer` prioriza `via_span_layers` si está disponible y cae al
comportamiento de extremos (`via_layers`) si no — en un board de 2 capas
ambos caminos dan el mismo resultado (selección y encoding idénticos), así
que D3-D7/Validation Suite A-B/goldens no cambian.

**Semántica uniforme en los tres call sites** (`get_tracks`,
`delete_tracks_bulk`, el guardrail #5 de stitching): los tres comparten
`_copper_on_layer`, así que corregirla una vez alcanza para los tres. Decisión
explícita del humano dado que `delete_tracks_bulk(layer=<capa interna>)` pasa
de borrar 0 vías a borrarlas por defecto (`include_vias=True`,
`dry_run=False` son los defaults — no hay red automática, sólo las válvulas
*opt-in* ya existentes).

**Compatibilidad KiCad 9.0-9.0.4 (riesgo no anticipado en la caracterización
original, hallado durante el fix):** `Board.get_enabled_layers()` es
`versionadded 0.5.0` (KiCad 9.0.5+), y F4 declara mínimo compatible 9.0.
`_safe_copper_layer_values` degrada con log estructurado ante cualquier
fallo de esa lectura (no `except Exception: pass` — CLAUDE.md regla 1) en
vez de romper una lectura de `get_tracks`/`delete_tracks_bulk` que hoy
funciona en esas versiones.

**Sin ADR** — mismo criterio que el fix de bbox Edge.Cuts de sesión 31b:
implementa un contrato ya documentado (`tool-catalog.md:437`) sin cambiar
ninguna superficie externa. Auditado por Codex DOS VECES: antes de
implementar (`APROBAR_CON_CAMBIOS`, 3 hallazgos MAJOR sobre el plan
corregidos antes de escribir código: la tesis de "no-op estricto" era
falsa —el fix agrega un request IPC nuevo—, `delete_tracks_bulk` no estaba
protegido por `dry_run`/`include_vias` por defecto como decía el plan
original, y la cobertura de tests propuesta inicialmente era
insuficiente); y de nuevo sobre el CÓDIGO YA IMPLEMENTADO
(`APROBAR_CON_CAMBIOS`, 3 hallazgos reales que el plan no podía haber
anticipado, los tres corregidos): (1) MAJOR — el log de degradación
interpolaba `str(exc)` en un JSON armado a mano en vez de usar
`json.dumps` (ya establecido en `logging_config.py` para casos idénticos:
`log_socket_glob_ambiguous`/`log_ipc_retry`), produciendo JSON inválido
con mensajes de excepción hostiles (comillas/saltos de línea) — corregido
con `log_copper_layer_stackup_unavailable` nuevo, mismo patrón que sus
hermanos; (2) MINOR — el invariante documentado de `via_span_layers`
afirmaba coincidencia posicional con `via_layers`, falsa si
`drill.start_layer > drill.end_layer` (kipy no garantiza el orden) —
corregido a igualdad de conjunto; (3) MINOR — faltaba el canario de "cero
IPC sin vía" para `list_all_copper`, el test `include_vias=False` de
`delete_tracks_bulk` pasaba igual con el bug sin corregir (no
discriminaba), y el test GUI elegía una vía a ciegas asumiendo pasante —
los tres corregidos.

**Verificación:** 26 tests unit nuevos en total (`test_ipc.py` +17: helper
puro + degradación con test de JSON válido ante mensaje hostil + plumbing
de `_kipy_copper_to_item` + canarios de conteo de IPC en los tres
productores; `test_pcb_geometry_unit.py` +5: filtro con/sin span +
invariante extremos como conjunto; `test_pcb_delete_bulk.py` +3, uno
reescrito para ser autocontenido: los tres modos del sitio destructivo),
sin editar ninguno de los tests preexistentes de antes de esta sesión.
Suite offline **468 passed** (443 previos + 26 nuevos de estos tres
archivos + 1 archivo GUI nuevo deseleccionado por marker). Goldens sin
tocar y verdes. `ruff`/`mypy` limpios. Test `integration_gui`
(`tests/test_pcb_session43_multilayer_via_span_gui.py`) **escrito, pendiente
de ejecución humana** — el protocolo GUI de este proyecto no tiene hoy
ningún proyecto de referencia con capas internas habilitadas (mismo
precedente que sesión 32d); hace `skip` explícito con esa razón si el
board abierto tiene menos de 4 capas de cobre.

**Auditoría Codex #3 (sobre-ingeniería, sobre el código ya implementado y
verificado, no sobre el plan) — APROBAR_CON_CAMBIOS, verificado hallazgo por
hallazgo antes de aplicar nada:**
- Aplicado: la rama defensiva de `_via_span_layer_names` para un extremo
  ausente de `copper_values` era inalcanzable en producción (el drill de una
  vía real siempre referencia capas del mismo board que produjo el
  stackup) — eliminada junto a su test dedicado.
- Aplicado: el default `copper_values: Sequence[int] = ()` de
  `_kipy_copper_to_item` no lo usaba ningún llamador productivo (los tres
  productores siempre pasan el valor resuelto) — ahora es obligatorio; el
  test que sólo consagraba el default fue renombrado para pasar `()`
  explícito (esa rama sí es real: resultado sin vías o stackup degradado).
- Aplicado: se recortaron los docstrings más verbosos (`via_span_layers`,
  `_safe_copper_layer_values`, `_via_span_layer_names`,
  `log_copper_layer_stackup_unavailable`, `_copper_on_layer`) al nivel de
  densidad de sus pares existentes en el archivo (`log_socket_glob_ambiguous`/
  `log_ipc_retry`), y se corrigió una afirmación imprecisa en
  `_copper_on_layer` ("board de 2 capas donde nunca se calculó" — en
  realidad los tres productores sí resuelven el stackup en 2 capas cuando
  hay una vía; `None` sólo ocurre por degradación o construcción manual).
- **Rechazado, con razón explícita:** la recomendación principal de fusionar
  `via_layers`/`via_span_layers` en un único campo. Auditoría #1 ya había
  evaluado esta misma distinción como legítima (no redundancia): son datos
  con disponibilidad distinta (`via_layers` siempre viene del drill de la
  vía, sin costo extra; `via_span_layers` requiere una lectura de stackup
  del board que puede degradar) y longitud distinta (2 vs N elementos).
  Fusionarlos exige sobrecargar la semántica del campo único y tocar de
  nuevo el encoder (`pcb_encoders.py:283`, formato F1) — riesgo de churn no
  justificado por ahorrar un campo, en una función que ya pasó dos rondas
  de auditoría previas sobre esta misma superficie.
- **Rechazado:** la mayoría de los tests señalados como "redundantes"
  (`test_via_with_span_still_matches_both_extremes`,
  `test_kipy_copper_to_item_track_never_populates_via_span_layers`, el test
  de interacción `include_vias=False` en el sitio destructivo) verifican
  ramas de dispatch o interacciones con flags preexistentes que no son
  mecánicamente idénticas a otro test ya existente — se mantienen.
- Soporte de vías ciegas/enterradas en `_via_span_layer_names`, la
  degradación KiCad 9.0-9.0.4, y el test `integration_gui` diferido: los
  tres marcados **JUSTIFICADO** por la propia auditoría (frontera IPC real
  con boards externos, riesgo de compat confirmado por versión de API, y
  precedente de sesión 32d respectivamente) — sin cambios.

Tras estos recortes: suite offline **467 passed** (-1 test eliminado, sin
reemplazo, por ser el único que cubría la rama defensiva quitada). Goldens
sin tocar y verdes. `ruff`/`mypy` limpios.

**Fixture `007_pcb_multicapa` preparado — corrección de una premisa falsa.**
Esta misma entrada afirmaba que "el protocolo GUI de este proyecto no tiene
hoy ningún proyecto de referencia con capas internas habilitadas". **Es
falso:** `tests/fixtures/004_real/video.kicad_pcb` —el proyecto de
referencia que el protocolo GUI ya usa— es de 4 capas de cobre con 808 vías
pasantes; `validation-suite/level-c/hackrf-one/` también. El bloqueo real
era otro: `get_tracks` no trunca (`src/kicad_mcp/tools/pcb.py:1551-1559`,
`CONTEXT_BUDGET_IMPOSSIBLE`), así que contra un board con 808 vías el test
fallaría con error en vez de saltarse. Se creó
`tests/fixtures/007_pcb_multicapa/` (PCB sintética mínima escrita a mano:
4 capas, 1 vía pasante F.Cu-B.Cu, 2 segmentos — 128 líneas, 4KB, contra los
159822/5,5MB de `004_real`), validada con `kicad-cli pcb drc` (0 errores,
0 unconnected items) y cargada con el módulo `pcbnew` de KiCad 10
(`GetCopperLayerCount()==4`, capas y vía correctas). El test
(`tests/test_pcb_session43_multilayer_via_span_gui.py`) ganó un preflight
(`_preflight_same_board_open`, mismo patrón que
`test_pcb_session27_zone_persist_gui.py`) para hacer `skip` accionable si el
board abierto no coincide con `KICAD_MCP_PROJECT`, en vez de fallar
confuso contra el board equivocado. Protocolo documentado en
`docs/guias/pruebas-gui.md` §Fixture `007_pcb_multicapa`. **Ejecutado
(2026-09-05) contra KiCad real con el fixture abierto: 1 passed** — el fix
de `_copper_on_layer` de sesión 43 queda verificado end-to-end, no sólo en
unit tests.

**2ª auditoría Codex sobre el test ya ejecutado — hallazgo MAJOR real,
corregido.** El test original sólo aserteaba *inclusión* de la vía al
filtrar por la capa interna, nunca *exclusión* de cobre de otra capa —
verificado con evidencia propia que el filtro de `get_tracks`
(`src/kicad_mcp/tools/pcb.py:1546`/`:1643`) es una comprehension simple
sobre `_copper_on_layer`; una regresión que la rompiera (p. ej. devolver
todo sin filtrar) habría pasado el test igual. Se agregó la aserción
negativa (segmento F.Cu ausente de `get_tracks(layer="In1.Cu")`) y se
convirtieron los `skip` post-preflight en `fail` (son invariantes del
fixture dedicado, no casos de "board genérico"). Re-ejecutado: **1
passed**. Detalle completo en `docs/historico/sesiones/43-reporte.md`.

**Estado de DT1 tras Slice 2:** ambos slices mecánicos identificados hasta
ahora (encoders, geometría) están cerrados. Lo que resta en `tools/pcb.py`
es el trío de helpers compartidos (no extraíble solo por LOC insuficiente,
ver arriba) y los 8 clusters institucionales de zonas/stitching (excluidos
por F-DT.1, arrastran ADR-0012/D-23.2). Retomar DT1 más allá de este punto
requiere decisión humana explícita sobre si levantar la exclusión de
F-DT.1 o cerrar DT1 con el estado actual.

**Decisión (sesión 48): DT1 CERRADA con el estado actual (Slice 1 + Slice
2, ~500 LOC extraídas de forma mecánica y reversible). No se levanta
F-DT.1.**

Motivo: los 8 clusters institucionales que F-DT.1 protege cargan
directamente el contrato ADR-0012/D-23.2 (persistencia disco==memoria==
`err_post` de `route_board`/`fill_zones`/`add_zone`), y `route_board` en
particular ya tiene veto vigente desde sesión 40 (I-4) por fragilidad de
mocks (4 tests parchean `run_drc`/`run_autoroute` como atributos del
módulo — moverlo los rompe en silencio, verde falso). Además, ahora mismo
hay un P0 abierto y no resuelto en exactamente esa superficie
(`F-V3-ZONE-FILL-CRASH`, ver P0 arriba — causa raíz aún no encontrada).
Refactorizar código bajo investigación activa de un crash reproducible en
el contrato de persistencia más crítico del proyecto viola el mismo
criterio de bajo-riesgo/reversibilidad que ya limitó los slices ejecutados
a geometría pura y encoders sin acoplamiento a `bridge`. `docs/ROADMAP.md` (hoja de ruta v5)
tampoco habilita preparación de release (y con ella, limpieza estructural)
hasta cerrar las 3 validaciones de la Validation Suite — abrir este frente
ahora está mal secuenciado.

**Condición de reapertura explícita:** revisar F-DT.1 sólo después de que
`F-V3-ZONE-FILL-CRASH` (P0) tenga causa raíz y esté cerrado. Aun entonces,
tratar el levantamiento de F-DT.1 como decisión de ADR explícita —no como
slice mecánico— dado el acoplamiento a D-23.2.

---

## DT2 — Boilerplate transversal ×19 sin decorador — ✅ CERRADO sesión 39

**Origen:** `docs/historico/analisis/auditoria-tecnica-integral-2026-08.md` (fila DT2
de la tabla de deuda técnica en `:383`, plan de acción M1 en `:440`; el doc
en sí no está trackeado en el repo — esta entrada es la primera referencia
a DT2 en `BACKLOG.md`). Prerrequisito declarado de `DT1` (sesión 40,
partición de `tools/pcb.py`): sin un lugar único para el preámbulo
transversal, DT1 fijaría la deuda en más archivos en vez de reducirla.

**Conteo real (P3 de la sesión):** 19 tools MCP mutantes registradas, **17**
sitios de preámbulo (`_delete_copper` sirve a `delete_track`+`delete_via`,
`_set_property_core` a `set_value`+`set_footprint`). Anatomía real: **tres
familias estructurales**, no una uniforme (H1 del prompt, parcialmente
refutada) — Familia A (13 tools W-IPC de PCB → 12 sitios, preámbulo casi
literal), Familia B (`route_board`/`reload_board_from_disk`, desviaciones
deliberadas de contrato D-14.3/ADR-0011/ADR-0012), Familia C (3 mutantes
de esquemático, sin guard IPC). El epílogo (timer/G1/audit/snapshot/log)
resultó NO uniforme entre las 19 — fuera de alcance del decorador.

*(Errata post-merge, 2026-08-05: la versión original de esta entrada decía
"16 sitios" / "11 tools" en la Familia A — error aritmético, `delete_tracks_bulk`
es Familia A pero había quedado fuera de la suma. Corregido acá y en
`docs/adr/0014-mutating-tool-decorator.md`; el reporte de sesión
`docs/historico/sesiones/39-reporte.md` preserva el conteo original, sin
tocar, por convención de bitácora.)*

**Decisión:** `@mutating_tool` (`src/kicad_mcp/tools/_mutating.py`) cubre
sólo las guardas de ENTRADA (`_guard_live_stale` + `check_no_external_disk_edit`
+ `_check_base_snap`) de la Familia A. Aplicado a **12 tools de los 17
sitios reales** (`move_footprint`, `set_footprint_ref`, `add_track`,
`add_via`, `save_board`, `delete_track`, `delete_via`,
`draw_board_outline`, `add_zone`, `add_keepout_zone`, `fill_zones`,
`delete_zone`).
**Excluidas con justificación** (ver `docs/adr/0014-mutating-tool-decorator.md`):
`delete_tracks_bulk` (preámbulo post early-return de `dry_run` — hoistearlo
cambiaría comportamiento observable), Familia B completa (contrato
deliberado), Familia C completa (estructuralmente distinta, candidata a
decorador hermano en sesión futura).

- **Reducción medida:** `tools/pcb.py` 3507 → 3419 líneas (-88, -2.5%).
  4 helpers movidos a `_mutating.py` (~49 líneas relocadas, no borradas).
  12 tools con preámbulo colapsado a 1 línea de decorador cada una (10
  con reducción neta de -4/-5 líneas; `delete_track`/`delete_via`
  netean +1 cada uno porque su guard vivía una sola vez en el núcleo
  compartido `_delete_copper`, que además ganó un párrafo de docstring
  explicando por qué `base_snap_check=False`).
- **Verificación:** suite offline **392 → 406 passed** (392 baseline
  intacto sin modificar un solo test existente + 14 tests nuevos de
  `tests/test_mutating_tool.py`, aislados con spies + 2 canarios de
  registro contra `tools/pcb.py` real). `ruff check`/`ruff format
  --check`/`mypy src/` limpios.
- **Sin cambio observable:** mismos códigos de error, misma taxonomía F3,
  mismas firmas de tool (FastMCP ve la firma original vía
  `functools.wraps`/`__wrapped__`).
- Ver `docs/historico/sesiones/39-reporte.md` para el detalle completo y
  la propuesta de sesión 40 (DT1).

---

## P3 — `get_world_context(kind="sch")` falla con `#PWR*`/`#FLG*` (R13) — ✅ CERRADO sesión 51

Set-difference asimétrico entre posiciones (todo símbolo) y netlist
(kicad-cli excluye pseudo-símbolos `#`-prefijados). Dispara
`KICAD_CLI_FAILED` en **cualquier** esquemático con símbolos de
alimentación/power-flag — no es un caso raro.

- **Origen:** D-19e.2, confirmado de nuevo como F-D4-01 en sesión 22.
- **Cierre (sesión 51):** reproducido con `kicad-cli` real (001_basico + `power:GND`
  `#PWR01` → `posición sin netlist: #PWR01`). Fix en `bridge/state_builder.py::_rebuild`:
  se descartan de las posiciones los refs `#`-prefijados antes de indexar/cruzar con el
  netlist (cubre también `#PWR?` repetidos). Un ref real sin netlist sigue siendo error.
  Tests: 2 unit + 1 `integration` en `tests/test_state_builder.py`.
- **Pendiente de verificación (cierre sesión 51):** `-m integration` no se re-ejecutó
  al cierre (KiCad cerrado); lo mismo aplica al fix de F-03. Correrlo antes de mergear.
  Auditoría de Codex sobre los commits de sesión 51: sin hallazgos (ver `51-reporte.md`).

---

## P3 → CERRADO (sesión 29 D7) — F-D5-01: isla GND sin vía al plano (incidente aislado)

En D5 (sesión 25), tras la primera corrida de `route_board`, dos caps
adyacentes (C2/C3, ambos GND) quedaron unidos entre sí por un track pero sin
vía propia al plano B.Cu — a diferencia de otros caps de la misma columna
(C4/C6), que sí recibieron vía del autorouter. 1 error DRC
(`unconnected_items`), diagnosticado con `get_tracks`+`get_footprint_neighbors`
(visibilidad completa) y resuelto con un `add_via` puntual, sin re-ruteo.

**No es señal V3** (no es clearance/hole_clearance/mismatch/persist_failed
contra la zona GND) — es un dato de comportamiento de Freerouting: el motor
puede conectar pads dentro de un net entre sí sin garantizar conectividad
global de esa isla al plano fillado.

- **Estado:** cerrado como observación puntual de D5, no patrón
  sistemático.
- **Evidencia:** trigger de promoción a P2 investigación era "2
  dogfoodings independientes reproducen el patrón". Resultado final:
  D5=1, D6=0, D7=0 → 1/3, no cumplido.
- **Sin trigger de reapertura** salvo que reaparezca en futuros
  dogfoodings.
- **Origen:** F-D5-01, sesión 25. Ver `docs/historico/sesiones/25-reporte.md`
  y `docs/historico/sesiones/29-reporte.md` §Fricciones.
