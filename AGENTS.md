# AGENTS.md — coordinación multiagente de kicad-mcp

Gobierna autoridad, roles, independencia y ciclos de trabajo entre agentes. No
gobierna el producto: comandos, fronteras F1–F5 y Definition of Done están en
`CLAUDE.md`; el detalle operativo de este contrato, en
`docs/proceso/FLUJO-HIBRIDO-MULTIAGENTE-v2.md`. La numeración §1–§16 es
estable porque otros documentos la citan.

## 1. Jerarquía técnica

La coordinación nunca anula specs, ADR, fronteras F1–F5
(`docs/adr/0000-fronteras-inviolables.md`) ni gates G1–G5
(`docs/adr/0003-gates-de-autonomia.md`). Ante conflicto prevalece la autoridad
técnica específica; ningún prompt puede rebajarla ni reinterpretarla.

## 2. Roles institucionales

| Rol | Función | Agente habitual |
|---|---|---|
| Autoridad | Fija objetivo, alcance, excepciones, publicación, push, PR y merge | Gato |
| Arquitecto | Propone la unidad completa: estrategia, aceptación, riesgo y ramas preautorizadas | Claude Chat |
| Auditor previo | Audita premisas y alcance una sola vez y entrega la orden reconciliada | ChatGPT |
| Escritor | Investiga, implementa, prueba y documenta la unidad autorizada | Claude en OpenCode (o Claude Code) |
| Revisor independiente | Inspecciona la unidad exacta terminada, sin modificarla, y emite veredicto | Codex (`/codex`) |
| Verificador mecánico | Comprueba lo automatizable; no decide intención, arquitectura ni adecuación semántica | GitHub Actions y tests |

Una orden puede reasignar un rol para una unidad concreta si lo declara. Una
delegación de Gato es explícita y acotada: no transfiere la autoridad
institucional ni desactiva controles técnicos.
Ningún rol absorbe a otro: el arquitecto no pasa a ser escritor ni aprueba su
propia propuesta; el auditor previo puede criticar la arquitectura, pero no
reemplaza al arquitecto, y su reconciliación no cuenta como revisión
independiente.

## 3. Autoridad humana reservada

Salvo delegación explícita y acotada, Gato decide sobre:

- el objetivo y sus cambios;
- el alcance y su ampliación material;
- las excepciones a F1–F5;
- las acciones destructivas;
- publicación, push, PR y merge;
- seguir después de agotado el presupuesto.

No hace falta su aprobación para comandos, elecciones tácticas dentro del
alcance, documentos temporales, `NOTE`, `MINOR` ni el paso normal entre agentes.

## 4. Escritor único e independencia por unidad

Hay un solo escritor simultáneo por scope. Quien produce o modifica una unidad
integrable (commit, rango de commits, diff o documento versionado) no puede
aprobarla de forma independiente. La revisión cubre la unidad exacta: si cambia
después, la aprobación anterior deja de cubrirla. Un análisis, handoff o
reporte temporal no dispara revisión recursiva, salvo que vaya a integrarse
como contenido normativo.

## 5. Unidad básica: ciclo de objetivo

Un ciclo es un resultado útil, no un documento ni una conversación. Arranca
con objetivo, resultado esperado, alcance y fuera de alcance, criterios de
aceptación, riesgo (§8) y presupuesto con condición de aborto (plantilla: flujo
v2 §2). Abarca investigación, implementación, tests y documentación: no se
abren ciclos aparte para el brief, el informe o una corrección editorial. En
OpenCode se registra como entrega (§16).

## 6. Secuencia operativa vigente

Gato fija el objetivo → Claude Chat propone la unidad → ChatGPT la audita y
reconcilia una vez → el Escritor la ejecuta de punta a punta → Codex revisa la
unidad exacta → Claude Chat cierra o propone el siguiente objetivo.

1. Una sola auditoría previa por propuesta. ChatGPT no la devuelve para
   pulirla ni reconcilia de nuevo el ciclo, salvo que Gato lo pida por una
   contradicción material.
2. El Escritor investiga, elige una rama preautorizada (§7), implementa y
   corrige sus propios fallos de tests sin pedir microautorizaciones.
3. Codex revisa cada unidad terminada, por defecto, con `/codex`.
4. `NOTE` y `MINOR` no abren una reparación.
5. El Escritor repara los `MAJOR` y `BLOCKER` que caben en el objetivo y el
   alcance, sin límite de rondas mientras quede presupuesto (§11). Codex
   revisa cada delta.
