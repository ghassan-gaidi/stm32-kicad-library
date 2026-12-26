#!/usr/bin/env python3
"""Write gen/summary.md and gen/missing_dims.csv."""
from __future__ import annotations

import collections
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_common import concrete_variants  # noqa: E402
from pylib import CANON_BOARDS, CANON_MCUS, CANONICAL, GEN, load_json  # noqa: E402


def main():
    GEN.mkdir(parents=True, exist_ok=True)
    index = load_json(CANONICAL / "index.json")
    boards = [load_json(path) for path in sorted(CANON_BOARDS.glob("*.json"))]
    mcus = [load_json(path) for path in sorted(CANON_MCUS.glob("*.json"))]

    rows = []
    with_pins = 0
    with_headers = 0
    with_outline = 0
    with_pads = 0
    footprints_with_outline = 0
    batches = collections.Counter()
    for doc in boards:
        identity = doc["identity"]
        physical = doc["physical"]
        batch = identity["batch"]
        batches[batch] += 1
        has_outline = bool(physical["outline_mm"])
        has_pads = bool(physical["pads"])
        has_headers = bool(doc["headers"])
        has_pins = has_headers or any(not pin["pin"].startswith("VP_") for pin in doc["used_pins"])
        with_outline += has_outline
        with_pads += has_pads
        footprints_with_outline += has_pads and has_outline
        with_headers += has_headers
        with_pins += has_pins
        rows.append(
            {
                "board": identity["name"],
                "slug": identity["slug"],
                "batch": batch,
                "kind": identity["kind"],
                "vendor": identity["vendor"],
                "mcu": (doc.get("mcu") or {}).get("part_number") or "",
                "outline_mm": (
                    f"{physical['outline_mm']['width']}x{physical['outline_mm']['height']}"
                    if has_outline
                    else ""
                ),
                "physical_source": physical["source"] or "",
                "headers": len(doc["headers"]),
                "symbol": "yes" if has_pins else "",
                "footprint": "yes" if has_pads else "",
                "status": (
                    ""
                    if has_pads and has_outline
                    else "outline_unknown"
                    if has_pads
                    else "pads_unknown"
                    if has_outline
                    else "footprint_unknown"
                ),
            }
        )

    with (GEN / "missing_dims.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "board",
                "slug",
                "batch",
                "kind",
                "vendor",
                "mcu",
                "outline_mm",
                "physical_source",
                "headers",
                "symbol",
                "footprint",
                "status",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    concrete = set()
    parents = set()
    for doc in mcus:
        ref = doc["identity"].get("st_ref_name") or doc["identity"]["part_number"]
        variants = concrete_variants(ref)
        concrete.update(name for name, _ in variants)
        if len(variants) > 1:
            match = re.match(r"^(.*?)\(([^)]*)\)(.*)$", ref)
            if match:
                parents.add(f"{match.group(1)}_{match.group(2)}_{match.group(3)}")
    families = sorted({doc["identity"]["family"] for doc in mcus if doc["identity"].get("family")})

    f1_docs = [
        doc for doc in mcus if doc["identity"].get("family") == "STM32F1" and doc.get("afio_remap")
    ]
    f1_fields = f1_docs[0]["afio_remap"]["fields"] if f1_docs else []

    mapping = collections.Counter()
    datasheets = 0
    if (GEN / "footprint_mapping.csv").exists():
        with (GEN / "footprint_mapping.csv").open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                mapping[row["source"]] += 1
                datasheets += bool(row["datasheet"])

    conflicts = []
    conflict_path = CANONICAL / "conflicts.csv"
    if conflict_path.exists():
        with conflict_path.open(newline="", encoding="utf-8") as fh:
            conflicts = list(csv.DictReader(fh))

    lines = [
        "# STM32 KiCad library — build summary",
        "",
        f"- Boards (canonical): **{len(boards)}**",
        f"- Board symbols (boards with real pin data): **{with_pins}** ({with_headers} header-mapped)",
        f"- Board footprints (measured pads): **{with_pads}** ({footprints_with_outline} with measured outline, {with_pads - footprints_with_outline} pads-only)",
        f"- MCU family libraries: **{len(families)}**",
        f"- Concrete MCU symbols: **{len(concrete)}** ({len(parents)} shared parent symbols)",
        f"- MCU documents: **{index['mcu_documents']}**",
        f"- MCU union (ST aliases + modm devices): **{index['mcu_union']}**",
        f"- Logged conflicts: **{len(conflicts)}**",
        f"- MCU footprint mapping: official symbols **{mapping['official_symbol']}**, curated package **{mapping['curated_package']}**, unique package match **{mapping['package_unique']}**, unmapped **{mapping['unmapped']}**",
        f"- MCU symbols with ST datasheet URL: **{datasheets}**",
        f"- STM32F1 AFIO remap fields: **{len(f1_fields)}** across **{len(f1_docs)}** MCU documents",
        "",
        "## Boards by batch",
        "",
        "| Batch | Boards |",
        "|---|---|",
    ]
    for batch in sorted(batches):
        lines.append(f"| {batch} | {batches[batch]} |")
    lines += ["", "## Boards by kind", "", "| Kind | Boards |", "|---|---|"]
    for kind, count in sorted(index["boards_by_kind"].items()):
        lines.append(f"| {kind} | {count} |")
    lines += [
        "",
        "## Known gaps",
        "",
        "- Boards with no pin data are omitted from `STM32_Boards.kicad_sym` rather than emitted as stubs.",
        "- Footprints are emitted only where measured pad coordinates exist (`kicad/footprints/STM32_Boards.pretty`);",
        "  the measured board outline is drawn on `Edge.Cuts` where available (pads-only footprints omit it).",
        "  Boards without pad data leave the symbol `Footprint` property blank and are listed in `gen/missing_dims.csv`.",
        "- MCU symbols without a matching stock KiCad footprint (official symbol name, curated package map or unique package match)",
        "  leave the `Footprint` property blank and are listed in `gen/unmatched_footprints.csv`.",
        "- ST datasheet URLs come from matching official KiCad STM32 symbols; unmatched parts leave `Datasheet` blank.",
        "- F1 parts use legacy AFIO remapping and have no numeric AF numbers in ST GPIO XML; their AFIO_MAPR/AFIO_MAPR2 remap fields are attached separately (see `gen/f1_remap.md`).",
        "- STM32C5/G5/H7P pins, packages, memory and AF numbers come from modm-devices (MPL-2.0).",
        "",
        "## Conflicts",
        "",
    ]
    if conflicts:
        lines.append("| Field | Source A | Value A | Source B | Value B | Winner |")
        lines.append("|---|---|---|---|---|---|")
        for row in conflicts[:20]:
            lines.append(
                f"| {row['field']} | {row['source_a']} | {row['value_a']} | {row['source_b']} | {row['value_b']} | {row['winner']} |"
            )
        if len(conflicts) > 20:
            lines.append(f"| ... | | | | | ({len(conflicts) - 20} more in conflicts.csv) |")
    else:
        lines.append("_No conflicts recorded._")

    (GEN / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    if f1_docs:
        remap = f1_docs[0]["afio_remap"]
        source = remap["source"]
        remap_lines = [
            "# STM32F1 AFIO remap map",
            "",
            f"- Source: [{source['name']}]({source['url']}) ({source['commit']})",
            f"- License: {source['license']}",
            f"- Attached to: {len(f1_docs)} canonical STM32F1 MCU documents",
            "",
            "## Registers",
            "",
            "| Register | Offset | Reset |",
            "|---|---|---|",
        ]
        for register in remap["registers"]:
            remap_lines.append(f"| {register['name']} | {register['offset']} | {register['reset']} |")
        remap_lines += ["", "## Remap fields", ""]
        for field in remap["fields"]:
            remap_lines.append(f"### {field['name']}")
            remap_lines.append("")
            remap_lines.append(
                f"{field['register']} offset {field['offset']}, bits {field['bits']} "
                f"({field['width']} bit{'s' if field['width'] != 1 else ''})"
            )
            remap_lines.append("")
            remap_lines.append(f"Scope: {field['scope']}")
            if field.get("notes"):
                remap_lines.append("")
                remap_lines.append(f"Note: {field['notes']}")
            remap_lines.append("")
            for value in field["values"]:
                bits = f"- `{value['value']}` {value['label']}"
                if value.get("pins"):
                    pins = ", ".join(
                        f"{pin}={'/'.join(signals)}"
                        for pin, signals in value["pins"].items()
                    )
                    bits += f": {pins}"
                if value.get("targets"):
                    targets = ", ".join(
                        f"{key}={target}" for key, target in value["targets"].items()
                    )
                    bits += f": {targets}"
                if value.get("notes"):
                    bits += f" ({value['notes']})"
                remap_lines.append(bits)
            remap_lines.append("")
        (GEN / "f1_remap.md").write_text("\n".join(remap_lines).rstrip() + "\n", encoding="utf-8")
    print(
        f"report: {len(boards)} boards ({with_pins} symbols, {with_pads} footprints), "
        f"{len(concrete)} MCU symbols, {len(conflicts)} conflicts -> {GEN / 'summary.md'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
