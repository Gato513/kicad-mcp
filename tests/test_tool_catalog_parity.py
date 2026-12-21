"""Paridad entre las tools expuestas por el servidor y ``docs/specs/tool-catalog.md``.

El catálogo es API pública consumida por otro LLM en runtime (fronteras F1/F3,
DoD 3: "si añadiste/cambiaste una tool, ``tool-catalog.md`` actualizado en el
mismo commit"). Este test convierte esa regla escrita en un control de la CI:
una tool registrada sin fila en el catálogo, o una fila de una tool que ya no
existe, rompe la suite offline.

Solo lee el catálogo (no lo modifica). Cuenta las filas de tabla
``| `nombre` | ...`` anteriores a la sección "Nombres reservados", que lista
nombres no implementados a propósito.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from mcp.shared.memory import create_connected_server_and_client_session

from kicad_mcp.server import create_server

CATALOGO = Path(__file__).resolve().parent.parent / "docs" / "specs" / "tool-catalog.md"
SECCION_RESERVADOS = "## Nombres reservados"
FILA_TOOL = re.compile(r"^\|\s*`([a-z][a-z0-9_]*)`\s*\|", re.MULTILINE)


def _tools_del_catalogo() -> set[str]:
    texto = CATALOGO.read_text(encoding="utf-8")
    assert SECCION_RESERVADOS in texto, "cambió el título de la sección de reservados"
    implementadas = texto.split(SECCION_RESERVADOS, 1)[0]
    return set(FILA_TOOL.findall(implementadas))


@pytest.mark.unit
def test_el_catalogo_tiene_filas_de_tools() -> None:
    # Canario del parser: si el formato de la tabla cambia y no se reconoce
    # ninguna fila, la paridad de abajo pasaría en falso contra un conjunto vacío.
    assert len(_tools_del_catalogo()) >= 20


@pytest.mark.unit
async def test_tools_expuestas_coinciden_con_el_catalogo() -> None:
    mcp = create_server()
    async with create_connected_server_and_client_session(mcp._mcp_server) as client:
        listado = await client.list_tools()
    expuestas = {t.name for t in listado.tools}
    catalogo = _tools_del_catalogo()

    sin_documentar = sorted(expuestas - catalogo)
    fantasmas = sorted(catalogo - expuestas)
    assert not sin_documentar, f"tools expuestas sin fila en tool-catalog.md: {sin_documentar}"
    assert not fantasmas, f"filas de tool-catalog.md sin tool expuesta: {fantasmas}"
