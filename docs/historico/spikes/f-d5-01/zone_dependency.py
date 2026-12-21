#!/usr/bin/env python3
"""SL-0 (sesion 32c): grafo de dependencia de zona para el net GND.

Para cada board, construye el grafo de conectividad del net GND
EXCLUYENDO los nodos ZONE, y calcula componentes conexas sobre pads/
tracks/vias/arcos de cobre real. Un pad cuyo componente (sin zona) es
solo el mismo pad depende exclusivamente del plano fillado para llegar
al resto del net -- exactamente el patron que "unconnected_items"
reporta cuando el DRC ve un fill viejo/desactualizado.

Uso:
    /usr/bin/python3 scratchpad/f-d5-01/zone_dependency.py <board.kicad_pcb> [NET_NAME]

Requiere pcbnew del sistema (no el venv de uv). No muta el archivo.
"""

from __future__ import annotations

import sys

import pcbnew


class UnionFind:
    def __init__(self) -> None:
        self.parent: dict[int, int] = {}

    def find(self, x: int) -> int:
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[ra] = rb


def analyze(board_path: str, net_name: str = "GND") -> None:
    board = pcbnew.LoadBoard(board_path)
    conn = board.GetConnectivity()

    # Recolectar todos los items de cobre real (no ZONE) del net.
    copper_items: list[pcbnew.BOARD_CONNECTED_ITEM] = []
    pads: list[pcbnew.PAD] = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() == net_name:
                pads.append(pad)
                copper_items.append(pad)
    for track in board.GetTracks():
        if track.GetNetname() == net_name:
            copper_items.append(track)  # incluye PCB_TRACK, PCB_VIA, PCB_ARC

    # OJO: id(it) NO es estable -- cada llamada a GetConnectedItems()
    # devuelve wrappers SWIG nuevos para el mismo item subyacente de
    # KiCad, asi que id() de dos wrappers del mismo item difiere.
    # Auto-correccion durante la sesion (patron sesion 30 SS2.1): la
    # primera version de este script indexaba por id(it) y reportaba
    # "cada item es su propio componente" -- falso negativo total.
    # Clave estable: UUID del item (m_Uuid.AsString()).
    def uuid_of(item: pcbnew.BOARD_CONNECTED_ITEM) -> str:
        return item.m_Uuid.AsString()

    uf = UnionFind()
    id_of = {uuid_of(it): i for i, it in enumerate(copper_items)}

    for it in copper_items:
        i = id_of[uuid_of(it)]
        for other in conn.GetConnectedItems(it):
            if other.GetClass() == "ZONE":
                continue
            j = id_of.get(uuid_of(other))
            if j is None:
                continue
            uf.union(i, j)

    # Tamano de cada componente.
    comp_size: dict[int, int] = {}
    comp_members: dict[int, list[str]] = {}
    for it in copper_items:
        i = id_of[uuid_of(it)]
        r = uf.find(i)
        comp_size[r] = comp_size.get(r, 0) + 1
        label = it.GetClass()
        if it.GetClass() == "PAD":
            label = f"PAD:{it.GetParentFootprint().GetReference()}.{it.GetNumber()}"
        comp_members.setdefault(r, []).append(label)

    print(f"=== {board_path} (net={net_name}) ===")
    print(f"  copper items (sin ZONE): {len(copper_items)}  pads GND: {len(pads)}")
    print(f"  componentes conexos (sin ZONE): {len(comp_size)}")

    biggest = max(comp_size.values()) if comp_size else 0
    isolated_pads = []
    for pad in pads:
        i = id_of[uuid_of(pad)]
        r = uf.find(i)
        size = comp_size[r]
        ref = f"{pad.GetParentFootprint().GetReference()}.{pad.GetNumber()}"
        pos = pad.GetPosition()
        # Un pad "depende de la zona" si su componente sin-zona es
        # estrictamente menor que el componente mayor (backbone) --
        # en el caso extremo, tamano 1 (solo el mismo pad).
        depends_on_zone = size < biggest
        marker = " <== DEPENDE DE LA ZONA" if depends_on_zone else ""
        if depends_on_zone:
            isolated_pads.append(ref)
        print(
            f"    {ref:12s} pos=({pos.x / 1e6:8.3f},{pos.y / 1e6:8.3f}) "
            f"comp_size={size:3d} (backbone={biggest}){marker}"
        )

    print(f"  PADS QUE DEPENDEN DE LA ZONA (componente < backbone): {isolated_pads}")
    print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    net = sys.argv[2] if len(sys.argv) > 2 else "GND"
    analyze(sys.argv[1], net)
