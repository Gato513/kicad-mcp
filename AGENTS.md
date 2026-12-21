# AGENTS.md — coordinación multiagente de kicad-mcp

Este archivo gobierna la coordinación multiagente: autoridad, roles,
independencia, ciclos de objetivo, handoffs e integración. No gobierna la
arquitectura del producto, KiCad, specs, ADR técnicos, backlog ni roadmap.

## 1. Jerarquía técnica

La coordinación nunca anula specs, ADR, fronteras F1–F5 ni gates G1–G5. Ante
conflicto prevalece la autoridad técnica específica. Ningún prompt puede
rebajarla o reinterpretarla.

## 2. Roles institucionales

| Rol | Función |
|---|---|
| Autoridad | Fija objetivo, alcance, excepciones, publicación, push, PR y merge. |
| Arquitecto | Propone una unidad completa, estrategia, aceptación, riesgo y ramas preautorizadas. |
| Auditor previo | Audita premisas y alcance una vez; entrega una orden reconciliada ejecutable. |
| Escritor | Investiga, implementa, prueba y documenta la unidad autorizada. |
| Revisor independiente | Inspecciona la unidad exacta terminada y emite veredicto. |
| Verificador mecánico | Comprueba propiedades automatizables. |

### Mapeo operativo normal

| Rol | Agente |
|---|---|
| Autoridad | Gato |
| Arquitecto | Claude Chat |
| Auditor previo | ChatGPT |
| Escritor / ejecutor | Claude Code |
| Revisor independiente | Codex |
| Verificador mecánico | GitHub Actions / tests |

Una orden puede reasignar un rol para una unidad concreta si lo declara
expresamente. Quien escribe una unidad no puede revisarla de forma
independiente.

Notas por rol:

- Una delegación de la autoridad es explícita y acotada; no transfiere la
  autoridad institucional ni desactiva controles técnicos.
- El arquitecto no se convierte automáticamente en escritor ni en aprobador
  independiente.
- El auditor previo puede aportar crítica arquitectónica, pero no sustituye al
  arquitecto principal. Su reconciliación tampoco cuenta como revisión
  independiente si no inspeccionó la unidad exacta terminada.
- El revisor independiente trabaja en modo read-only sobre la unidad revisada
  y emite `APROBAR`, `APROBAR_CON_CAMBIOS` o `BLOQUEAR`.
- El verificador mecánico no decide intención, arquitectura ni adecuación
  semántica.

## 3. Autoridad humana reservada

Gato conserva, salvo delegación explícita y acotada, autoridad sobre:

- objetivo y cambio de objetivo;
- alcance y ampliación material de alcance;
- excepciones a F1–F5;
- acciones destructivas;
- publicación, push, PR y merge;
- continuación tras presupuesto agotado.

No necesita aprobar comandos, elecciones tácticas dentro del alcance,
documentos temporales, `NOTE`, `MINOR` ni el paso normal entre agentes.

## 4. Escritor único e independencia por unidad

Existe un solo escritor simultáneo por scope/unidad. Distintos scopes pueden
tener escritores distintos.

Quien produce o modifica una unidad integrable no puede emitir su aprobación
independiente. El revisor debe inspeccionar la unidad exacta. Si esta cambia
después de la revisión, la aprobación anterior deja de cubrirla.

La unidad integrable puede ser un commit, una serie de commits, un diff, un
documento o contrato versionado, u otra unidad destinada a integración.

Un análisis, handoff o reporte temporal no dispara revisión recursiva salvo que
él mismo vaya a integrarse como contenido normativo.

## 5. Unidad básica: ciclo de objetivo

Un ciclo representa un resultado útil, no un documento ni una conversación.
Debe iniciar con:

```text
CICLO / OBJETIVO:
RESULTADO ESPERADO:
ALCANCE:
FUERA DE ALCANCE:
CRITERIOS DE ACEPTACIÓN:
RIESGO: R0 | R1 | R2
PRESUPUESTO + CONDICIÓN DE ABORTO:
```

Un ciclo puede incluir investigación, implementación, tests y documentación.
No se abren ciclos separados para brief, contrato, informe, diff o corrección
editorial.

## 6. Secuencia operativa vigente

```text
Gato fija el objetivo
→ Claude propone una unidad completa
→ ChatGPT audita y reconcilia una sola vez
→ Claude Code ejecuta el alcance de punta a punta
→ Codex revisa la unidad exacta terminada
→ Claude cierra o propone el siguiente objetivo
```

Reglas obligatorias:

1. Una propuesta recibe como máximo una auditoría previa de ChatGPT.
2. ChatGPT no devuelve la misma propuesta a Claude para ciclos editoriales.
3. Claude Code puede investigar, elegir una rama preautorizada, implementar y
   corregir sus propios fallos de tests sin microautorizaciones.
4. Codex realiza una revisión posterior de la unidad terminada.
5. ChatGPT no reconcilia de nuevo el mismo ciclo salvo petición expresa de
   Gato por una contradicción material.
