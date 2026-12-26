#!/usr/bin/env python3
"""End-to-end acceptance checks for the KiCad library outputs.

Runs after generation. Fails (non-zero) on any inconsistency so a rebuild cannot
silently ship missing artifacts or stale counts. Writes gen/verification.md.
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_common import concrete_variants, mcu_pins, parent_symbol_name  # noqa: E402
from pylib import (  # noqa: E402
    CANON_BOARDS,
    CANON_MCUS,
    CANONICAL,
    GEN,
    KICAD_FOOTPRINTS,
    KICAD_SYMBOLS,
    RAW,
    ROOT,
    load_json,
)


def unescape(value: str) -> str:
    return value.replace('\\"', '"').replace("\\\\", "\\")


def parse_symbol_pins(block: str) -> list[dict]:
    pins = []
    for pin_block in re.split(r'(?=^\s*\(pin )', block, flags=re.M)[1:]:
        pin_type = re.match(r'\s*\(pin (\w+) \w+', pin_block)
        name = re.search(r'\(name "((?:[^"\\]|\\.)*)"', pin_block)
        number = re.search(r'\(number "((?:[^"\\]|\\.)*)"', pin_block)
        if not pin_type or not name or not number:
            continue
        alternates = [
            unescape(alt)
            for alt in re.findall(r'\(alternate "((?:[^"\\]|\\.)*)" \w+ line\)', pin_block)
        ]
        pins.append(
            {
                "number": unescape(number.group(1)),
                "name": unescape(name.group(1)),
                "type": pin_type.group(1),
                "alternates": alternates,
            }
        )
    return pins


def parse_symbol_lib(path: Path) -> dict[str, dict]:
    text = path.read_text(encoding="utf-8", errors="replace")
    symbols = {}
    for block in re.split(r'(?=^\t\(symbol ")', text, flags=re.M)[1:]:
        match = re.match(r'\t\(symbol "((?:[^"\\]|\\.)*)"', block)
        if not match:
            continue
        name = match.group(1)
        extends_match = re.search(r'\n\t\t\(extends "((?:[^"\\]|\\.)*)"\)', block)
        footprint = re.search(r'^\t\t\(property "Footprint" "((?:[^"\\]|\\.)*)"', block, re.M)
        filters = re.search(r'^\t\t\(property "ki_fp_filters" "((?:[^"\\]|\\.)*)"', block, re.M)
        manufacturer = re.search(r'^\t\t\(property "Manufacturer" "((?:[^"\\]|\\.)*)"', block, re.M)
        mpn = re.search(r'^\t\t\(property "MPN" "((?:[^"\\]|\\.)*)"', block, re.M)
        pin_details = parse_symbol_pins(block)
        symbols[name] = {
            "extends": extends_match.group(1) if extends_match else None,
            "footprint": footprint.group(1) if footprint else "",
            "filters": filters.group(1) if filters else "",
            "manufacturer": manufacturer.group(1) if manufacturer else "",
            "mpn": mpn.group(1) if mpn else "",
            "pins": [pin["number"] for pin in pin_details],
            "pin_details": pin_details,
        }
    return symbols


def parse_footprint(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    pads = re.findall(r'^\t\(pad "((?:[^"\\]|\\.)*)"', text, re.M)
    fp_lines = re.split(r'(?=^\t\(fp_line\b)', text, flags=re.M)[1:]
    layers = []
    for line_block in fp_lines:
        layer = re.search(r'\(layer "([^"]+)"\)', line_block)
        if layer:
            layers.append(layer.group(1))
    return {
        "pads": pads,
        "edge_lines": layers.count("Edge.Cuts"),
        "fab_lines": layers.count("F.Fab"),
        "courtyard_lines": layers.count("F.CrtYd"),
        "models": len(re.findall(r'^\t\(model ', text, re.M)),
        "properties": set(re.findall(r'^\t\(property "([^"]+)"', text, re.M)),
        "through_hole": "(attr through_hole)" in text,
    }


def board_symbol_name(doc: dict) -> str:
    name = doc["identity"]["name"]
    cleaned = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in name)
    cleaned = "_".join(part for part in cleaned.split("_") if part)
    return cleaned or doc["identity"]["slug"]


def family_lib_name(family: str) -> str:
    suffix = family.upper()
    if suffix.startswith("STM32"):
        suffix = suffix[5:]
    return f"STM32_MCU_{suffix.replace('+', 'P')}"


def board_expected_pins(doc: dict) -> tuple[set[str], int]:
    if doc["headers"]:
        positions = [str(pin["position"]) for header in doc["headers"] for pin in header["pins"]]
        prefixed = len(positions) != len(set(positions))
        numbers = set()
        for header in doc["headers"]:
            for pin in header["pins"]:
                numbers.add(f"{header['name']}-{pin['position']}" if prefixed else str(pin["position"]))
        return numbers, len(positions)
    seen = []
    for pin in doc["used_pins"]:
        if pin["pin"].startswith("VP_"):
            continue
        if pin["pin"] not in seen:
            seen.append(pin["pin"])
    return set(), len(seen)


DEFAULT_FOOTPRINT_DIRS = [
    "/var/lib/flatpak/runtime/org.kicad.KiCad.Library.Footprints/x86_64/stable/active/files/footprints",
    "/usr/share/kicad/footprints",
    "~/.local/share/kicad/10.0/footprints",
]


def stock_footprint_dir() -> Path | None:
    candidates = [os.environ.get("STM32_KICAD_FOOTPRINTS_DIR", ""), str(RAW / "kicad-footprints")]
    candidates += DEFAULT_FOOTPRINT_DIRS
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate).expanduser()
        if path.is_dir() and any(path.glob("*.pretty")):
            return path
    return None


def kicad_cli_command() -> list[str] | None:
    if shutil.which("kicad-cli"):
        return ["kicad-cli"]
    if shutil.which("flatpak"):
        return ["flatpak", "run", "--command=kicad-cli", "org.kicad.KiCad"]
    return None


def run_kicad_cli(base: list[str], args: list[str], timeout: int = 600) -> tuple[int, str]:
    env = os.environ.copy()
    runtime = f"/run/user/{os.getuid()}"
    if "XDG_RUNTIME_DIR" not in env and Path(runtime).exists():
        env["XDG_RUNTIME_DIR"] = runtime
    try:
        proc = subprocess.run(
            base + args,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        return proc.returncode, (proc.stdout + proc.stderr).strip()
    except Exception as exc:  # noqa: BLE001
        return 1, str(exc)


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-kicad",
        action="store_true",
        help="skip kicad-cli parse/upgrade/SVG checks (for environments without KiCad)",
    )
    args = parser.parse_args(argv)
    results = []

    def check(name, ok, detail=""):
        results.append((name, bool(ok), detail))

    index = load_json(CANONICAL / "index.json")
    boards = {path.stem: load_json(path) for path in sorted(CANON_BOARDS.glob("*.json"))}
    mcus = [load_json(path) for path in sorted(CANON_MCUS.glob("*.json"))]

    check("index board count matches files", index["boards"] == len(boards), f"{index['boards']} vs {len(boards)}")
    check("index MCU count matches files", index["mcu_documents"] == len(mcus), f"{index['mcu_documents']} vs {len(mcus)}")
    check("board coverage >= 419", len(boards) >= 419, str(len(boards)))
    check("MCU coverage >= 2282", len(mcus) >= 2282, str(len(mcus)))
    check("MCU union >= 2700", index["mcu_union"] >= 2700, str(index["mcu_union"]))
    check("conflicts >= 3", index["conflicts"] >= 3, str(index["conflicts"]))

    validation = []
    for schema, target in (
        ("schema/mcu.schema.json", CANON_MCUS),
        ("schema/board.schema.json", CANON_BOARDS),
    ):
        proc = subprocess.run(
            [sys.executable, "schema/validate.py", schema, str(target), "--quiet"],
            capture_output=True,
            text=True,
        )
        validation.append((schema, proc.returncode, (proc.stdout + proc.stderr).strip()))
    check(
        "schema validation",
        all(code == 0 for _, code, _ in validation),
        "; ".join(text.splitlines()[-1] if text else "" for _, _, text in validation),
    )

    # MCU symbol libraries: coverage, parents, pin uniqueness.
    expected_by_lib: dict[str, set[str]] = {}
    expected_concrete = set()
    expected_parents: dict[str, set[str]] = {}
    for doc in mcus:
        ref = doc["identity"].get("st_ref_name") or doc["identity"]["part_number"]
        lib = family_lib_name(doc["identity"].get("family") or "OTHER")
        variants = concrete_variants(ref)
        for name, _ in variants:
            expected_by_lib.setdefault(lib, set()).add(name)
            expected_concrete.add(name)
        if len(variants) > 1:
            match = re.match(r"^(.*?)\(([^)]*)\)(.*)$", ref)
            parent = f"{match.group(1)}_{match.group(2)}_{match.group(3)}"
            expected_parents.setdefault(lib, set()).add(parent)

    mcu_files = {path.stem: path for path in sorted(KICAD_SYMBOLS.glob("STM32_MCU_*.kicad_sym"))}
    parsed_mcu = {lib: parse_symbol_lib(path) for lib, path in mcu_files.items()}
    mcu_errors = []
    generated_concrete = set()
    total_entries = 0
    total_parents = 0
    duplicate_pin_symbols = []
    extends_errors = []
    filter_errors = []
    filter_checked = 0
    for lib, expected_names in expected_by_lib.items():
        path = mcu_files.get(lib)
        if not path:
            mcu_errors.append(f"{lib}: library missing")
            continue
        symbols = parsed_mcu[lib]
        total_entries += len(symbols)
        leaves = {name for name, body in symbols.items() if body["extends"]}
        bases = set(symbols) - leaves
        if expected_names - symbols.keys():
            mcu_errors.append(f"{lib}: {len(expected_names - symbols.keys())} concrete symbols missing")
        extra = symbols.keys() - expected_names - expected_parents.get(lib, set())
        if extra:
            mcu_errors.append(f"{lib}: {len(extra)} unexpected symbols")
        expected_parent_set = expected_parents.get(lib, set())
        if expected_parent_set - symbols.keys():
            mcu_errors.append(f"{lib}: {len(expected_parent_set - symbols.keys())} parents missing")
        for name, body in symbols.items():
            if body["extends"]:
                target = body["extends"]
                if target not in symbols or symbols[target]["extends"]:
                    extends_errors.append(f"{lib}:{name}->{target}")
            else:
                total_parents += 1
                if not body["pins"]:
                    mcu_errors.append(f"{lib}:{name} has no pins")
            if name not in expected_parent_set:
                generated_concrete.add(name)
            if name in expected_names:
                if body["footprint"]:
                    filter_checked += 1
                    if not body["filters"]:
                        filter_errors.append(f"{lib}:{name}")
                elif body["filters"]:
                    filter_errors.append(f"{lib}:{name}")
            if len(body["pins"]) != len(set(body["pins"])):
                duplicate_pin_symbols.append(f"{lib}:{name}")
        if leaves - expected_names:
            mcu_errors.append(f"{lib}: {len(leaves - expected_names)} concrete names not in canonical")
    extra_libs = mcu_files.keys() - expected_by_lib.keys()
    if extra_libs:
        mcu_errors.append(f"extra libs: {sorted(extra_libs)}")
    shared_parents = sum(len(names) for names in expected_parents.values())
    check(
        "MCU symbol coverage",
        not mcu_errors and not extends_errors and generated_concrete == expected_concrete,
        "; ".join((mcu_errors + extends_errors)[:4])
        if (mcu_errors or extends_errors)
        else f"{len(generated_concrete)} concrete symbols in {len(expected_by_lib)} libraries ({shared_parents} shared parents, {total_entries} entries)",
    )
    check(
        "MCU pin numbers unique",
        not duplicate_pin_symbols,
        f"{len(duplicate_pin_symbols)} symbols with duplicate pin numbers: {duplicate_pin_symbols[:3]}"
        if duplicate_pin_symbols
        else f"{total_entries} symbol entries checked",
    )
    check(
        "MCU footprint filters",
        not filter_errors,
        f"{len(filter_errors)} concrete symbols with filter mismatch: {filter_errors[:3]}"
        if filter_errors
        else f"{filter_checked} concrete symbols with a footprint have ki_fp_filters",
    )

    # Semantic read-back: every generated symbol's pins (number, name, type,
    # alternates) match the canonical MCU document it was generated from.
    semantic_errors = []
    semantic_pins = 0
    seen_concrete = set()
    for doc in mcus:
        ref = doc["identity"].get("st_ref_name") or doc["identity"]["part_number"]
        lib = family_lib_name(doc["identity"].get("family") or "OTHER")
        symbols = parsed_mcu.get(lib, {})
        expected = {pin["number"]: pin for pin in mcu_pins(doc)}
        for name, _ in concrete_variants(ref):
            if name in seen_concrete:
                semantic_errors.append(f"{name}: generated from more than one canonical document")
            seen_concrete.add(name)
            body = symbols.get(name)
            if not body:
                continue
            if body["extends"]:
                parent = symbols.get(body["extends"])
                details = parent["pin_details"] if parent else []
            else:
                details = body["pin_details"]
            actual = {pin["number"]: pin for pin in details}
            semantic_pins += len(expected)
            if set(actual) != set(expected):
                semantic_errors.append(
                    f"{lib}:{name}: pin numbers differ from canonical ({len(actual)} vs {len(expected)})"
                )
                continue
            for number, expected_pin in expected.items():
                actual_pin = actual[number]
                if (
                    actual_pin["name"] != expected_pin["name"]
                    or actual_pin["type"] != expected_pin["type"]
                    or sorted(actual_pin["alternates"]) != sorted(expected_pin["alternates"])
                ):
                    semantic_errors.append(
                        f"{lib}:{name} pin {number}: {actual_pin['name']}/{actual_pin['type']} "
                        f"!= {expected_pin['name']}/{expected_pin['type']}"
                    )
                    break
            if semantic_errors:
                break
        if semantic_errors:
            break
    check(
        "MCU semantic pin readback",
        not semantic_errors,
        "; ".join(semantic_errors[:3])
        if semantic_errors
        else f"{semantic_pins} pins across {len(mcus)} MCU documents match generated names, types and alternates",
    )

    # Design metadata on every MCU symbol.
    meta_errors = []
    meta_checked = 0
    for lib, symbols in sorted(parsed_mcu.items()):
        for name, body in symbols.items():
            if name in expected_concrete:
                meta_checked += 1
                if body["manufacturer"] != "STMicroelectronics":
                    meta_errors.append(f"{lib}:{name}: Manufacturer={body['manufacturer']!r}")
                if body["mpn"] != name:
                    meta_errors.append(f"{lib}:{name}: MPN={body['mpn']!r}")
    check(
        "MCU manufacturer and MPN metadata",
        not meta_errors,
        "; ".join(meta_errors[:3])
        if meta_errors
        else f"{meta_checked} concrete MCU symbols carry Manufacturer and MPN",
    )

    # STM32F1 AFIO remap metadata applied to every F1 document.
    f1_docs = [doc for doc in mcus if doc["identity"].get("family") == "STM32F1"]
    remap_errors = []
    remap_fields = 0
    for doc in f1_docs:
        slug = doc["identity"]["slug"]
        remap = doc.get("afio_remap")
        if not remap:
            remap_errors.append(f"{slug}: missing afio_remap")
            continue
        remap_fields = len(remap.get("fields") or [])
        if remap.get("source", {}).get("name") != "RM0008":
            remap_errors.append(f"{slug}: wrong remap source")
        registers = {entry["name"] for entry in remap.get("registers", [])}
        if registers != {"AFIO_MAPR", "AFIO_MAPR2"}:
            remap_errors.append(f"{slug}: registers={sorted(registers)}")
        if remap_fields != 29:
            remap_errors.append(f"{slug}: {remap_fields} fields")
        for field in remap.get("fields", []):
            if field.get("register") not in registers or not field.get("values"):
                remap_errors.append(f"{slug}: invalid field {field.get('name')}")
                break
        if doc.get("provenance", {}).get("afio_remap", {}).get("source") != "RM0008":
            remap_errors.append(f"{slug}: missing provenance")
    check(
        "STM32F1 AFIO remap metadata",
        bool(f1_docs) and not remap_errors,
        "; ".join(remap_errors[:3])
        if remap_errors
        else f"{remap_fields} RM0008 remap fields on {len(f1_docs)} STM32F1 MCU documents",
    )

    # Conflict log consistency.
    conflicts_path = CANONICAL / "conflicts.csv"
    conflict_rows = []
    if conflicts_path.exists():
        with conflicts_path.open(newline="", encoding="utf-8") as fh:
            conflict_rows = list(csv.DictReader(fh))
    conflict_errors = []
    if len(conflict_rows) != index["conflicts"]:
        conflict_errors.append(f"rows={len(conflict_rows)} vs index={index['conflicts']}")
    for row in conflict_rows:
        if not (row.get("winner") or "").strip() or not (row.get("field") or "").strip():
            conflict_errors.append("row without field/winner")
            break
    check(
        "conflict log matches index",
        not conflict_errors,
        "; ".join(conflict_errors[:3])
        if conflict_errors
        else f"{len(conflict_rows)} conflicts logged with resolved source",
    )

    # Board symbols: only boards with real pin data.
    expected_boards = {}
    for slug, doc in boards.items():
        symbols_with_pins = doc["headers"] or any(
            not pin["pin"].startswith("VP_") for pin in doc["used_pins"]
        )
        if symbols_with_pins:
            expected_boards[board_symbol_name(doc)] = doc
    board_path = KICAD_SYMBOLS / "STM32_Boards.kicad_sym"
    board_symbols = parse_symbol_lib(board_path) if board_path.exists() else {}
    board_errors = []
    board_duplicate_pins = []
    board_filter_errors = []
    board_filtered = 0
    missing_boards = board_symbols.keys() - expected_boards.keys()
    extra_boards = expected_boards.keys() - board_symbols.keys()
    if missing_boards:
        board_errors.append(f"{len(missing_boards)} unexpected board symbols")
    if extra_boards:
        board_errors.append(f"{len(extra_boards)} boards missing symbols")
    for key, doc in expected_boards.items():
        body = board_symbols.get(key)
        if not body:
            continue
        expected_numbers, expected_count = board_expected_pins(doc)
        if len(body["pins"]) != len(set(body["pins"])):
            board_duplicate_pins.append(key)
        if len(body["pins"]) != expected_count:
            board_errors.append(f"{doc['identity']['slug']}: {len(body['pins'])} pins vs {expected_count}")
        if expected_numbers and set(body["pins"]) != expected_numbers:
            board_errors.append(f"{doc['identity']['slug']}: pin numbers differ from headers")
        expected_fp = (
            f"STM32_Boards:{doc['identity']['slug']}" if doc["physical"]["pads"] else ""
        )
        if body["footprint"] != expected_fp:
            board_errors.append(f"{doc['identity']['slug']}: footprint property mismatch")
        if body["footprint"]:
            board_filtered += 1
            if not body["filters"]:
                board_filter_errors.append(doc["identity"]["slug"])
        elif body["filters"]:
            board_filter_errors.append(doc["identity"]["slug"])
    check(
        "board symbol coverage",
        not board_errors and not board_duplicate_pins and len(board_symbols) == len(expected_boards),
        "; ".join((board_errors + [f"duplicate pins: {board_duplicate_pins[:3]}" if board_duplicate_pins else ""])[:4]).strip("; ")
        if (board_errors or board_duplicate_pins)
        else f"{len(board_symbols)} board symbols ({len(boards) - len(expected_boards)} zero-pin boards omitted)",
    )
    check(
        "board footprint filters",
        not board_filter_errors,
        f"{len(board_filter_errors)} boards with filter mismatch: {board_filter_errors[:3]}"
        if board_filter_errors
        else f"{board_filtered} board symbols with a footprint have ki_fp_filters",
    )

    # Measured footprints: only boards with measured pads, pad numbers match symbol pins.
    pad_boards = {
        doc["identity"]["slug"]: doc for doc in boards.values() if doc["physical"]["pads"]
    }
    footprint_files = {path.stem: path for path in sorted(KICAD_FOOTPRINTS.glob("*.kicad_mod"))}
    footprint_errors = []
    if footprint_files.keys() != pad_boards.keys():
        footprint_errors.append(
            f"files={len(footprint_files)} vs boards with pads={len(pad_boards)}"
        )
    pad_checked = 0
    outline_checked = 0
    for slug, doc in pad_boards.items():
        path = footprint_files.get(slug)
        if not path:
            continue
        data = parse_footprint(path)
        expected_edges = 4 if doc["physical"]["outline_mm"] else 0
        if data["edge_lines"] != expected_edges:
            footprint_errors.append(f"{slug}: {data['edge_lines']} Edge.Cuts lines vs {expected_edges}")
        if expected_edges:
            outline_checked += 1
        expected_pads = len(doc["physical"].get("pads") or [])
        if len([pad for pad in data["pads"] if pad]) != expected_pads:
            footprint_errors.append(f"{slug}: {len(data['pads'])} pads vs {expected_pads}")
        key = board_symbol_name(doc)
        symbol_pins = set(board_symbols.get(key, {}).get("pins", []))
        for pad in data["pads"]:
            if pad and pad not in symbol_pins:
                footprint_errors.append(f"{slug}: pad {pad} not in symbol pins")
                break
        pad_checked += len([pad for pad in data["pads"] if pad])
    check(
        "measured footprints",
        not footprint_errors,
        "; ".join(footprint_errors[:4])
        if footprint_errors
        else f"{len(pad_boards)} footprints, {pad_checked} pads matching symbol pins, "
        f"{outline_checked} Edge.Cuts outlines ({len(pad_boards) - outline_checked} pads-only)",
    )

    # Board footprint drawing metadata: required properties, one 3D model ref,
    # F.Fab/F.CrtYd outlines wherever a measured Edge.Cuts outline exists.
    fp_meta_errors = []
    fp_meta_checked = 0
    for slug, path in sorted(footprint_files.items()):
        doc = pad_boards.get(slug)
        if not doc:
            continue
        data = parse_footprint(path)
        fp_meta_checked += 1
        missing_props = {"Reference", "Value", "Datasheet", "Description"} - data["properties"]
        if missing_props:
            fp_meta_errors.append(f"{slug}: missing {sorted(missing_props)}")
        if data["models"] != 1:
            fp_meta_errors.append(f"{slug}: {data['models']} 3D models")
        if not data["through_hole"]:
            fp_meta_errors.append(f"{slug}: missing through_hole attr")
        expected_outline = 4 if doc["physical"]["outline_mm"] else 0
        for key in ("fab_lines", "courtyard_lines"):
            if data[key] != expected_outline:
                fp_meta_errors.append(f"{slug}: {data[key]} {key} vs {expected_outline}")
                break
    check(
        "board footprint metadata",
        not fp_meta_errors,
        "; ".join(fp_meta_errors[:4])
        if fp_meta_errors
        else f"{fp_meta_checked} footprints with properties, 3D model refs, "
        f"F.Fab/F.CrtYd outlines on measured board outlines",
    )

    # Footprint references: board refs resolve to generated files; MCU refs
    # resolve against installed stock KiCad footprint libraries when present.
    fp_ref_errors = []
    mcu_fp_checked = 0
    stock_fp = stock_footprint_dir()
    stock_fp_checked = 0
    for lib, symbols in sorted(parsed_mcu.items()):
        for name, body in symbols.items():
            footprint = body["footprint"]
            if not footprint:
                continue
            mcu_fp_checked += 1
            if ":" not in footprint or not all(footprint.split(":", 1)):
                fp_ref_errors.append(f"{lib}:{name}: malformed footprint {footprint!r}")
                continue
            if stock_fp is not None:
                fp_lib, fp_name = footprint.split(":", 1)
                stock_fp_checked += 1
                if not (stock_fp / f"{fp_lib}.pretty" / f"{fp_name}.kicad_mod").exists():
                    fp_ref_errors.append(f"{lib}:{name}: missing stock footprint {footprint}")
    for slug, body in board_symbols.items():
        if not body["footprint"]:
            continue
        fp_lib, _, fp_name = body["footprint"].partition(":")
        path = KICAD_FOOTPRINTS / f"{fp_name}.kicad_mod"
        if fp_lib != "STM32_Boards" or not path.exists():
            fp_ref_errors.append(f"{slug}: missing generated board footprint {body['footprint']}")
    check(
        "footprint references exist",
        not fp_ref_errors,
        "; ".join(fp_ref_errors[:4])
        if fp_ref_errors
        else (
            f"{mcu_fp_checked} MCU footprint references checked "
            + (
                f"({stock_fp_checked} resolved in stock libraries)"
                if stock_fp is not None
                else "(stock footprint libraries not installed; existence not checked)"
            )
            + f"; {sum(1 for body in board_symbols.values() if body['footprint'])} board footprints resolved"
        ),
    )

    # Unmatched footprint report matches blank footprint properties.
    unmapped_rows = []
    unmatched_path = GEN / "unmatched_footprints.csv"
    if unmatched_path.exists():
        with unmatched_path.open(newline="", encoding="utf-8") as fh:
            unmapped_rows = list(csv.DictReader(fh))
    blank_symbols = set()
    for lib, symbols in parsed_mcu.items():
        for name, body in symbols.items():
            if not body["extends"] and not body["footprint"] and name in expected_concrete:
                blank_symbols.add(name)
            elif body["extends"] and not body["footprint"]:
                blank_symbols.add(name)
    reported = {row["symbol"] for row in unmapped_rows}
    check(
        "unmatched footprints reported",
        reported == blank_symbols,
        f"{len(reported)} reported vs {len(blank_symbols)} symbols with blank Footprint"
        if reported != blank_symbols
        else f"{len(reported)} symbols left blank and listed in gen/unmatched_footprints.csv",
    )

    # No placeholders / legacy Proteus generator strings.
    bad_text = []
    stale = ("placeholder", "DIMS UNKNOWN", "stm32_proteus")
    for path in sorted(list(KICAD_SYMBOLS.glob("*.kicad_sym")) + list(KICAD_FOOTPRINTS.glob("*.kicad_mod"))):
        text = path.read_text(encoding="utf-8", errors="replace").lower()
        if any(token.lower() in text for token in stale):
            bad_text.append(path.name)
    check(
        "no placeholder artifacts",
        not bad_text,
        f"{len(bad_text)} stale files: {bad_text[:3]}" if bad_text else f"{len(mcu_files) + 1} symbol libs + {len(footprint_files)} footprints clean",
    )

    # KiCad CLI validation (parse/upgrade, footprint upgrade, SVG export).
    cli = None if args.skip_kicad else kicad_cli_command()
    if args.skip_kicad:
        check("kicad-cli validation", True, "skipped via --skip-kicad")
    elif cli is None:
        check("kicad-cli available", False, "kicad-cli not found on PATH or via Flatpak")
    else:
        version_code, version_out = run_kicad_cli(cli, ["version"], timeout=30)
        version = version_out.splitlines()[0] if version_out else ""
        check("kicad-cli available", version_code == 0, version or version_out)
        cache = Path.home() / ".cache"
        cache.mkdir(parents=True, exist_ok=True)
        temp_root = Path(tempfile.mkdtemp(prefix="stm32-kicad-verify-", dir=cache))
        try:
            upgrade_failures = []
            for lib, path in sorted(mcu_files.items()):
                out = temp_root / "sym" / f"{lib}.kicad_sym"
                out.parent.mkdir(parents=True, exist_ok=True)
                code, text = run_kicad_cli(
                    cli, ["sym", "upgrade", "--force", "--output", str(out), str(path)]
                )
                if code != 0 or not out.exists() or out.stat().st_size == 0:
                    upgrade_failures.append(f"{lib}: {text.splitlines()[-1] if text else code}")
            out = temp_root / "sym" / "STM32_Boards.kicad_sym"
            code, text = run_kicad_cli(
                cli, ["sym", "upgrade", "--force", "--output", str(out), str(board_path)]
            )
            if code != 0 or not out.exists() or out.stat().st_size == 0:
                upgrade_failures.append(f"STM32_Boards: {text.splitlines()[-1] if text else code}")
            check(
                "kicad-cli symbol libraries parse",
                not upgrade_failures,
                "; ".join(upgrade_failures[:3])
                if upgrade_failures
                else f"{len(mcu_files) + 1} libraries upgraded by kicad-cli {version}",
            )

            fp_out = temp_root / "upgraded.pretty"
            code, text = run_kicad_cli(
                cli,
                ["fp", "upgrade", "--force", "--output", str(fp_out), str(KICAD_FOOTPRINTS)],
            )
            upgraded = list(fp_out.glob("*.kicad_mod")) if fp_out.exists() else []
            check(
                "kicad-cli footprints parse",
                code == 0 and len(upgraded) == len(footprint_files),
                f"{len(upgraded)} upgraded vs {len(footprint_files)} generated"
                + (f" ({text.splitlines()[-1]})" if code != 0 and text else ""),
            )

            svg_dir = temp_root / "svg"
            svg_dir.mkdir()
            code, text = run_kicad_cli(
                cli,
                [
                    "sym",
                    "export",
                    "svg",
                    "--output",
                    str(svg_dir),
                    "--symbol",
                    "BlackPill_F103C8",
                    str(board_path),
                ],
            )
            svg_files = list(svg_dir.glob("*.svg"))
            check(
                "kicad-cli SVG export",
                code == 0 and bool(svg_files),
                f"{len(svg_files)} SVG(s)" if code == 0 else text.splitlines()[-1] if text else str(code),
            )
        finally:
            shutil.rmtree(temp_root, ignore_errors=True)

    failed = [row for row in results if not row[1]]
    GEN.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Verification",
        "",
        f"Checks: **{len(results)}**, failed: **{len(failed)}**",
        "",
        "| Check | Result | Detail |",
        "|---|---|---|",
    ]
    for name, ok, detail in results:
        lines.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {detail} |")
    (GEN / "verification.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    print(f"verify_outputs: {len(results) - len(failed)}/{len(results)} checks passed -> {GEN / 'verification.md'}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