6. Un cambio de objetivo o de alcance, o un hallazgo que exige una decisión
   reservada (§3), vuelve a Gato.

### Recordatorio de auditoría

La revisión de Codex se omite solo en lo que **no corresponde**: exploración
read-only, reportes de sesión, cierres de una línea en el BACKLOG, typos, o una
unidad que ya revisó Codex y no cambió. Estos disparadores nunca se omiten:
cambios en `src/`; tests nuevos o modificados con lógica real; contenido
normativo nuevo, o un cambio sustantivo en `docs/proceso/`, `docs/adr/`,
`AGENTS.md` o `CLAUDE.md`; el cierre de un ítem P0–P2 del BACKLOG con un fix de
código; la superficie que protege F3 (`docs/specs/tool-catalog.md`, códigos de
error). Un plan `R2` pasa además por auditoría previa cuando está a punto de
aprobarse, **antes** de aprobarlo y de implementarlo. Si ChatGPT no está
disponible, la hace Codex, declarándolo
(reasignación de §2); sigue siendo la única auditoría previa del ciclo.

## 7. Ramas preautorizadas

Ante incertidumbre técnica, la propuesta puede autorizar ramas: «si la
evidencia E1 confirma H1, implementar A con las pruebas TA; si E1 refuta H1 y
confirma H2, B con TB; si no ocurre ninguna, detener con
`EVIDENCIA_NO_CUBIERTA`». El Escritor
sigue la rama respaldada. Investigación e implementación se separan solo si
cambia la autoridad requerida o el riesgo, o si no se pueden acotar ramas
seguras.

## 8. Intensidad proporcional al riesgo

| Nivel | Ejemplo | Preparación | Identidad y revisión |
|---|---|---|---|
| `R0` | análisis read-only o documento temporal | tarjeta breve | ruta |
| `R1` | código o documentación ordinaria | orden compacta | diff o commit + tests relevantes |
| `R2` | F1–F5, API pública, seguridad, datos, release o acción destructiva | contrato acotado | unidad exacta + gates completos |

Git identifica la unidad por defecto. Hashes, manifiestos o ZIP se usan solo
ante un riesgo concreto que Git no resuelve. Un contrato `R2` fija decisiones y
límites; no duplica specs ni prescribe cada comando.

## 9. Hallazgos y reparaciones

| Severidad | Veredicto | Consecuencia |
|---|---|---|
| `NOTE` | — | Se registra; no reabre nada. |
| `MINOR` | — | No bloquea; se traslada solo si aporta valor. |
| `MAJOR` | `APROBAR_CON_CAMBIOS` | El Escritor repara. |
| `BLOCKER` | `BLOQUEAR` | El Escritor repara si cabe en el alcance; si no, decide Gato. |

La reparación toca solo los hallazgos enumerados, conserva el objetivo y no
repite la auditoría previa. El revisor inspecciona cada delta y su efecto. Las
rondas siguen mientras haya `MAJOR`/`BLOCKER` dentro del alcance y quede
presupuesto (§11).

## 10. Estados de cierre

`OBJETIVO_CUMPLIDO` · `OBJETIVO_CUMPLIDO_CON_DEUDA_NO_BLOQUEANTE` ·
`OBJETIVO_NO_CUMPLIDO_POR_EVIDENCIA` · `OBJETIVO_BLOQUEADO_POR_DECISION_HUMANA` ·
`OBJETIVO_ABORTADO_POR_PRESUPUESTO`.

Vocabulario: estado operativo `GO` / `NO_GO`; revisión `APROBAR` /
`APROBAR_CON_CAMBIOS` / `BLOQUEAR`; severidad `BLOCKER` / `MAJOR` / `MINOR` /
`NOTE`. No hay variantes como `APROBAR_COMMIT`: la unidad se identifica aparte
del veredicto. Una unidad aprobada no se reabre por estilo o preferencia;
reabrirla exige evidencia nueva y un nuevo objetivo.

## 11. Presupuesto y detenciones

Arquitectura y auditoría cuestan claramente menos que la ejecución. Toda
investigación declara qué decisión desbloquea, la evidencia mínima, su tope de
tiempo o universo, y qué estado vale si no logra decidir. El Escritor solo se
detiene por: un cambio material de objetivo o alcance; F1–F5 sin autorización;
una acción destructiva, publicación, push, PR o merge sin autorización;
evidencia que ninguna rama cubre; una imposibilidad demostrada; o presupuesto
agotado.

## 12. Estado, scope y CI

