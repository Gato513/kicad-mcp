#!/usr/bin/env python3
"""SL-1 causal (sesion 32c): island_removal_mode ALWAYS -> NEVER.

Hipotesis confirmada por SL-0 + inspeccion geometrica: los pads GND
reportados en F-D5-01/F-V1c-01/F-V2-VIA-HUERFANA quedan sin cobre local
(``zone.HitTestFilledArea`` == False) porque el fragmento de relleno que
les correspondería queda topologicamente aislado del resto del pour
(por tracks de OTRO net corriendo justo al lado, ruteados por
Freerouting sin respetar el plano GND -- D-19.1/ADR-0012) y el ajuste
de zona del proyecto (``island_removal_mode 0`` = ALWAYS, el default de
KiCad, presente en los 3 fixtures) borra ese fragmento en vez de
dejarlo como isla.

Este script copia el fixture, cambia TODAS las ocurrencias de
``(island_removal_mode 0)`` a ``(island_removal_mode 1)`` (NEVER) en la
zona de cobre GND, refillea offline con
``kicad-cli pcb drc --refill-zones --save-board`` (patron
scratchpad/solder-mask/sweep.py) y compara:
  - unconnected_items (top-level, no violations[]) antes/despues,
  - HitTestFilledArea en los pads reportados antes/despues (via pcbnew).

Uso:
    python3 scratchpad/f-d5-01/island_removal_test.py <board.kicad_pcb> <label> \
        <REF:PAD> [<REF:PAD> ...]
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

WORKDIR = Path("/tmp/f-d5-01-island-test")


def run_drc(pcb_path: Path, out_json: Path, refill: bool) -> dict:
    cmd = [
        "kicad-cli",
        "pcb",
        "drc",
        "--format",
        "json",
        "--severity-all",
        "-o",
        str(out_json),
    ]
    if refill:
        cmd += ["--refill-zones", "--save-board"]
    cmd.append(str(pcb_path))
    subprocess.run(cmd, check=False, capture_output=True, timeout=600)
    return json.loads(out_json.read_text())


def hit_test(pcb_path: Path, targets: list[tuple[str, str]]) -> dict:
    import pcbnew

    board = pcbnew.LoadBoard(str(pcb_path))
    zones = [z for z in board.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND"]
    out = {}
    for ref, num in targets:
        fp = board.FindFootprintByReference(ref)
        pad = next(p for p in fp.Pads() if p.GetNumber() == num)
        pos = pad.GetPosition()
        hit = any(z.HitTestFilledArea(pcbnew.B_Cu, pos, 0) for z in zones)
        out[f"{ref}.{num}"] = hit
    return out


def main(board_path: str, label: str, targets_raw: list[str]) -> None:
    targets = [tuple(t.split(":")) for t in targets_raw]
    src = Path(board_path).resolve()
    project_dir = src.parent
    work = WORKDIR / label
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    before_dir = work / "before"
    after_dir = work / "after"
    shutil.copytree(project_dir, before_dir)
    shutil.copytree(project_dir, after_dir)

    before_pcb = before_dir / src.name
    after_pcb = after_dir / src.name

    text = after_pcb.read_text()
    n = text.count("(island_removal_mode 0)")
    text = text.replace("(island_removal_mode 0)", "(island_removal_mode 1)")
    after_pcb.write_text(text)
    print(f"=== {label} ===")
    print(f"  (island_removal_mode 0)->1 reemplazos: {n}")

    print("  HitTestFilledArea ANTES (fixture tal cual, sin refill offline):")
    for k, v in hit_test(before_pcb, targets).items():
        print(f"    {k}: {v}")

    # DRC "before" tal cual esta en disco (sin refill, como run_drc() en produccion)
    drc_before = run_drc(before_pcb, work / "before_drc.json", refill=False)
    print(
        f"  unconnected_items ANTES (sin refill, disco tal cual): {len(drc_before.get('unconnected_items', []))}"  # noqa: E501
    )
    for u in drc_before.get("unconnected_items", []):
        print("    -", " <-> ".join(i["description"] for i in u["items"]))

    # DRC "after": island_removal_mode=NEVER + refill offline real
    drc_after = run_drc(after_pcb, work / "after_drc.json", refill=True)
    print(
        f"  unconnected_items DESPUES (NEVER + refill real): {len(drc_after.get('unconnected_items', []))}"  # noqa: E501
    )
    for u in drc_after.get("unconnected_items", []):
        print("    -", " <-> ".join(i["description"] for i in u["items"]))

    isolated_after = [v for v in drc_after.get("violations", []) if v["type"] == "isolated_copper"]
    print(f"  isolated_copper (warning) DESPUES: {len(isolated_after)}")
    for v in isolated_after:
        print("    -", " || ".join(i.get("description", "") for i in v.get("items", [])))

    print("  HitTestFilledArea DESPUES (NEVER + refill real):")
    for k, v in hit_test(after_pcb, targets).items():
        print(f"    {k}: {v}")
    print()


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
