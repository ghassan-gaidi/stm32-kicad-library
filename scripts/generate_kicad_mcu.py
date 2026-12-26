#!/usr/bin/env python3
"""Generate the STM32 MCU KiCad symbol libraries from canonical MCU documents.

Every concrete STM32 part name in the canonical data gets a
symbol in its family library (`STM32_MCU_<family>.kicad_sym`).  Package
families sharing one pinout are emitted as a parent symbol with drawing/pins
plus `extends` leaves carrying each part's properties.
"""
from __future__ import annotations

import collections
import csv
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_common import (  # noqa: E402
    base_symbol,
    concrete_variants,
    derived_symbol,
    mcu_pins,
    parent_symbol_name,
    symbol_library,
)
from pylib import CANON_MCUS, CURATED, GEN, KICAD_SYMBOLS, RAW, load_json  # noqa: E402

MANUFACTURER = "STMicroelectronics"

DEFAULT_SYMBOL_DIRS = [
    "/var/lib/flatpak/runtime/org.kicad.KiCad.Library.Symbols/x86_64/stable/active/files/symbols",
    "/usr/share/kicad/symbols",
    "~/.local/share/kicad/10.0/symbols",
]


def has_stock_symbols(path: Path) -> bool:
    return bool(
        list(path.glob("MCU_ST_STM32*.kicad_sym"))
        or list(path.glob("MCU_ST_STM32*.kicad_symdir"))
    )


def stock_symbol_dir() -> Path:
    candidates = [os.environ.get("STM32_KICAD_SYMBOLS_DIR", "")]
    candidates.append(str(RAW / "kicad-symbols"))
    candidates += DEFAULT_SYMBOL_DIRS
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate).expanduser()
        if has_stock_symbols(path):
            return path
    raise SystemExit(
        "error: stock KiCad STM32 symbol libraries not found; run scripts/fetch.sh "
        "or set STM32_KICAD_SYMBOLS_DIR"
    )


def parse_official_symbols(path: Path, result: dict[str, dict]) -> None:
    text = path.read_text(encoding="utf-8", errors="replace")
    for block in re.split(r'(?=^\t\(symbol ")', text, flags=re.M)[1:]:
        match = re.match(r'\t\(symbol "([^"]+)"', block)
        if not match:
            continue
        footprint = re.search(r'^\t\t\(property "Footprint" "([^"]*)"', block, re.M)
        datasheet = re.search(r'^\t\t\(property "Datasheet" "([^"]*)"', block, re.M)
        filters = re.search(r'^\t\t\(property "ki_fp_filters" "([^"]*)"', block, re.M)
        result[match.group(1)] = {
            "footprint": footprint.group(1) if footprint else "",
            "datasheet": datasheet.group(1) if datasheet else "",
            "filters": filters.group(1) if filters else "",
        }


def load_official_symbols() -> dict[str, dict]:
    root = stock_symbol_dir()
    result: dict[str, dict] = {}
    for path in sorted(root.glob("MCU_ST_STM32*.kicad_sym")):
        parse_official_symbols(path, result)
    for path in sorted(root.glob("MCU_ST_STM32*.kicad_symdir/*.kicad_sym")):
        parse_official_symbols(path, result)
    return result


def family_lib_name(family: str) -> str:
    suffix = family.upper()
    if suffix.startswith("STM32"):
        suffix = suffix[5:]
    suffix = suffix.replace("+", "P")
    return f"STM32_MCU_{suffix}"