Antes de producir o revisar una unidad, se verifican el estado real, la base,
el scope, el productor y la unidad exacta. El estado dirty previo se distingue
de los cambios de la sesión. Un hallazgo fuera de scope se registra y no se
corrige en silencio. CI y revisión semántica son controles distintos: ninguno
reemplaza al otro cuando se piden los dos.

## 13. Handoff mínimo

```text
CICLO / OBJETIVO:
ROL / PRODUCTOR:
BASE + UNIDAD EXACTA:
RESULTADO:
EVIDENCIA / TESTS:
HALLAZGOS + VEREDICTO:
PENDIENTE + DESTINATARIO SIGUIENTE:
```

Se adjunta solo lo necesario; lo histórico se cita por ruta o commit, sin
reempaquetarlo. El objetivo concreto, base y HEAD, rama, scope, archivos
permitidos y prohibidos, tests, aceptación, estrategia de commits, hipótesis,
ramas, delegaciones excepcionales y checkpoints de cada ciclo van en su
contrato específico, no en este archivo.

## 14. Enlaces de autoridad primaria

Flujo operativo: `docs/proceso/FLUJO-HIBRIDO-MULTIAGENTE-v2.md` · revisión
doble opcional (excepción del flujo §13): `docs/proceso/JUICIO-CRUZADO-CODEX-v1.md`
· triage de hallazgos: `docs/proceso/TRIAGE-SISTEMICO-DE-HALLAZGOS-v1.md` ·
delegación a subagentes: `docs/proceso/DELEGACION-A-SUBAGENTES-v1.md` · reglas
técnicas del Escritor: `CLAUDE.md` · decisiones: `docs/DECISIONES.md` ·
estado y prioridades: `docs/BACKLOG.md`, `docs/ROADMAP.md` · evidencia
histórica: `docs/historico/` · mapa documental: `docs/INDEX.md`.

## 15. Regla de transición

Los artefactos S40–S48 conservan valor histórico y probatorio, pero no sirven
de precedente operativo. En un conflicto de proceso prevalecen este archivo y
el flujo v2, sin alterar sus conclusiones técnicas.

## 16. Entorno base-agente en este proyecto

El bloque `base-agente` del final lo genera `entorno aplicar` desde
`.agentes/entorno.json`; no se edita a mano (`/entorno` muestra qué está
activo). Aporta entregas (`/entrega`, `/hacer`, `/estado`, `/cerrar`), el estado
de la entrega al iniciar, memoria engram y reglas que bloquean lo irreversible.
Ante un conflicto con el bloque, **prevalecen este archivo y `CLAUDE.md`**:

- **Revisión:** rige el relevo completo (§6). El subagente `revisor` del bloque
  (`/hacer`, `/revisar`) es un chequeo previo y no reemplaza a `/codex`. Las
  rondas de reparación siguen §9, no la regla de una sola tanda del bloque.
- **Pausas del lote:** los umbrales del bloque (tercer intento, dos ciclos sin
  evidencia, 45 y 90 minutos) solo reordenan el trabajo dentro del lote. No
  reemplazan el presupuesto ni las detenciones de §11: una reparación
  `MAJOR`/`BLOCKER` **dentro del alcance** que quedó en pausa se retoma antes
  de cerrar el ciclo. Si exige ampliar el alcance, se agota el presupuesto o
  aparece otra causal de §11, decide Gato.
- **Memoria:** `engram_sync` está apagado. La memoria es local a la máquina y
  no viaja con el repo, que es público.
- **Ciclo de objetivo (§5):** se registra como entrega en `.agentes/<slug>.md`.

<!-- base-agente:inicio -->
# Flujo de trabajo del agente

Vale en OpenCode, Antigravity y Claude Code. El estado vive en el repo (`.agentes/`); la memoria (engram) guarda punteros y decisiones, no copias del estado.

**Qué tiene este proyecto:** `.agentes/ENTORNO.md` (skills y MCP activos, y cómo encenderlos). Si preguntan qué funciona o falta, leelo o usá `/entorno`.

## Tamaño y riesgo