6. `NOTE` y `MINOR` no abren una reparación automática.
7. El escritor repara los hallazgos `MAJOR` y `BLOCKER` que caben en el
   objetivo y el alcance, sin límite de rondas mientras quede presupuesto
   (§11); Codex revisa cada delta.
8. Un cambio de objetivo o de alcance, o un hallazgo que exige decidir algo
   reservado a Gato (§3), vuelve a Gato.

El detalle operativo vive en
`docs/proceso/FLUJO-HIBRIDO-MULTIAGENTE-v2.md`.

### Recordatorio de auditoría (obligación del Escritor)

La regla 4 no corre sola: Claude Code debe recordarle a Gato correr la
auditoría de Codex (revisión simple, flujo v2 §5) antes de dar un ciclo por
cerrado, si la unidad lo amerita y todavía no pasó por esa revisión. No la
corre unilateralmente sin avisar — la recuerda y Gato decide, salvo que ya
esté establecido que corre por defecto.

Corresponde recordarla siempre que:

| # | Disparador |
|---|---|
| 1 | Cualquier cambio a `src/` (código de producción), sin importar el tamaño. |
| 2 | Un test nuevo o modificado con lógica real (no un rename, no un ajuste de import). |
| 3 | Un documento nuevo que se vuelve contenido normativo, o un cambio sustantivo (no editorial) a uno ya existente (`docs/proceso/`, `docs/adr/`, `AGENTS.md`, `CLAUDE.md`). |
| 4 | Cierre de un ítem `P0`/`P1`/`P2` de `docs/BACKLOG.md` con un fix real de código. |
| 5 | Cambios a `docs/specs/tool-catalog.md`, códigos de error, o cualquier superficie que F3 protege. |
| 6 | Un plan de riesgo `R2` (§8) a punto de aprobarse, ANTES de implementar — no sólo auditar el resultado. Cuando ChatGPT (Auditor previo) no está disponible en el ciclo, esto reasigna a Codex la auditoría previa de la regla 1 para esa unidad concreta, declarándolo expresamente (reasignación permitida por §2); sigue contando como la única auditoría previa que la regla 1 permite, no una adicional. |

No corresponde (alcanza con muestreo, flujo v2 §8): exploración read-only,
reportes de sesión, cierres de una línea en el BACKLOG, typos, o una unidad
que ya recibió la revisión posterior de Codex (§6 regla 4) sin cambios
posteriores.

## 7. Ramas preautorizadas

Si hay incertidumbre técnica, Claude puede autorizar en una misma propuesta:

```text
Si evidencia E1 confirma H1 → implementar A + pruebas TA.
Si E1 refuta H1 y confirma H2 → implementar B + pruebas TB.
Si no ocurre A ni B → detener con EVIDENCIA_NO_CUBIERTA.
```

ChatGPT audita las ramas una sola vez. Claude Code investiga y continúa por la
rama respaldada. Separa investigación de implementación solo cuando cambie la
autoridad requerida, el riesgo o no sea posible acotar ramas seguras.

## 8. Intensidad proporcional al riesgo

| Nivel | Ejemplo | Preparación | Identidad / revisión |
|---|---|---|---|
| `R0` | análisis read-only o documento temporal | tarjeta breve | ruta; sin ZIP, hash ni manifiesto |
| `R1` | código o documentación ordinaria | orden compacta | diff/commit + tests relevantes |
| `R2` | F1–F5, API pública, seguridad, datos, release o acción destructiva | contrato acotado | unidad exacta + gates completos |

Git es la identidad predeterminada. Hashes, manifiestos, ZIP y custodia solo se
usan cuando existe un riesgo concreto que Git no resuelve. Un contrato `R2`
describe decisiones y límites; no duplica specs ni prescribe cada comando.

## 9. Hallazgos y reparaciones

| Severidad | Consecuencia |
|---|---|
| `NOTE` | Registrar; no reabrir. |
| `MINOR` | No bloquea; trasladar solo si aporta valor. |
| `MAJOR` | `APROBAR_CON_CAMBIOS`; el escritor repara. |
| `BLOCKER` | `BLOQUEAR`; el escritor repara si cabe en el alcance; si no, decide Gato. |

La reparación toca solo los hallazgos enumerados, conserva el objetivo y no
repite la auditoría previa. El revisor inspecciona cada nuevo delta y su
efecto. Las rondas siguen mientras haya hallazgos `MAJOR`/`BLOCKER` dentro del
alcance y quede presupuesto (§11).

## 10. Estados de cierre

```text
OBJETIVO_CUMPLIDO
OBJETIVO_CUMPLIDO_CON_DEUDA_NO_BLOQUEANTE
OBJETIVO_NO_CUMPLIDO_POR_EVIDENCIA
OBJETIVO_BLOQUEADO_POR_DECISION_HUMANA
OBJETIVO_ABORTADO_POR_PRESUPUESTO
```

Una unidad aprobada no se reabre por estilo o preferencia. Reabrir exige
evidencia nueva y un nuevo objetivo.

Vocabulario transversal:

- Estado operativo: `GO`, `NO_GO`.
- Revisión: `APROBAR`, `APROBAR_CON_CAMBIOS`, `BLOQUEAR`.
- Severidad: `BLOCKER`, `MAJOR`, `MINOR`, `NOTE`.

