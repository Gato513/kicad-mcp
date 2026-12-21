---
name: preparar-kicad-vivo
description: Checklist para preparar y verificar el entorno antes de correr tests integration/integration_gui/integration_gui_slow o route_board contra KiCad real (API IPC, proyecto de prueba, pcbnew del sistema, Freerouting y su JDK). Usar antes de cualquier corrida contra KiCad vivo.
---

# Preparar una corrida contra KiCad vivo

Fuentes: `docs/guias/pruebas-gui.md` (protocolo completo), `scripts/verificar_entorno.py`
(`check_ipc_socket`, `check_autoroute`), `src/kicad_mcp/bridge/autoroute.py` y
`docs/BACKLOG.md` §F-V3-ROUTER-TIMEOUT-HARD. Si algo de esta lista contradice
esas fuentes, ganan ellas.

**Abrir KiCad, habilitar el API server o instalar software es tarea del
humano.** El agente verifica y entrega la instrucción exacta; no lo intenta por
su cuenta.

## 1. KiCad y socket IPC

- [ ] KiCad ≥ 9.0, objetivo 10.x (F4, ADR-0002): `kicad-cli version`.
- [ ] *Preferences → Plugins → Enable API server* activado (pide reiniciar KiCad).
- [ ] El socket existe: `ls -l /tmp/kicad/api.sock`, o la ruta de
      `KICAD_API_SOCKET` si está definida.
- [ ] Si la terminal de los tests no heredó el entorno de KiCad:
      `export KICAD_API_SOCKET="ipc:///tmp/kicad/api.sock"`.

## 2. Proyecto de prueba (nunca la fixture in place)

- [ ] Copiar la fixture a un directorio de trabajo (`cp -r tests/fixtures/<f> /tmp/gui-test-project`).
      Regla de la sesión 03: las fixtures no se mutan in place.
- [ ] Abrir el `.kicad_pro` copiado **y el PCB Editor**. Sin el editor abierto,
      `get_board()` no devuelve nada.
- [ ] `export KICAD_MCP_PROJECT=/tmp/gui-test-project`. Tiene que coincidir con
      el board abierto.
- [ ] Para `integration_gui*`: `export KICAD_MCP_GUI_TEST=1`. Sin esa variable
      los tests hacen skip, que no es fallo.
- [ ] Esperar a que la UI termine de abrir y del refill/DRC antes de lanzar la
      suite (contención IPC D-12.7: cola de profundidad 1, timeout de 2 s).
      Correr primero lecturas y después mutaciones; `integration_gui_slow`, aislado.

## 3. Solo si se va a rutear (`route_board`, `integration_gui_slow`)

- [ ] `KICAD_MCP_FREEROUTING_JAR` apunta a un JAR existente. Versión mínima
      recomendada: 2.2.3, porque 2.1.0 entra en crash-loop en boards grandes;
      hoy se usa 2.4.1.
- [ ] **Verificar el Java que realmente usa el router.**
      `bridge/autoroute.py::_resolve_java_exe` lo resuelve en este orden:
      argumento explícito, después `KICAD_MCP_JAVA_EXE` (si no está vacía) y
      por último el `java` del PATH. `verificar_entorno.py` lo controla con la
      misma prioridad y con la versión que pide el jar (≥ 25 para Freerouting
      ≥ 2.2.3): basta con que el check "Autorouting: java" dé OK. A mano:
      `"${KICAD_MCP_JAVA_EXE:-java}" -version`. En la sesión 52,
      `KICAD_MCP_JAVA_EXE` apuntaba a un JDK ya desinstalado.
- [ ] En esta máquina, el JAR y el JDK están exportados en `~/.zshenv`. Los
      toman las terminales, los comandos del agente y el MCP `kicad-mcp`.
- [ ] `pcbnew` importable en el Python **del sistema** (no el del venv):
      `/usr/bin/python3 -c "import pcbnew"`, o el binario de
      `KICAD_MCP_SYSTEM_PYTHON`.
- [ ] **Para comparar ajustes de Freerouting** (por ejemplo, hilos): fijá el
      JAR, la JVM y el DSN, y usá una copia de la configuración por corrida.
      Medí por separado el primer pase y la optimización. **Ojo con `-mt` en
      2.4.1:** el `--help` lo describe como hilos de la optimización, pero en el
      camino headless `CliSettings` lo traduce a `router.max_threads`, que lee
      `AutoroutePassRunner` (los pases de ruteo). El optimizador usa otro campo,
      `router.optimizer.max_threads` (verificado con `javap` sobre el jar
      instalado). Hoy `autoroute.py` solo pasa `-mp`, y
      `~/.config/freerouting/freerouting.json` tiene `router.max_threads: 1` y
      `router.optimizer.max_threads: 1`. Antes de medir, confirmá en el log qué
      valor quedó efectivo. Repetí cada variante (la variabilidad de F-D6-01 es
      real) y registrá tiempo, incompletes por pass y DRC de KiCad después de
      importar, rellenar y guardar.
- [ ] En boards grandes, contar con tiempos largos: HackRF One no completa en
      3600 s. El progreso por pass queda en
      `<proyecto>/.kicad-mcp/autoroute/freerouting.log`.
- [ ] Llamadas MCP de más de 30 min desde Claude Code: el cliente corta a los
      1800 s sin respuesta (`CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT`); el servidor
      sigue corriendo.

## 4. Al terminar

- Registrar en el reporte qué se corrió, contra qué versión de KiCad, JAR y JDK,
  y qué **no** se corrió y por qué.
- `/tmp/gui-test-project` se puede borrar: todo lo que contiene es reproducible.
- No dejar procesos `kicad-mcp` o `java` huérfanos. Si quedan, reportarlos en
  vez de matarlos sin avisar.