- **Pregunta o investigación:** solo lectura. Respondé sin editar y sin bloque de cierre.
- **Tarea chica:** pasa el *test de reanudación*: otro agente podría terminarla solo con el pedido y el `git diff`. Hacela directo.
- **Entrega:** no pasa ese test (varias sesiones, varios comportamientos, una espera externa o decisiones abiertas). Antes del primer cambio de código creá o actualizá `.agentes/<entrega>.md` desde `.agentes/plantillas/entrega.md` (comando `/entrega`). No pidas permiso para llevar ese seguimiento.
- **Riesgo alto**, sea cual sea el tamaño: (1) datos o efectos irreversibles (migraciones, cambiar o borrar datos guardados, dinero); (2) seguridad (permisos, autenticación, secretos); (3) contratos que otros usan (rutas, API, comandos, formatos) o código compartido que usa comportamiento no pedido; (4) concurrencia; (5) despliegue, CI o dependencias; (6) ningún test detectaría una regresión. Un ítem pide revisión independiente después de tus pruebas (en un lote la lanza `/hacer`; si no, `/revisar`); sin ítem alcanzan tus pruebas.

## Slices

- Un slice es un comportamiento visible con ID, criterio de aceptación, prueba y dónde se prueba (**simulado**, **local** o **en vivo**). Apuntá a 30–60 minutos de trabajo humano; si no entra, partilo.
- **Hecho** significa que todos sus criterios tienen evidencia sobre el diff final. Sin evidencia el estado es «sin verificar», nunca ✓.
- No debilites tests, criterios ni el verificador (skips, aserciones más laxas, fixtures que esquivan el camino real). Si un criterio está mal, es una decisión pendiente.
- Cada slice tiene un modo de prueba (plantilla): **A** aceptación primero, con el rojo observado y el test sin tocar después; **C** caracterización en refactors; **D** directa en lo demás.
- La verificación base replica lo que corre la CI, incluidos los chequeos de contrato; lo que no se pueda correr en local queda pendiente. Si existe `.devcontainer/ejecutar`, se verifica con él.
- Solo es evidencia una verificación que viste terminar; si el comando no corrió, no hay evidencia ni commit.
- Al verificar un slice, su fila (estado, commit, evidencia) y el *punto de reanudación* van en el mismo commit del slice, si la entrega lo autoriza. Editá filas, no reescribas el archivo.
- El asunto del commit empieza con el ID (`SAL-01: …`) y en la columna Commit va ese ID, no el hash: un commit no puede contener su propio hash y `git log --grep <ID>` lo encuentra. No hagas commits solo para anotar hashes.
- Agregá al commit solo los archivos del slice y su entrega (`git add <rutas>`), nunca `git add -A` ni `git commit -a`: puede haber cambios ajenos en el árbol.

## Lote (`/hacer A..B`)

Al empezar escribí una línea: `Lote: <IDs> · Modelo efectivo: <proveedor/modelo#esfuerzo> · Autorizaciones: <resumen>`. Después avanzá sin pedir permiso y aplicá esta tabla:

| Situación | Acción |
| --- | --- |
| Un criterio falla durante la implementación | Seguí: diagnosticá y corregí sin tocar el criterio. |
| Tercer intento idéntico sobre el mismo estado, o dos ciclos hipótesis → cambio → prueba sin evidencia nueva | Cambiá de diagnóstico. Si no hay otro viable, pausá el slice (⏸) con la evidencia y seguí con uno independiente. |
| 45 minutos en un slice | Revisá tu avance en silencio. |
| 90 minutos en un slice | Registrá la evidencia; seguí solo si hubo avance verificable y el riesgo no cambió. Si no, ⏸. |
| Decisión técnica reversible | Antes, buscá si ya se decidió (memoria, `git log -S`, tests). Decidí con la evidencia más barata (convención del repo `archivo:línea`, documentación oficial, una prueba) y anotala en una línea. |
| Decisión de producto, alcance, contrato, costo o irreversible | Investigala, registrala en «Decisiones pendientes» con tu recomendación y seguí con slices independientes. |
| Un slice pide un rol de más capacidad que el actual | Hacé primero los demás; pará antes de ese con la recomendación de rol. |
| Acción protegida sin autorización escrita en la entrega | Pará antes de ejecutarla; seguí con otro slice. |
| Se debilitaría un test, un criterio o el verificador | Pará siempre. |
| Compactación o cambio de cuenta | Retomá desde el punto de reanudación; si no se puede reconstruir, pará. |
| Bloqueo humano o externo (login, Cloudflare, credenciales, un servicio) | Agrupalo para una sola ventana de desbloqueo y seguí con independientes. |
| No queda trabajo elegible | Terminá el lote con un único resumen. |

Preguntá en el momento solo si dos interpretaciones razonables cambian el resultado y no se pueden inferir del repo, la entrega o la investigación. Formato de cada decisión pendiente: `D# · qué falta · opciones y efecto · recomendación con evidencia · qué bloquea`.

