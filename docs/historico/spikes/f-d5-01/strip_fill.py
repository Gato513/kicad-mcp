#!/usr/bin/env python3
"""SL-1 (sesion 32c): DRC contra el motor real con el fill de zona despojado.

Copia el fixture a un workdir (patron scratchpad/solder-mask/sweep.py:
shutil.copytree, nunca in-place), quita los bloques ``(filled_polygon
...)`` del .kicad_pcb (paren-balanceado, quote-aware) simulando una zona
SIN fillear -- el caso extremo de "el disco no tiene el fill que el
board vivo si tiene" -- y corre ``kicad-cli pcb drc`` SIN
``--refill-zones`` (la misma invocacion que usa run_drc() en produccion,
bridge/rules.py:208-237) sobre baseline y stripped. Reporta el diff
clase por clase.

Uso:
    python3 scratchpad/f-d5-01/strip_fill.py <board.kicad_pcb> <label>
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

WORKDIR = Path("/tmp/f-d5-01-strip-fill")


def _find_matching_paren(text: str, open_idx: int) -> int:
    """Indice del ')' que cierra el '(' en open_idx, quote-aware."""
    depth = 0
    in_str = False
    i = open_idx
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    raise ValueError("paren sin cerrar")


def strip_filled_polygons(src: Path, dst: Path) -> int:
    """Copia src -> dst quitando todos los (filled_polygon ...). Devuelve cuantos quito."""
    text = src.read_text()
    removed = 0
    out = []
    pos = 0
    while True:
        idx = text.find("(filled_polygon", pos)
        if idx == -1:
            out.append(text[pos:])
            break
        end = _find_matching_paren(text, idx)
        out.append(text[pos:idx])
        removed += 1
        pos = end + 1
    dst.write_text("".join(out))
    return removed


def run_drc(pcb_path: Path, out_json: Path) -> dict:
    subprocess.run(
        [
            "kicad-cli",
            "pcb",
            "drc",
            "--format",
            "json",
            "--severity-all",
            "-o",
            str(out_json),
            str(pcb_path),
        ],
        check=False,
        capture_output=True,
        timeout=600,
    )
    return json.loads(out_json.read_text())


def summarize(drc: dict) -> tuple[Counter, list[dict]]:
    violations = drc.get("violations", [])
    counts = Counter(v["type"] for v in violations)
    unconnected = [v for v in violations if v["type"] == "unconnected_items"]
    return counts, unconnected


def main(board_path: str, label: str) -> None:
    src = Path(board_path).resolve()
    project_dir = src.parent
    work = WORKDIR / label
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)

    baseline_dir = work / "baseline"
    stripped_dir = work / "stripped"
    shutil.copytree(project_dir, baseline_dir)
    shutil.copytree(project_dir, stripped_dir)

    baseline_pcb = baseline_dir / src.name
    stripped_pcb = stripped_dir / src.name

    removed = strip_filled_polygons(baseline_pcb, stripped_pcb)
    print(f"=== {label} ({src.name}) ===")
    print(f"  bloques (filled_polygon) removidos: {removed}")

    drc_base = run_drc(baseline_pcb, work / "baseline_drc.json")
    drc_strip = run_drc(stripped_pcb, work / "stripped_drc.json")

    c_base, unc_base = summarize(drc_base)  # noqa: RUF059
    c_strip, unc_strip = summarize(drc_strip)

    all_types = sorted(set(c_base) | set(c_strip))
    print("  --- diff por tipo (baseline -> stripped) ---")
    diffs = []
    for t in all_types:
        b, s = c_base.get(t, 0), c_strip.get(t, 0)
        marker = "" if b == s else "  <-- DIFIERE"
        if b != s:
            diffs.append(t)
        print(f"    {t:28s} {b:4d} -> {s:4d}{marker}")

    only_unconnected_differs = diffs == ["unconnected_items"] or (
        len(diffs) == 1 and diffs[0] == "unconnected_items"
    )
    print(f"  SOLO unconnected_items difiere: {only_unconnected_differs}")

    print(f"  unconnected_items en stripped ({len(unc_strip)}):")
    for v in unc_strip:
        descs = " || ".join(i.get("description", "") for i in v.get("items", []))
        print(f"    - {descs}")
    print()


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
