#!/usr/bin/env python3
"""Generate STM32_Boards.kicad_sym from canonical board documents.

Only boards with real pin data are emitted: header-mapped boards use their
connector pins (connector-prefixed pin numbers when headers share positions),
other boards use their documented MCU used-pin list.  Boards with no pin data
are omitted instead of emitting stubs.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_common import base_symbol, clean_pin_name, symbol_library  # noqa: E402
from pylib import CANON_BOARDS, KICAD_SYMBOLS, load_json  # noqa: E402

LIB_NAME = "STM32_Boards"


def symbol_name(doc: dict) -> str:
    name = doc["identity"]["name"]
    cleaned = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in name)
    cleaned = "_".join(part for part in cleaned.split("_") if part)
    return cleaned or doc["identity"]["slug"]


def used_pin_number(raw: str) -> str:
    return clean_pin_name({"name": raw, "name_base": raw}) or raw


def board_pins(doc: dict) -> list[dict]:
    pins = []
    if doc["headers"]:
        positions = [str(pin["position"]) for header in doc["headers"] for pin in header["pins"]]
        prefixed = len(positions) != len(set(positions))
        for header in doc["headers"]:
            for pin in header["pins"]:
                number = f"{header['name']}-{pin['position']}" if prefixed else str(pin["position"])
                pn = pin.get("pn")
                if pn:
                    pins.append(
                        {
                            "number": number,
                            "name": pn,
                            "type": "power_in" if pin.get("power") else "bidirectional",
                            "alternates": [],
                        }
                    )
                else:
                    pins.append({"number": number, "name": "NC", "type": "no_connect", "alternates": []})
        return pins

    groups: dict[str, list[dict]] = {}
    order: list[str] = []
    for pin in doc["used_pins"]:
        raw = pin["pin"]
        # CubeMX virtual signals (VP_SYS_VS_*, VP_TIM*_VS_*) are not physical pins.
        if raw.startswith("VP_"):
            continue
        if raw not in groups:
            groups[raw] = []
            order.append(raw)
        groups[raw].append(pin)
    used_numbers: dict[str, int] = {}
    for raw in order:
        entries = groups[raw]
        chosen = next((entry for entry in entries if entry.get("label")), entries[0])
        number = used_pin_number(raw)
        if number in used_numbers:
            used_numbers[number] += 1
            number = f"{number}_{used_numbers[number]}"
        else:
            used_numbers[number] = 1
        pins.append(
            {
                "number": number,
                "name": chosen.get("label") or raw,
                "type": "bidirectional",
                "alternates": [],
            }
        )
    return pins


def board_description(doc: dict) -> str:
    identity = doc["identity"]
    parts = [f"{identity.get('vendor') or 'Generic'} {identity['name']} board"]
    mcu = doc.get("mcu") or {}
    if mcu.get("part_number"):
        parts.append(mcu["part_number"])
    return ", ".join(parts)


def board_keywords(doc: dict) -> str:
    identity = doc["identity"]
    return " ".join(
        part for part in ("STM32", identity.get("vendor"), identity.get("kind"), "board") if part
    )


def main():
    blocks = []
    emitted = 0
    skipped = 0
    with_footprint = 0
    for path in sorted(CANON_BOARDS.glob("*.json")):
        doc = load_json(path)
        pins = board_pins(doc)
        if not pins:
            skipped += 1
            continue
        slug = doc["identity"]["slug"]
        footprint = f"{LIB_NAME}:{slug}" if doc["physical"]["pads"] else ""
        fp_filters = f"{LIB_NAME}:{slug.replace('-', '?')}*" if footprint else ""
        if footprint:
            with_footprint += 1
        block, _ = base_symbol(
            symbol_name(doc),
            doc["identity"]["name"],
            pins,
            footprint,
            doc["identity"].get("url") or "",
            board_description(doc),
            board_keywords(doc),
            fp_filters,
        )
        blocks.append(block)
        emitted += 1

    KICAD_SYMBOLS.mkdir(parents=True, exist_ok=True)
    (KICAD_SYMBOLS / f"{LIB_NAME}.kicad_sym").write_text(
        symbol_library(LIB_NAME, blocks), encoding="utf-8"
    )
    print(
        f"generate_kicad_sym: {emitted} board symbols in {KICAD_SYMBOLS / f'{LIB_NAME}.kicad_sym'} "
        f"({skipped} zero-pin boards omitted, {with_footprint} paired with footprints)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
