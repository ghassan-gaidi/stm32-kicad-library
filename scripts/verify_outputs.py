#!/usr/bin/env python3
"""End-to-end acceptance checks for the KiCad library outputs.

Runs after generation. Fails (non-zero) on any inconsistency so a rebuild cannot
silently ship missing artifacts or stale counts. Writes gen/verification.md.
"""
from __future__ import annotations

import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kicad_common import concrete_variants  # noqa: E402
from pylib import (  # noqa: E402
    CANON_BOARDS,
    CANON_MCUS,
    CANONICAL,
    GEN,
    KICAD_FOOTPRINTS,
    KICAD_SYMBOLS,
    ROOT,
    load_json,
)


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
        pins = re.findall(r'\(number "((?:[^"\\]|\\.)*)"', block) if "(pin " in block else []
        symbols[name] = {
            "extends": extends_match.group(1) if extends_match else None,
            "footprint": footprint.group(1) if footprint else "",
            "pins": pins,
        }
    return symbols


def parse_footprint(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    pads = re.findall(r'^\t\(pad "((?:[^"\\]|\\.)*)"', text, re.M)
    return {
        "pads": pads,
        "edge_lines": len(re.findall(r'\(layer "Edge\.Cuts"\)', text)),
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


def main():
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
    mcu_errors = []
    generated_concrete = set()
    total_entries = 0
    total_parents = 0
    duplicate_pin_symbols = []
    extends_errors = []
    for lib, expected_names in expected_by_lib.items():
        path = mcu_files.get(lib)
        if not path:
            mcu_errors.append(f"{lib}: library missing")
            continue
        symbols = parse_symbol_lib(path)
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
    check(
        "board symbol coverage",
        not board_errors and not board_duplicate_pins and len(board_symbols) == len(expected_boards),
        "; ".join((board_errors + [f"duplicate pins: {board_duplicate_pins[:3]}" if board_duplicate_pins else ""])[:4]).strip("; ")
        if (board_errors or board_duplicate_pins)
        else f"{len(board_symbols)} board symbols ({len(boards) - len(expected_boards)} zero-pin boards omitted)",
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

    # Unmatched footprint report matches blank footprint properties.
    unmapped_rows = []
    unmatched_path = GEN / "unmatched_footprints.csv"
    if unmatched_path.exists():
        with unmatched_path.open(newline="", encoding="utf-8") as fh:
            unmapped_rows = list(csv.DictReader(fh))
    blank_symbols = set()
    for lib, path in mcu_files.items():
        for name, body in parse_symbol_lib(path).items():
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
    cli = kicad_cli_command()
    if cli is None:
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