Formas como `APROBAR_COMMIT` no son estados distintos: la unidad exacta se
identifica por separado del veredicto.

## 11. Presupuesto y detenciones

Arquitectura y auditoría deben consumir claramente menos esfuerzo que la
ejecución prevista. Toda investigación declara la decisión que desbloquea, la
evidencia mínima, el universo o tiempo máximo y el estado válido si no logra
decidir.

El escritor solo se detiene por:

- cambio material de objetivo o alcance;
- F1–F5 no autorizada;
- acción destructiva, publicación, push, PR o merge no autorizados;
- evidencia no cubierta por las ramas;
- imposibilidad demostrada;
- presupuesto agotado.

## 12. Estado, scope y CI

Antes de producir o revisar una unidad relevante: verificar estado real, base,
scope, productor y unidad exacta. El estado dirty previo debe distinguirse de
los cambios de la sesión. Un hallazgo fuera de scope se registra y no se
corrige silenciosamente.

CI y revisión semántica son controles distintos. Ninguno sustituye al otro
cuando ambos sean requeridos. La intensidad se adapta al riesgo.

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

Se adjunta solo lo necesario. Los artefactos históricos se referencian por
ruta o commit; no se reempaquetan.

El objetivo concreto, base y HEAD, branch, scope, archivos permitidos y
prohibidos, tests, aceptación, estrategia de commits, hipótesis, ramas,
delegaciones excepcionales y checkpoints pertenecen al contrato específico de
cada ciclo; no se institucionalizan en este archivo.

## 14. Enlaces de autoridad primaria

- Flujo operativo: `docs/proceso/FLUJO-HIBRIDO-MULTIAGENTE-v2.md`.
- Revisión doble opcional (excepción §13 del flujo): `docs/proceso/JUICIO-CRUZADO-CODEX-v1.md`.
- Triage de hallazgos y criterio de fix: `docs/proceso/TRIAGE-SISTEMICO-DE-HALLAZGOS-v1.md`.
- Delegación a subagentes (disciplina del Escritor, no rol nuevo): `docs/proceso/DELEGACION-A-SUBAGENTES-v1.md`.
- Fronteras F1–F5: `docs/adr/0000-fronteras-inviolables.md`.
- Gates G1–G5: `docs/adr/0003-gates-de-autonomia.md`.
- Ejecutor Claude Code: `CLAUDE.md`.
- Decisiones de proceso y método: `docs/DECISIONES.md`.
- Estado y prioridades: `docs/BACKLOG.md`, `docs/ROADMAP.md`.
- Evidencia histórica: `docs/historico/`.
- Mapa documental: `docs/INDEX.md`.

## 15. Regla de transición

Los artefactos S40–S48 conservan valor histórico y probatorio, pero sus
procedimientos específicos no son precedentes operativos para trabajos nuevos.
En conflicto de proceso, este archivo y el flujo v2 prevalecen sobre contratos,
prompts, fe de erratas o paquetes históricos, sin alterar sus conclusiones
técnicas.

## 16. Entorno base-agente en este proyecto

El bloque `base-agente` del final de este archivo lo genera `entorno aplicar` a
partir de `.agentes/entorno.json` (perfil: solo OpenCode, sin capacidades
extra). No se edita a mano. Para regenerarlo, `entorno aplicar`; para ver qué
está activo, `/entorno`. Aporta entregas (`/entrega`, `/hacer`, `/estado`,
`/cerrar`), el estado de la entrega al iniciar sesión, memoria engram y reglas
que bloquean lo irreversible. Ante un conflicto con ese bloque **prevalecen
este archivo y `CLAUDE.md`**, en particular:

- **Revisión independiente:** rige el relevo completo de §6 (decisión de Gato,
  2026-12-21). Codex revisa cada unidad terminada con `/codex`, por defecto. El
  subagente `revisor` del bloque, que lanzan `/hacer` y `/revisar`, es un
  chequeo previo dentro de la sesión y no la sustituye. Las rondas de
  reparación siguen §9, no la regla de una sola tanda del bloque.
- **Pausas del lote:** los umbrales del bloque (tercer intento idéntico, dos
  ciclos sin evidencia nueva, 45 y 90 minutos) solo cambian el orden de
  trabajo dentro del lote: permiten pausar un slice y avanzar con otro
  independiente. No reemplazan el presupuesto ni las causales de detención de
  §11. Una reparación `MAJOR`/`BLOCKER` dentro del alcance que quedó en pausa
  se retoma antes de cerrar el ciclo, salvo que se agote el presupuesto o
  aparezca otra causal de §11, y en ese caso decide Gato.
- **Memoria:** `engram_sync` está apagado. La memoria es local a la máquina y
  no viaja con el repo, que es público: no rige la línea del bloque que dice
  que «viaja con el repo».
- **Ciclo de objetivo (§5):** se registra como entrega en
  `.agentes/<slug>.md`. La plantilla cubre objetivo, alcance, criterios y
  autorizaciones.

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