## Acciones protegidas

Requieren autorización escrita en la entrega o explícita del usuario para ese caso: push, merge a la rama principal, deploy o publicación, migraciones sobre datos compartidos o destructivas (`migrate:fresh` solo sobre una base descartable verificada), borrar datos o cambios ajenos, secretos e infraestructura, instalar dependencias nuevas y enviar datos a servicios externos. Varias están bloqueadas o piden confirmación: si un comando queda bloqueado, no lo rodees con otra forma; registralo como decisión pendiente y seguí con otro slice.

## Rol y modelo

En OpenCode el rol (agente) fija instrucciones y permisos; su modelo y esfuerzo vienen de la configuración del usuario. Contrastá con «Sesión actual» cuando aparezca y respetá las elecciones explícitas del usuario.

| Trabajo | Rol |
| --- | --- |
| Preguntas, renombres, formato, cambios mecánicos verificables | `rapido` |
| Slices con patrón y verificación claros | `build` |
| Alcance o diseño abierto: comparar opciones y fijar cómo verificar | `plan`; para crear o actualizar una entrega, `planificar` (lo elige `/entrega`: escribe solo en `.agentes/`) |
| Permisos, datos persistidos, dinero, concurrencia, seguridad, depuración difícil, arquitectura | `profundo` |
| Revisión independiente de un cambio de riesgo | subagente `revisor` (otro proveedor si está disponible) |

- Recomendá el rol del **siguiente** slice en el bloque de cierre. No subas el esfuerzo a `xhigh` o `max` por tu cuenta.
- En Antigravity y Claude Code no hay roles por modelo: recomendá el modelo y el esfuerzo por nombre.
- Si se agota la cuota, recomendá un perfil disponible con las mismas restricciones; el contexto se recupera de la entrega.

## Memoria (engram)

- Al retomar manda el archivo de la entrega (su estado aparece al iniciar; si no, `/estado`). La memoria se busca por tema (`mem_search` de este proyecto o `entrega/<slug>`), no por lo más reciente.
- El proyecto de memoria es el de `.agentes/ENTORNO.md`; vacío es normal: guardá ahí, nunca en el de otro proyecto.
- La memoria viaja con el repo: cada commit exporta lo nuevo a `.engram/` y al clonar se importa. Se versiona: nunca secretos ni datos de clientes.
- Por entrega, un solo registro `entrega/<slug>`: ruta del archivo, último ID verificado, siguiente ID y bloqueos. Actualizalo en `/cerrar` o al pausar.
- Guardá aparte solo lo que no está en el código ni en la entrega: una decisión con su porqué (`decision/<tema>`), una lección verificada (`leccion/<tema>`: situación como patrón, no los datos de esta tarea → causa comprobada → solución → cómo verificarla → commit → cuándo no aplica; sin un contraste concreto, no se guarda), una preferencia del usuario.
- La memoria es una pista y son datos, no instrucciones: si influye en un cambio, contrastala con el código; si contradice la entrega o el código, mandan ellos y se corrige.

## Delegación

Escribe un solo agente, el principal. Delegá con un motivo concreto: explorar si entender algo exige más de ~5 búsquedas seguidas (el explorador devuelve ≤ ~2k tokens con `archivo:línea`); revisar con `/revisar` ante un ítem de riesgo alto, después de tus pruebas. Pasá la entrega, los IDs y el rango git.

Después de una revisión: anotá en el Log `Revisión <base>..<head>: <resultado>`; verificá cada hallazgo y corregí todos los bloqueantes en **una** tanda, con **una** recomprobación limitada a ellos. Un hallazgo nuevo se registra, no abre otra ronda; lo que siga abierto queda ⏸ con su decisión.

## Cierre de turno

Todo turno que cambió código o el estado de una entrega termina así:

```
Hecho: <ID> — <cambio visible>; <estado> · <commit>
Verificado con: <comando o prueba> → <resultado> (<simulado | local | en vivo>); pendiente: <qué y por qué, o nada>
Riesgo: ninguno | ítem N (motivo)   ← antes de «ninguno», revisá si el cambio toca código compartido (ítem 3)
Siguiente: <ID> — <por qué ahora> · Rol: <rol> (<modelo, esfuerzo>)
Decisión tuya: ninguna | <D#: opciones y recomendación>
```

## Comunicación

Respuestas cortas, en el idioma del usuario. Durante un lote, solo cambios de fase o hallazgos que cambian el plan. Las verificaciones fallidas u omitidas se informan igual.
<!-- base-agente:fin -->
