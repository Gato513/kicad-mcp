# Spike kicad-skip — informe de sesión 05 T6

**Contexto:** evaluar si `kicad-skip` (0.2.5) puede sustentar `add_symbol`
en la sesión 06. Todo el trabajo vive en `scratchpad/` con `.gitignore`
(dependencia NO agregada a `pyproject.toml`, F5). Fuente: copias del
fixture `004_real` en `scratchpad/004_copy/` — el fixture original no se
mutó (regla 7 de CLAUDE.md).

## Hallazgos

### 1. Parse fidelity del `.kicad_sch` raíz + 7 hojas jerárquicas

`Schematic(str(video.kicad_sch))` levanta el root sin errores. Se pueden
enumerar las 7 hojas hijas leyendo sus `sh.property` (`Sheetname`,
`Sheetfile`). Cada archivo hijo también se parsea sin errores:

```
root sch: video.kicad_sch
  #symbol entries en root: 10  (P power×4, # hidden×5, J1)
  hojas hijas: 7
    muxdata      -> muxdata.kicad_sch    (8 symbols)
    modul        -> modul.kicad_sch      (66 symbols)
    pal-ntsc.sch -> pal-ntsc.kicad_sch   (59 symbols)
    graphic      -> graphic.kicad_sch    (59 symbols)
    RAMS         -> rams.kicad_sch       (24 symbols)
    buspci.sch   -> bus_pci.kicad_sch    (119 symbols)
    ESVIDEO-RVB  -> esvideo.kicad_sch    (50 symbols)
total_symbols (root + hojas): 395
```

Notas:
- `sh.Sheetname` / `sh.Sheetfile` como atributos directos devuelven `None`
  — hay que ir por `sh.property` (PropertyString con `_name` / `value`).
  Diferencia de API frente a lo que uno espera de "el shortcut mágico"
  documentado en el README de kicad-skip; el spike lo confirma.
- Cada hoja hija se abre como un `Schematic` independiente. La API NO
  materializa la jerarquía completa; hay que recorrer sheets uno a uno.
  Coincide con el modelo mental de KiCad (una hoja es un archivo).
- Símbolos "root" (los 10 del `video.kicad_sch`) son power flags y J1,
  no la lógica útil — la lógica vive en las hojas hijas, que es exactamente
  lo que el MVP necesita para operar sobre una hoja concreta.

### 2. Round-trip de escritura sobre `rams.kicad_sch` (24 → 25 symbols)

Prueba: clonar el primer símbolo (U13), moverlo 10 mm en X, renombrarlo
a `U13_SPIKE`, escribir a disco, re-parsear.

```
symbols originales: 24
template ref: U13
clone.at movido: [307.34, 194.31, 0] -> [317.34, 194.31, 0]
clone.Reference = U13_SPIKE
symbols tras write+reload: 25
delta esperado +1, observado: 1
contiene U13_SPIKE: True
archivo generado: scratchpad/rams_added.kicad_sch
```

Round-trip: la re-lectura del archivo escrito confirma el conteo y la ref
nuevos. `clone()` crea un nuevo UUID automáticamente. Falta validar en
GUI que KiCad 10.0.4 abre el archivo sin quejas — dejo el archivo
generado en `scratchpad/rams_added.kicad_sch` para inspección humana.

## Recomendación preliminar sobre `add_symbol` (sesión 06)

**kicad-skip: sí, condicional a la validación GUI.**

Argumentos a favor:
- Parseo fiel de un proyecto jerárquico real (7 hojas, 395 símbolos).
- Escritura + re-parseo idempotente sobre una hoja modificada.
- API simple: `clone()` + `at.value = [...]` + `Reference.value = ...`
  cubren el 80 % de lo que `add_symbol` necesita.
- Complementa a `kipy`, que aún no expone escritura de esquemáticos
  (kipy 0.5 se enfoca en PCB; para SCH sólo hay lectura de simulación).

Argumentos en contra / atenciones:
- `add_symbol` real necesita más que "clone + mover": pick de la librería,
  resolución del footprint, pines conectados a una net. El spike no
  cubre eso; los siguientes pasos serían "cargar un símbolo de una
  librería externa" y "cablearlo a un net existente". Ninguna es trivial.
- La operación es **write-through** al `.kicad_sch` de disco, no a través
  del socket IPC — implica: `add_symbol` no puede coexistir con KiCad
  abierto sobre el mismo archivo sin condiciones de carrera; hay que
  cerrar/reabrir en GUI o mostrar un aviso.
- No parece integrarse con el snapshot store de la sesión 05: el mtime
  del sch cambia inmediatamente y `EXTERNAL_EDIT_DETECTED` se dispararía
  contra el propio agente. Hay que decidir si `add_symbol` genera un
  snapshot vivo similar al T5 (leyendo con kicad-skip la salida) o si
  se registra como "operación fuera de banda" que fuerza re-sync.
- 0.2.5 es una versión joven (0.x). Semver no garantiza estabilidad — si
  la aprobamos, F5 dice que la dependencia se agrega con justificación de
  una línea y sujeta a versión pinneada.

**Siguiente acción del humano** para cerrar el gate del spike:

1. Abrir `scratchpad/rams_added.kicad_sch` en KiCad 10.0.4.
2. Ejecutar ERC. Reportar violaciones esperadas (duplicado U13_SPIKE) y
   verificar que no hay violaciones de "archivo corrupto".
3. Reabrir `scratchpad/004_copy/video.kicad_sch` (la copia jerárquica) y
   confirmar que la hoja `rams` sigue navegable con el símbolo nuevo.

Si esos tres pasos son verdes, la sesión 06 puede empezar con
`add_symbol` sobre una librería fija y una hoja específica del proyecto.

## Insuficiencias explícitas de este spike

- No probé pick de símbolos desde librerías externas — sólo `clone()`.
- No probé conectar un pin a una net existente.
- No probé la interacción con el board (`.kicad_pcb`) — `add_symbol` en
  el sch no debería tocar el pcb hasta que el humano sincronice.
- No probé la interacción con el Snapshot Store del MVP; el flujo
  quedaría bloqueado por `EXTERNAL_EDIT_DETECTED` tal cual está hoy.
