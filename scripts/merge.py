#!/usr/bin/env python3
"""Merge normalized sources into canonical boards/MCUs and conflicts.csv.

Precedence (fixed by the plan):
  ST open_pin_data (pins, AF) > modm-devices (families absent from ST) >
  Arduino names > PlatformIO metadata > KiCad physical > curated vendor data

ST board documents come from .ioc files; PlatformIO supplies board metadata,
Arduino supplies pin names for third-party cards, and piit79 KiCad supplies the
only available physical geometry (Batch 1 cards). Disagreements are appended to
data/canonical/conflicts.csv instead of silently overwritten.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pylib import (  # noqa: E402
    CANON_BOARDS,
    CANON_MCUS,
    CANONICAL,
    CURATED,
    NORMALIZED,
    load_json,
    normalize_part_number,
    provenance,
    slugify,
    write_json,
)

ST_SRC = "STM32_open_pin_data"
PIO_SRC = "platform-ststm32"
ARDUINO_SRC = "Arduino_Core_STM32"
KICAD_SRC = "Kicad-STM32"

POWER_NAMES = {
    "VCC", "VDD", "VDDA", "VSS", "VSSA", "GND", "3V3", "3.3V", "5V", "5", "VBAT",
    "VIN", "VBUS", "+5V", "+3V3", "AGND", "PGND", "VREF", "VREF+", "VREF-",
    "VB", "VBAT_PIN", "+3.3V", "GNDA", "VDDA", "AVDD", "AGND", "E5V", "U5V", "VLCD", "AREF",
}

BATCH1_KEYWORDS = ("blackpill", "bluepill", "maple", "olimex", "weact")


def alnum(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def load_canonical_mcus():
    docs = {}
    alias_map = {}
    for path in sorted(CANON_MCUS.glob("*.json")):
        doc = load_json(path)
        docs[doc["identity"]["part_number"]] = doc
        for alias in doc["identity"]["part_aliases"]:
            alias_map.setdefault(alias, []).append(doc)
    return docs, alias_map


def resolve_mcu(raw, alias_map):
    """Resolve a marketing part (e.g. STM32F103C8T6) to a package document."""
    if not raw:
        return None
    part = normalize_part_number(raw)
    candidates = None
    for prefix in (part, part[:-1], part[:-2], part[:-3]):
        if prefix in alias_map:
            candidates = alias_map[prefix]
            break
    if not candidates:
        return None

    # ST's package letter precedes the temperature code: ...C8T6 is LQFP,
    # ...C8U6 is UFQFPN. Prefer the matching ST ref-name suffix.
    hint = str(raw).strip().upper()[-2:-1]
    if hint in {"T", "U", "H", "Y"}:
        for candidate in candidates:
            ref = (candidate["identity"].get("st_ref_name") or "").upper()
            if ref.endswith(f"{hint}X"):
                return candidate
    return candidates[0]


def board_kind_from_id(board_id: str, name: str):
    lowered = f"{board_id} {name}".lower()
    if "nucleo" in lowered:
        return "nucleo"
    if "discovery" in lowered:
        return "discovery"
    if "eval" in lowered:
        return "evaluation"
    if "expansion" in lowered:
        return "expansion"
    return "st_board"


def add_unique(boards, doc):
    """Insert a board, disambiguating display-name collisions by board id."""
    slug = doc["identity"]["slug"]
    if slug in boards:
        variant = doc["identity"]["variants"][0] if doc["identity"]["variants"] else ""
        slug = slugify(f"{doc['identity']['name']} {variant}")
    base = slug
    counter = 2
    while slug in boards:
        slug = f"{base}-{counter}"
        counter += 1
    doc["identity"]["slug"] = slug
    boards[slug] = doc


def empty_physical():
    return {
        "outline_mm": None,
        "thickness_mm": None,
        "mounting_holes": [],
        "source": None,
        "pads": None,
    }


def board_doc(name, vendor, kind, batch, mcu_doc, raw_mcu, src):
    return {
        "schema_version": "1.0",
        "identity": {
            "name": name,
            "slug": slugify(name),
            "vendor": vendor,
            "family": None,
            "kind": kind,
            "batch": batch,
            "url": None,
            "source": src,
            "variants": [],
        },
        "mcu": {
            "part_number": mcu_doc["identity"]["part_number"] if mcu_doc else (normalize_part_number(raw_mcu) if raw_mcu else None),
            "family": mcu_doc["identity"]["family"] if mcu_doc else None,
            "package": mcu_doc["identity"]["package"] if mcu_doc else None,
            "flash_bytes": mcu_doc["memory"]["flash_bytes"] if mcu_doc else None,
            "ram_bytes": mcu_doc["memory"]["ram_bytes"] if mcu_doc else None,
            "f_cpu_hz": None,
        },
        "headers": [],
        "used_pins": [],
        "onboard": {"leds": [], "buttons": [], "crystals": [], "debugger": None},
        "physical": empty_physical(),
        "provenance": {
            "identity": provenance(src),
            "mcu": provenance(src),
            "headers": {"source": None, "commit": None, "license": None},
            "used_pins": {"source": None, "commit": None, "license": None},
            "onboard": {"source": None, "commit": None, "license": None},
            "physical": {"source": None, "commit": None, "license": None},
        },
        "licenses": {"data": [], "physical": None},
    }


def merge_st_variant_duplicates(boards):
    by_name = {doc["identity"]["name"]: doc for doc in boards.values()}
    removed = []
    for key, doc in list(boards.items()):
        name = doc["identity"]["name"]
        base = re.sub(r"\d$", "", name)
        if base == name or base not in by_name:
            continue
        parent = by_name[base]
        parent["identity"]["variants"].extend(doc["identity"].get("variants", []))
        known = {(p["pin"], p["label"]) for p in parent["used_pins"]}
        for pin in doc["used_pins"]:
            if (pin["pin"], pin["label"]) not in known:
                parent["used_pins"].append(pin)
        for field in ("leds", "buttons"):
            existing = {part["name"] for part in parent["onboard"][field]}
            for part in doc["onboard"][field]:
                if part["name"] not in existing:
                    parent["onboard"][field].append(part)
        removed.append(key)
    for key in removed:
        del boards[key]
    return len(removed)


def kicad_match(board_name, vendor, kicad):
    lowered = board_name.lower()
    for key, footprint in kicad["footprints"].items():
        key_lower = key.lower()
        if footprint.get("kind") == "module":
            tokens = [token for token in key_lower.split() if token]
            if tokens and all(token in lowered for token in tokens):
                return key
        elif "weact" in key_lower:
            # WeAct's 40-pin layout applies to its BlackPill boards only,
            # not to every WeAct product.
            if "blackpill" in lowered:
                return key
        elif key_lower in {"bluepill", "blackpill"} and key_lower in lowered:
            return key
    return None


def build_headers_from_kicad(footprint, symbol, arduino_pins, af_map):
    pins_by_number = symbol["pins"] if symbol else {}
    arduino_by_name = {name: pin for pin, name in arduino_pins.items()}
    pads = footprint["pads"]
    columns = {}
    for pad in pads:
        columns.setdefault(round(pad["x"], 2), []).append(pad)

    headers = []
    for index, x in enumerate(sorted(columns), start=1):
        header_pins = []
        for pad in sorted(columns[x], key=lambda item: item["y"]):
            number = pad["number"]
            pn = pins_by_number.get(str(number))
            mcu_pin = None
            names = [pn] if pn else []
            if pn:
                if re.match(r"^P[A-Z]\d+$", pn):
                    mcu_pin = pn
                if pn in arduino_pins:
                    mcu_pin = pn
                    names.append(f"arduino:{arduino_pins[pn]}")
                else:
                    for token in re.split(r"[/\s]+", pn):
                        if token in arduino_by_name:
                            mcu_pin = arduino_by_name[token]
                            names.append(f"arduino:{token}")
                            break
                if mcu_pin and mcu_pin != pn:
                    names.append(f"mcu:{mcu_pin}")
            power = bool(pn and pn.upper() in POWER_NAMES)
            header_pins.append(
                {
                    "position": number,
                    "pn": pn,
                    "mcu_pin": mcu_pin,
                    "names": names,
                    "power": power,
                    "af": af_map.get(mcu_pin, []) if mcu_pin else [],
                }
            )
        headers.append({"name": f"J{index}", "pins": header_pins})
    return headers


def load_curated():
    """Vendor-derived header/physical data (manual tier, below KiCad in precedence)."""
    return {path.stem: load_json(path) for path in sorted(CURATED.glob("*.json"))}


def build_headers_from_curated(curated, arduino_pins, af_map):
    arduino_by_name = {name: pin for pin, name in arduino_pins.items()}
    headers = []
    for header in curated["headers"]:
        pins = []
        for entry in header["pins"]:
            pn = entry["pn"]
            names = [pn] if pn else []
            names += [alt for alt in entry.get("names", []) if alt not in names]
            mcu_pin = entry.get("mcu_pin")
            if pn and not mcu_pin:
                match = re.match(r"^(P[A-K]\d+)(?:_|$)", pn)
                if match:
                    mcu_pin = match.group(1)
            if pn:
                for token in re.split(r"[/_\s]+", pn):
                    if token in arduino_by_name:
                        mcu_pin = arduino_by_name[token]
                        names.append(f"arduino:{token}")
                        break
                if mcu_pin and mcu_pin != pn:
                    names.append(f"mcu:{mcu_pin}")
            pins.append(
                {
                    "position": entry["position"],
                    "pn": pn,
                    "mcu_pin": mcu_pin,
                    "names": names,
                    "power": bool(pn and pn.upper() in POWER_NAMES),
                    "af": af_map.get(mcu_pin, []) if mcu_pin else [],
                }
            )
        headers.append({"name": header["name"], "pins": pins})
    return headers


def reset_curated(doc, curated):
    """Undo an earlier curated application so changed curated files are applied again.

    merge.py seeds each board from the existing canonical file, so data that came from a
    curated source in an earlier run must be cleared before the current curated file is applied.
    """
    names = {curated["source"]["name"]}
    if "physical_source" in curated:
        names.add(curated["physical_source"]["name"])
    if doc["provenance"]["headers"]["source"] == curated["source"]["name"]:
        doc["headers"] = []
        doc["provenance"]["headers"] = {"source": None, "commit": None, "license": None}
        doc["licenses"]["data"] = [entry for entry in doc["licenses"]["data"] if curated["source"]["name"] not in entry]
    if doc["provenance"]["physical"]["source"] in names:
        doc["physical"] = empty_physical()
        doc["provenance"]["physical"] = {"source": None, "commit": None, "license": None}
        doc["licenses"]["physical"] = None


def apply_curated(doc, curated, arduino_pins, af_map):
    src = curated["source"]
    stamp = {"source": src["name"], "commit": src["commit"], "license": src["license"]}
    doc["headers"] = build_headers_from_curated(curated, arduino_pins, af_map)
    doc["provenance"]["headers"] = dict(stamp)
    doc["licenses"]["data"].append(f"{src['license']} ({src['name']})")
    physical = curated.get("physical")
    if physical:
        doc["physical"] = {
            "outline_mm": physical["outline_mm"],
            "thickness_mm": None,
            "mounting_holes": physical["mounting_holes"],
            "source": physical["source"],
            "pads": physical["pads"],
        }
        psrc = curated.get("physical_source", src)
        doc["provenance"]["physical"] = {"source": psrc["name"], "commit": psrc["commit"], "license": psrc["license"]}
        doc["licenses"]["physical"] = psrc["license"]


def af_for_board(mcu_doc):
    if not mcu_doc:
        return {}
    return mcu_doc.get("af") or {}


def main():
    NORMALIZED.mkdir(parents=True, exist_ok=True)
    CANON_BOARDS.mkdir(parents=True, exist_ok=True)

    mcus, alias_map = load_canonical_mcus()
    platformio = load_json(NORMALIZED / "platformio.json")["boards"]
    arduino = load_json(NORMALIZED / "arduino.json")
    kicad = load_json(NORMALIZED / "kicad.json")

    boards = {}
    for path in sorted(CANON_BOARDS.glob("*.json")):
        doc = load_json(path)
        # Only consume fresh ST .ioc output. Re-running merge must not ingest
        # its own previously generated third-party boards.
        if doc["identity"]["source"] != "ioc":
            continue
        boards[doc["identity"]["slug"]] = doc

    removed = merge_st_variant_duplicates(boards)

    pio_st = {board_id: board for board_id, board in platformio.items() if board["is_st"]}
    pio_by_key = {alnum(board["name"]): board for board in pio_st.values()}
    pio_by_key.update({alnum(board_id): board for board_id, board in pio_st.items()})

    matched_pio = set()
    conflicts = []

    # ---- enrich ST boards -------------------------------------------------
    for doc in boards.values():
        stem = doc["mcu"]["part_number"]
        mcu_doc = mcus.get(stem) if stem else None
        if mcu_doc is None and stem:
            mcu_doc = resolve_mcu(stem, alias_map)
        if mcu_doc:
            doc["mcu"]["part_number"] = mcu_doc["identity"]["part_number"]
            doc["mcu"]["family"] = mcu_doc["identity"]["family"]
            doc["mcu"]["package"] = mcu_doc["identity"]["package"]
            doc["mcu"]["flash_bytes"] = mcu_doc["memory"]["flash_bytes"]
            doc["mcu"]["ram_bytes"] = mcu_doc["memory"]["ram_bytes"]
            af = af_for_board(mcu_doc)
            doc["provenance"]["mcu"] = {
                "source": ST_SRC,
                "commit": mcu_doc["provenance"]["identity"]["commit"],
                "license": "BSD-3-Clause",
            }
            if af:
                doc["provenance"]["af"] = dict(mcu_doc["provenance"]["af"])
            for pin in doc["used_pins"]:
                pin["af"] = af.get(pin["pin"].split("-")[0], [])

        board_key = alnum(doc["identity"]["name"])
        pio = pio_by_key.get(board_key)
        if pio:
            matched_pio.add(pio["id"])
            doc["mcu"]["f_cpu_hz"] = pio["f_cpu_hz"]
            doc["identity"]["url"] = pio["url"]
            doc["mcu"]["flash_bytes"] = doc["mcu"]["flash_bytes"] or pio["flash_bytes"]
            doc["mcu"]["ram_bytes"] = doc["mcu"]["ram_bytes"] or pio["ram_bytes"]
            if pio["flash_bytes"] and mcu_doc and mcu_doc["memory"]["flash_bytes"]:
                if pio["flash_bytes"] != mcu_doc["memory"]["flash_bytes"]:
                    conflicts.append(
                        (f"{doc['identity']['slug']}.mcu.flash_bytes", ST_SRC, mcu_doc["memory"]["flash_bytes"], PIO_SRC, pio["flash_bytes"], ST_SRC, "ST package flash vs board upload maximum")
                    )
            if pio["ram_bytes"] and mcu_doc and mcu_doc["memory"]["ram_bytes"]:
                if pio["ram_bytes"] != mcu_doc["memory"]["ram_bytes"]:
                    conflicts.append(
                        (f"{doc['identity']['slug']}.mcu.ram_bytes", ST_SRC, mcu_doc["memory"]["ram_bytes"], PIO_SRC, pio["ram_bytes"], ST_SRC, "ST package RAM vs board upload maximum")
                    )

    # ---- unmatched PlatformIO ST boards -----------------------------------
    for board_id, pio in sorted(pio_st.items()):
        if board_id in matched_pio:
            continue
        kind = board_kind_from_id(board_id, pio["name"])
        mcu_doc = resolve_mcu(pio["mcu"], alias_map)
        doc = board_doc(pio["name"], pio["vendor"], kind, 2 if kind == "nucleo" else 3, mcu_doc, pio["mcu"], PIO_SRC)
        doc["identity"]["url"] = pio["url"]
        doc["identity"]["variants"] = [board_id]
        doc["mcu"]["f_cpu_hz"] = pio["f_cpu_hz"]
        doc["mcu"]["flash_bytes"] = doc["mcu"]["flash_bytes"] or pio["flash_bytes"]
        doc["mcu"]["ram_bytes"] = doc["mcu"]["ram_bytes"] or pio["ram_bytes"]
        doc["licenses"]["data"] = ["Apache-2.0"]
        add_unique(boards, doc)

    # ---- third-party cards ------------------------------------------------
    curated_docs = load_curated()
    for board_id, pio in sorted(platformio.items()):
        if pio["is_st"]:
            continue
        kind = "third_party"
        batch = 1 if any(key in f"{board_id} {pio['name']}".lower() for key in BATCH1_KEYWORDS) else 4
        mcu_doc = resolve_mcu(pio["mcu"], alias_map)
        doc = board_doc(pio["name"], pio["vendor"], kind, batch, mcu_doc, pio["mcu"], PIO_SRC)
        doc["identity"]["variants"] = [board_id]
        doc["identity"]["url"] = pio["url"]
        doc["mcu"]["f_cpu_hz"] = pio["f_cpu_hz"]
        doc["mcu"]["flash_bytes"] = doc["mcu"]["flash_bytes"] or pio["flash_bytes"]
        doc["mcu"]["ram_bytes"] = doc["mcu"]["ram_bytes"] or pio["ram_bytes"]
        doc["licenses"]["data"] = ["Apache-2.0"]

        variant = arduino["variants"].get(pio.get("variant") or "", {})
        arduino_pins = variant.get("pins", {})
        af = af_for_board(mcu_doc)
        if af:
            doc["provenance"]["af"] = dict(mcu_doc["provenance"]["af"])

        key = kicad_match(pio["name"], pio["vendor"], kicad)
        if key:
            footprint = kicad["footprints"][key]
            symbol = kicad["symbols"].get(key)
            if footprint["pads"]:
                doc["headers"] = build_headers_from_kicad(footprint, symbol, arduino_pins, af)
                doc["physical"] = {
                    "outline_mm": footprint["outline_mm"],
                    "thickness_mm": None,
                    "mounting_holes": [],
                    "source": "kicad_footprint",
                    "pads": [
                        {**pad, "pitch_mm": footprint["pitch_mm"]}
                        for pad in footprint["pads"]
                    ],
                    "models": footprint["models"],
                }
                fp_source = footprint.get("source", KICAD_SRC)
                fp_license = footprint.get("license")
                doc["provenance"]["headers"] = {
                    "source": fp_source,
                    "commit": footprint.get("commit"),
                    "license": fp_license,
                }
                doc["provenance"]["physical"] = {
                    "source": fp_source,
                    "commit": footprint.get("commit"),
                    "license": fp_license,
                }
                doc["licenses"]["physical"] = fp_license or "none stated (Kicad-STM32)"
                doc["licenses"]["data"].append(
                    f"{fp_license} ({fp_source})" if fp_license else "none stated (Kicad-STM32)"
                )

        curated = curated_docs.get(doc["identity"]["slug"])
        if curated:
            reset_curated(doc, curated)
        if curated and not doc["headers"]:
            apply_curated(doc, curated, arduino_pins, af)

        # Arduino pin-name provenance when a variant was matched.
        if arduino_pins and doc["headers"]:
            doc["provenance"]["arduino"] = {
                "source": ARDUINO_SRC,
                "commit": arduino["commit"],
                "license": "BSD-3-Clause (per-file)",
            }
            doc["licenses"]["data"].append("BSD-3-Clause (STM32duino)")

        if mcu_doc and pio["flash_bytes"] and mcu_doc["memory"]["flash_bytes"]:
            if pio["flash_bytes"] != mcu_doc["memory"]["flash_bytes"]:
                conflicts.append(
                    (f"{doc['identity']['slug']}.mcu.flash_bytes", ST_SRC, mcu_doc["memory"]["flash_bytes"], PIO_SRC, pio["flash_bytes"], ST_SRC, "ST package flash vs board metadata")
                )
        if mcu_doc and pio["ram_bytes"] and mcu_doc["memory"]["ram_bytes"]:
            if pio["ram_bytes"] != mcu_doc["memory"]["ram_bytes"]:
                conflicts.append(
                    (f"{doc['identity']['slug']}.mcu.ram_bytes", ST_SRC, mcu_doc["memory"]["ram_bytes"], PIO_SRC, pio["ram_bytes"], ST_SRC, "ST package RAM vs board metadata")
                )

        add_unique(boards, doc)

    # ---- curated vendor data for boards outside the third-party loop ------
    for slug, curated in curated_docs.items():
        doc = boards.get(slug)
        if not doc or doc["identity"]["kind"] == "third_party":
            continue
        reset_curated(doc, curated)
        if doc["headers"]:
            continue
        mcu_doc = mcus.get(doc["mcu"]["part_number"])
        af = af_for_board(mcu_doc)
        apply_curated(doc, curated, {}, af)

    # ---- conflict: Arduino upload size vs PlatformIO ---------------------
    arduino_by_name = {alnum(board.get("name") or ""): board for board in arduino["boards"].values()}
    for board_id, pio in platformio.items():
        if not pio["is_st"]:
            continue
        entry = arduino_by_name.get(alnum(pio["name"]))
        if not entry or not entry.get("max_size") or not pio["flash_bytes"]:
            continue
        try:
            arduino_size = int(str(entry["max_size"]).strip())
        except ValueError:
            continue
        if arduino_size != pio["flash_bytes"]:
            conflicts.append(
                (f"{slugify(pio['name'])}.mcu.flash_bytes", ARDUINO_SRC, arduino_size, PIO_SRC, pio["flash_bytes"], PIO_SRC, "Arduino upload maximum vs PlatformIO maximum_size")
            )

    # ---- write MCU documents (AF already attached by the parsers) -------
    for part, doc in mcus.items():
        write_json(CANON_MCUS / f"{part}.json", doc)

    # ---- write boards deterministically ----------------------------------
    for old in CANON_BOARDS.glob("*.json"):
        old.unlink()
    for slug in sorted(boards):
        write_json(CANON_BOARDS / f"{slug}.json", boards[slug])

    with (CANONICAL / "conflicts.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["field", "source_a", "value_a", "source_b", "value_b", "winner", "note"])
        for row in sorted(conflicts):
            writer.writerow(row)

    modm = load_json(NORMALIZED / "modm.json")
    union = set(modm["valid_devices"])
    for doc in mcus.values():
        union.add(doc["identity"]["part_number"])
        union.update(doc["identity"]["part_aliases"])
    write_json(
        CANONICAL / "index.json",
        {
            "boards": len(boards),
            "boards_by_batch": {
                str(batch): sum(1 for doc in boards.values() if doc["identity"]["batch"] == batch)
                for batch in range(0, 6)
            },
            "boards_by_kind": {
                kind: sum(1 for doc in boards.values() if doc["identity"]["kind"] == kind)
                for kind in sorted({doc["identity"]["kind"] for doc in boards.values()})
            },
            "mcu_documents": len(mcus),
            "mcu_union": len(union),
            "conflicts": len(conflicts),
            "merged_variant_duplicates": removed,
        },
    )

    print(
        f"merge: {len(boards)} boards ({removed} duplicate .ioc variants merged), "
        f"{len(mcus)} MCU documents, {len(union)} MCU union, {len(conflicts)} conflicts"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