def kb(value: int | None) -> str:
    if value is None:
        return "?"
    if value % 1024 == 0:
        return str(value // 1024)
    return f"{value / 1024:.1f}"


def description(doc: dict, flash_bytes: int | None) -> str:
    identity = doc["identity"]
    memory = doc["memory"]
    if flash_bytes is not None:
        flash_text = f"{kb(flash_bytes)}KB flash"
    else:
        options = sorted({value for value in memory["flash_options_bytes"] if value is not None})
        if len(options) > 1:
            flash_text = f"{kb(options[0])}-{kb(options[-1])}KB flash"
        else:
            flash_text = f"{kb(memory['flash_bytes'])}KB flash"
    core = (identity.get("core") or "STM32").replace("ARM", "Arm", 1)
    freq = identity.get("frequency_mhz")
    freq_text = f"{freq:g} MHz" if isinstance(freq, (int, float)) else ""
    parts = [
        f"STMicroelectronics {core} MCU",
        flash_text,
        f"{kb(memory['ram_bytes'])}KB RAM",
        freq_text,
        identity.get("package") or "",
        identity.get("line") or "",
    ]
    return ", ".join(part for part in parts if part)


def keywords(doc: dict) -> str:
    identity = doc["identity"]
    core = (identity.get("core") or "").replace("ARM", "Arm", 1)
    return " ".join(
        part for part in (core, identity.get("family"), identity.get("line"), "STM32", "MCU") if part
    )


def build_package_map(
    docs: list[dict], official: dict[str, dict]
) -> dict[str, tuple[str, str]]:
    counters: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for doc in docs:
        package = doc["identity"].get("package")
        if not package:
            continue
        ref = doc["identity"].get("st_ref_name") or doc["identity"]["part_number"]
        for name, _ in concrete_variants(ref):
            entry = official.get(name)
            if entry and entry["footprint"]:
                counters[package][(entry["footprint"], entry.get("filters", ""))] += 1
    result: dict[str, tuple[str, str]] = {}
    for package, counter in counters.items():
        footprints = {footprint for footprint, _ in counter}
        if len(footprints) != 1:
            continue
        footprint = next(iter(footprints))
        filters = collections.Counter(
            {filters: count for (fp, filters), count in counter.items() if fp == footprint}
        )
        result[package] = (footprint, filters.most_common(1)[0][0])
    return result


def load_curated_package_map() -> dict[str, tuple[str, str]]:
    path = CURATED / "package_footprints.json"
    if not path.exists():
        return {}
    data = load_json(path)
    return {
        package: (entry["footprint"], entry.get("filters", ""))
        for package, entry in data.get("mappings", {}).items()
    }


def map_part(
    name: str,
    package: str | None,
    official: dict[str, dict],
    package_map: dict[str, tuple[str, str]],
    curated_package_map: dict[str, tuple[str, str]],
):
    entry = official.get(name)
    if entry and entry["footprint"]:
        footprint = entry["footprint"]
        filters = entry.get("filters", "")
        source = "official_symbol"
    elif package and package in curated_package_map:
        footprint, filters = curated_package_map[package]
        source = "curated_package"
    elif package and package in package_map:
        footprint, filters = package_map[package]
        source = "package_unique"
    else:
        footprint = ""
        filters = ""
        source = "unmapped"
    datasheet = entry["datasheet"] if entry else ""
    return footprint, datasheet, source, filters


def main():
    docs = [load_json(path) for path in sorted(CANON_MCUS.glob("*.json"))]
    official = load_official_symbols()
    package_map = build_package_map(docs, official)
    curated_package_map = load_curated_package_map()

    libraries: dict[str, list[str]] = collections.defaultdict(list)
    mapping_rows = []
    counts = collections.Counter()
    leaf_counts = collections.Counter()

    for doc in sorted(docs, key=lambda item: item["identity"]["part_number"]):
        ref = doc["identity"].get("st_ref_name") or doc["identity"]["part_number"]
        family = doc["identity"].get("family") or "OTHER"
        lib = family_lib_name(family)
        variants = concrete_variants(ref)
        pins = mcu_pins(doc)
        desc_keywords = keywords(doc)

        if len(variants) == 1:
            name = variants[0][0]
            package = doc["identity"].get("package")
            footprint, datasheet, source, filters = map_part(
                name, package, official, package_map, curated_package_map
            )
            block, _ = base_symbol(
                name,
                name,
                pins,
                footprint,
                datasheet,
                description(doc, doc["memory"]["flash_bytes"]),
                desc_keywords,
                filters,
                MANUFACTURER,
                name,
            )
            libraries[lib].append(block)
            counts[lib] += 1
            leaf_counts[lib] += 1
            mapping_rows.append((name, family, package, footprint, source, bool(datasheet)))
            continue

        parent = parent_symbol_name(ref)
        leaves = []
        for name, index in variants:
            package = doc["identity"].get("package")
            footprint, datasheet, source, filters = map_part(
                name, package, official, package_map, curated_package_map
            )
            options = doc["memory"]["flash_options_bytes"]
            flash = options[index] if len(options) == len(variants) else doc["memory"]["flash_bytes"]
            leaves.append(
                {
                    "name": name,
                    "footprint": footprint,
                    "datasheet": datasheet,
                    "filters": filters,
                    "flash": flash,
                    "source": source,
                    "package": package,
                    "family": family,
                }
            )
        footprints = {leaf["footprint"] for leaf in leaves}
        datasheets = {leaf["datasheet"] for leaf in leaves}
        filters_set = {leaf["filters"] for leaf in leaves}
        parent_footprint = next(iter(footprints)) if len(footprints) == 1 and next(iter(footprints)) else ""
        parent_datasheet = next(iter(datasheets)) if len(datasheets) == 1 and next(iter(datasheets)) else ""
        parent_filters = next(iter(filters_set)) if len(filters_set) == 1 and next(iter(filters_set)) else ""
        parent_block, layout = base_symbol(
            parent,
            parent,
            pins,
            parent_footprint,
            parent_datasheet,
            description(doc, None),
            desc_keywords,
            parent_filters,
            MANUFACTURER,
        )
        libraries[lib].append(parent_block)
        counts[lib] += 1
        for leaf in leaves:
            block = derived_symbol(
                leaf["name"],
                parent,
                leaf["footprint"],
                leaf["datasheet"],
                description(doc, leaf["flash"]),
                desc_keywords,
                layout,
                leaf["filters"],
                MANUFACTURER,
                leaf["name"],
            )
            libraries[lib].append(block)
            counts[lib] += 1
            leaf_counts[lib] += 1
            mapping_rows.append(
                (
                    leaf["name"],
                    leaf["family"],
                    leaf["package"],
                    leaf["footprint"],
                    leaf["source"],
                    bool(leaf["datasheet"]),
                )
            )

    KICAD_SYMBOLS.mkdir(parents=True, exist_ok=True)
    for old in KICAD_SYMBOLS.glob("STM32_MCU_*.kicad_sym"):
        old.unlink()
    for lib, blocks in sorted(libraries.items()):
        (KICAD_SYMBOLS / f"{lib}.kicad_sym").write_text(symbol_library(lib, blocks), encoding="utf-8")

    GEN.mkdir(parents=True, exist_ok=True)
    with (GEN / "footprint_mapping.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["symbol", "family", "package", "footprint", "source", "datasheet"])
        for row in sorted(mapping_rows):
            writer.writerow([row[0], row[1], row[2], row[3], row[4], "yes" if row[5] else ""])
    with (GEN / "unmatched_footprints.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["symbol", "family", "package"])
        for row in sorted(mapping_rows):
            if not row[3]:
                writer.writerow([row[0], row[1], row[2]])

    total_entries = sum(counts.values())
    total_leaves = sum(leaf_counts.values())
    sources = collections.Counter(row[4] for row in mapping_rows)
    print(
        f"generate_kicad_mcu: {total_leaves} concrete symbols in {len(libraries)} libraries "
        f"({total_entries - total_leaves} shared parents, {total_entries} entries)"
    )
    print(
        f"  footprint mapping: official={sources['official_symbol']} curated={sources['curated_package']} "
        f"package={sources['package_unique']} unmapped={sources['unmapped']} "
        "(see gen/footprint_mapping.csv, gen/unmatched_footprints.csv)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
