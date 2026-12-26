#!/usr/bin/env python3
"""Generate measured STM32 board footprints (STM32_Boards.pretty).

Boards with measured pad data get a footprint; pads use the canonical pin
numbering (matching the board symbol pins) and the measured outline is drawn on
Edge.Cuts when available.  Boards without measured pads are not emitted (a
schematic symbol without pads cannot connect on a PCB).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_common import FOOTPRINT_VERSION, esc, fmt_num  # noqa: E402
from pylib import CANON_BOARDS, KICAD_FOOTPRINTS, load_json  # noqa: E402


def footprint_property(name: str, value: str, x, y, layer: str, hidden: bool) -> list[str]:
    lines = [
        f'\t(property "{esc(name)}" "{esc(value)}"',
        f"\t\t(at {fmt_num(x)} {fmt_num(y)} 0)",
        f'\t\t(layer "{layer}")',
    ]
    if hidden:
        lines.append("\t\t(hide yes)")
    lines += [
        "\t\t(effects",
        "\t\t\t(font",
        "\t\t\t\t(size 1 1)",
        "\t\t\t\t(thickness 0.15)",
        "\t\t\t)",
        "\t\t)",
        "\t)",
    ]
    return lines


def rectangle_lines(width: float, height: float, margin: float, layer: str) -> list[str]:
    half_w = width / 2 + margin
    half_h = height / 2 + margin
    corners = [
        (-half_w, -half_h),
        (half_w, -half_h),
        (half_w, half_h),
        (-half_w, half_h),
    ]
    lines = []
    for index in range(4):
        x1, y1 = corners[index]
        x2, y2 = corners[(index + 1) % 4]
        lines += [
            "\t(fp_line",
            f"\t\t(start {fmt_num(x1)} {fmt_num(y1)})",
            f"\t\t(end {fmt_num(x2)} {fmt_num(y2)})",
            "\t\t(stroke",
            "\t\t\t(width 0.1)",
            "\t\t\t(type solid)",
            "\t\t)",
            f'\t\t(layer "{esc(layer)}")',
            "\t)",
        ]
    return lines


def emit_footprint(doc: dict) -> str:
    identity = doc["identity"]
    physical = doc["physical"]
    slug = identity["slug"]
    outline = physical.get("outline_mm")
    pads = physical.get("pads") or []
    holes = physical.get("mounting_holes") or []

    points = [(pad["x"], pad["y"]) for pad in pads] + [(hole["x"], hole["y"]) for hole in holes]
    if points:
        cx = (min(point[0] for point in points) + max(point[0] for point in points)) / 2
        cy = (min(point[1] for point in points) + max(point[1] for point in points)) / 2
    else:
        cx = cy = 0.0
    width = float(outline["width"]) if outline else max(pad["x"] for pad in pads) - min(pad["x"] for pad in pads)
    height = float(outline["height"]) if outline else max(pad["y"] for pad in pads) - min(pad["y"] for pad in pads)

    lines = [
        f'(footprint "{esc(slug)}"',
        f"\t(version {FOOTPRINT_VERSION})",
        '\t(generator "stm32_kicad")',
        '\t(generator_version "1.0")',
        '\t(layer "F.Cu")',
        f'\t(descr "{esc(identity.get("vendor") or "")} {esc(identity["name"])}")',
        f'\t(tags "STM32 board {esc(identity.get("vendor") or "")}")',
    ]
    lines += footprint_property("Reference", "REF**", 0, -(height / 2 + 1.5), "F.SilkS", False)
    lines += footprint_property("Value", identity["name"], 0, height / 2 + 1.5, "F.Fab", True)
    lines += footprint_property("Datasheet", identity.get("url") or "", 0, 0, "F.Fab", True)
    lines += footprint_property("Description", f"{identity['name']} STM32 board", 0, 0, "F.Fab", True)
    lines += ["\t(attr through_hole)", "\t(duplicate_pad_numbers_are_jumpers no)"]

    if outline:
        # Draw the measured board edge and its fab body copy, plus a standard
        # 0.25 mm courtyard keepout around the measured outline.
        lines += rectangle_lines(width, height, 0.0, "Edge.Cuts")
        lines += rectangle_lines(width, height, 0.0, "F.Fab")
        lines += rectangle_lines(width, height, 0.25, "F.CrtYd")

    for pad in pads:
        number = str(pad["number"])
        x = float(pad["x"]) - cx
        y = float(pad["y"]) - cy
        drill = float(pad.get("drill_mm") or 1.0)
        lines += [
            f'\t(pad "{esc(number)}" thru_hole circle',
            f"\t\t(at {fmt_num(x)} {fmt_num(y)})",
            "\t\t(size 1.7 1.7)",
            f"\t\t(drill {fmt_num(drill)})",
            '\t\t(layers "*.Cu" "*.Mask")',
            "\t)",
        ]
    for hole in holes:
        x = float(hole["x"]) - cx
        y = float(hole["y"]) - cy
        diameter = float(hole["diameter_mm"])
        lines += [
            '\t(pad "" np_thru_hole circle',
            f"\t\t(at {fmt_num(x)} {fmt_num(y)})",
            f"\t\t(size {fmt_num(diameter)} {fmt_num(diameter)})",
            f"\t\t(drill {fmt_num(diameter)})",
            '\t\t(layers "*.Cu" "*.Mask")',
            "\t)",
        ]

    lines += [
        f'\t(model "${{KICAD10_3DMODEL_DIR}}/STM32_Boards.3dshapes/{esc(slug)}.step"',
        "\t\t(offset",
        "\t\t\t(xyz 0 0 0)",
        "\t\t)",
        "\t\t(scale",
        "\t\t\t(xyz 1 1 1)",
        "\t\t)",
        "\t\t(rotate",
        "\t\t\t(xyz 0 0 0)",
        "\t\t)",
        "\t)",
    ]
    lines += ["\t(embedded_fonts no)", ")"]
    return "\n".join(lines) + "\n"


def main():
    KICAD_FOOTPRINTS.mkdir(parents=True, exist_ok=True)
    for old in KICAD_FOOTPRINTS.glob("*.kicad_mod"):
        old.unlink()
    count = 0
    pad_count = 0
    outline_count = 0
    for path in sorted(CANON_BOARDS.glob("*.json")):
        doc = load_json(path)
        if not doc["physical"]["pads"]:
            continue
        slug = doc["identity"]["slug"]
        (KICAD_FOOTPRINTS / f"{slug}.kicad_mod").write_text(emit_footprint(doc), encoding="utf-8")
        count += 1
        pad_count += len(doc["physical"]["pads"])
        outline_count += bool(doc["physical"].get("outline_mm"))
    print(
        f"generate_kicad_mod: {count} measured footprints ({pad_count} pads, "
        f"{outline_count} with Edge.Cuts outline) in {KICAD_FOOTPRINTS}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
