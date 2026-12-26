#!/usr/bin/env python3
"""Build the KiCad library release zip under dist/.

Packages the generated symbol libraries, measured board footprints, representative
SVG previews (rendered by kicad-cli), global library-table snippets, install
instructions and a per-source NOTICE.  The zip is deterministic (fixed entry
timestamps and ordering) and accompanied by a SHA-256 file.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pylib import GEN, KICAD_FOOTPRINTS, KICAD_SYMBOLS, ROOT  # noqa: E402

DIST = ROOT / "dist"
REPRESENTATIVE_BOARDS = [
    "BlackPill_F103C8",
    "BluePill_F103C8",
    "Maple_Mini_Original",
    "NUCLEO-F207ZG",
    "NUCLEO-H743ZI",
    "NUCLEO-G071RB",
    "Olimex_OLIMEXINO-STM32F3",
    "WeAct_Studio_MiniSTM32H743VITX",
]

INSTALL = """# STM32 KiCad Library — installation

This package contains KiCad 10 symbol libraries (`symbols/`) and measured
board footprints (`footprints/STM32_Boards.pretty/`).

## Quick install

```bash
unzip stm32-kicad-library-v1.0.0.zip
cd stm32-kicad-library
python3 install.py
```

`install.py` copies the libraries to `~/kicad-libs/stm32-kicad-library` and
registers them in every detected KiCad 10 configuration (Linux native and
Flatpak, macOS, Windows). Options: `--dry-run`, `--uninstall`, `--dest PATH`,
`--config-dir PATH` (repeatable). Run `python3 install.py --help` for details.

## Manual installation

### Symbol libraries

All 31 `.kicad_sym` files live in `symbols/`:

- `STM32_MCU_<family>.kicad_sym` (30 family libraries, e.g. `STM32_MCU_F1`)
- `STM32_Boards.kicad_sym` (243 board symbols)

### Add to KiCad (global)

1. Extract this archive somewhere permanent (e.g. `~/kicad-libs/stm32-kicad-library`).
2. In KiCad: **Preferences → Manage Symbol Libraries… → Global Libraries → Add Existing**.
3. Select every `.kicad_sym` file in `symbols/` (multi-select works).
   Each library nickname defaults to its filename without `.kicad_sym`
   (`STM32_MCU_F1`, …, `STM32_Boards`).

### Add to a project

Use `tables/sym-lib-table` as your project's `sym-lib-table` (or merge its
entries). It uses `${STLIB}` for the path to the extracted folder; either:

- set a path substitution `STLIB` in **Preferences → Configure Paths…** to the
  extracted folder, or
- replace `${STLIB}` with the absolute path of the extracted folder.

### Footprint library

Add the one footprint library:

- Name/nickname: `STM32_Boards`
- Path: `footprints/STM32_Boards.pretty`

Global: **Preferences → Manage Footprint Libraries… → Global Libraries → Add
Existing**, then set nickname `STM32_Boards` and pick the `.pretty` folder.

Project: use `tables/fp-lib-table` as your project's `fp-lib-table` (or merge
its entry), with the same `${STLIB}` substitution as above.

Footprints are only emitted for boards with measured pad coordinates. 31
boards qualify; 24 include a measured board outline on `Edge.Cuts` plus
matching `F.Fab`/`F.CrtYd` outlines, while 7 Nucleo-32 boards are pads-only (no
outline guessed). Every footprint carries a 3D model reference. Boards without
measured pads leave the symbol `Footprint` property blank; see
`reports/missing_dims.csv`.

## Verify

`kicad-cli` from KiCad 10 can check a library directly:

```bash
kicad-cli sym upgrade --force --output /tmp/sym-check symbols/STM32_MCU_F1.kicad_sym
kicad-cli sym export svg --output /tmp/preview --symbol STM32F103C8Tx symbols/STM32_MCU_F1.kicad_sym
```

When installed with Flatpak, prefix with
`flatpak run --command=kicad-cli org.kicad.KiCad` and pass paths under `$HOME`.

## Layout

```
install.py                  quick installer for KiCad 10
LICENSE                     MIT license for install.py
symbols/                    31 KiCad 10 symbol libraries
footprints/STM32_Boards.pretty/   31 measured board footprints (24 with outline, 7 pads-only)
tables/sym-lib-table        example global/project symbol table (uses ${STLIB})
tables/fp-lib-table         example footprint table (uses ${STLIB})
previews/                   representative SVG symbol previews
reports/                    build summary, footprint mapping, verification
NOTICE.md                   per-source attribution and licenses
```

See `reports/summary.md` for coverage, `reports/verification.md` for the
acceptance checks, `reports/footprint_mapping.csv` for every MCU symbol's
footprint provenance and `reports/f1_remap.md` for the STM32F1 AFIO remap map.
"""

NOTICE = """# NOTICE — sources and licenses

The installer script (`install.py`) is original work licensed under the MIT
License (`LICENSE`). The generated library files, reports and previews derive
from pinned upstream data sources and inherit obligations from those sources.
No blanket license is applied to those generated files; check the entries
below and the per-field provenance in the source repository before
redistributing them.

## Data sources

- **STM32_open_pin_data** (STMicroelectronics) — https://github.com/STMicroelectronics/STM32_open_pin_data
  Pin definitions, pin types, alternate signals, GPIO alternate-function
  numbers, MCU package/memory metadata and ST board `.ioc` used-pin lists.
  License: BSD-3-Clause (STMicroelectronics).
- **modm-devices** (modm-io) — https://github.com/modm-io/modm-devices
  Pin, package, memory, core, max-frequency and GPIO alternate-function data
  for STM32C5, STM32G5 and STM32H7P4/P5. License: MPL-2.0.
- **platform-ststm32** (PlatformIO) — https://github.com/platformio/platform-ststm32
  Board metadata. License: Apache-2.0.
- **Arduino_Core_STM32** (stm32duino) — https://github.com/stm32duino/Arduino_Core_STM32
  Arduino pin names for related boards. License: BSD-3-Clause (per-file).
- **Kicad-STM32** (piit79) — https://github.com/piit79/Kicad-STM32
  Base footprints/geometry for BluePill/BlackPill/Maple Mini. No license file
  found upstream; attributed here.
- **kicad-footprints** — https://gitlab.com/kicad/libraries/kicad-footprints
  Stock KiCad footprint geometry/reference names. License: CC-BY-SA-4.0 with
  the KiCad libraries exception.
- **kicad-symbols** — https://gitlab.com/kicad/libraries/kicad-symbols
  Stock STM32 symbols' `Footprint`, `Datasheet` and `ki_fp_filters` property
  values reused for matching concrete parts (no symbol drawings copied).
  License: CC-BY-SA-4.0 with the KiCad libraries exception.

## Vendor and manual sources (curated board headers/geometry)

- **leaflabs/maple** — CC-BY-SA-2.0 (maple, maple-ret6 pin names)
- **OLIMEX/OLIMEXINO-STM32F3** — GPL-3.0 per repository LICENSE
- **WeActStudio/MiniSTM32H7xx** — GPL-3.0 (pin names and outline)
- **WeActStudio/WeActStudio.STM32G474CoreBoard** — no license stated
- **STMicroelectronics user manuals** (UM1724, UM1974, UM1956, UM2407, UM2324,
  UM2819, UM3353, UM3256, UM2592, UM2408, UM2179, UM2861, UM3115, UM3651,
  UM3601, UM3599, UM3276, UM3417, UM2206, UM2505) — (c) STMicroelectronics,
  no license stated; header pin tables transcribed manually from the cited
  manuals.
- **KiCad MR 2045 / ST_Morpho_and_Zio_Connectors_144_STLink** — CC-BY-SA-4.0
  with KiCad libraries exception (MB1137 Nucleo-144 pad coordinates/outline).
- **barafael/nucleo32-kicad** — MIT (MB1180 Nucleo-32 pad coordinates).
- **RM0008** (STMicroelectronics reference manual, Rev 21) —
  (c) STMicroelectronics, no license stated; factual `AFIO_MAPR` /
  `AFIO_MAPR2` remap register mapping only, attached to STM32F1 canonical MCUs
  and reported in `reports/f1_remap.md`.

## Generated artifacts

- `symbols/STM32_MCU_*.kicad_sym` — generated from ST pin/GPIO data and
  modm-devices (C5/G5/H7P); `Footprint`, `Datasheet` and `ki_fp_filters`
  property values reused from stock KiCad STM32 symbols where the concrete part
  matches, plus curated exact stock-footprint package mappings (92 symbols, 8
  packages); hidden `Manufacturer`/`MPN` metadata; alternate pin names and AF
  numbers from ST signal/GPIO data.
- `symbols/STM32_Boards.kicad_sym` — generated from curated header tables and
  ST `.ioc` used-pin lists.
- `footprints/STM32_Boards.pretty/` — generated from measured geometry in the
  source data (KiCad-derived, vendor repos, KiCad MR 2045, barafael/nucleo32-kicad),
  with `F.Fab`/`F.CrtYd` outlines where the board outline is measured and a
  3D model reference.
- `previews/` — rendered by `kicad-cli` from the generated symbols.

Full source list, pinned commits and licenses: `reports/summary.md` in this
package and `SOURCES.md` in the source repository.
"""


def kicad_cli_base() -> list[str]:
    if shutil.which("kicad-cli"):
        return ["kicad-cli"]
    if shutil.which("flatpak"):
        return ["flatpak", "run", "--command=kicad-cli", "org.kicad.KiCad"]
    raise SystemExit("error: kicad-cli not found (PATH or Flatpak org.kicad.KiCad)")


def export_svg(cli: list[str], lib: Path, symbol: str, out_dir: Path, name: str) -> bool:
    env = os.environ.copy()
    runtime = f"/run/user/{os.getuid()}"
    if "XDG_RUNTIME_DIR" not in env and Path(runtime).exists():
        env["XDG_RUNTIME_DIR"] = runtime
    proc = subprocess.run(
        cli + ["sym", "export", "svg", "--output", str(out_dir), "--symbol", symbol, str(lib)],
        capture_output=True,
        text=True,
        timeout=120,
        env=env,
    )
    produced = out_dir / f"{symbol.replace('/', '_')}_unit1.svg"
    if proc.returncode != 0 or not produced.exists():
        return False
    # kicad-cli embeds the export timestamp in the SVG title; pin it so the
    # release zip is deterministic.
    svg = re.sub(
        r"(<title>[^<]* date )\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d( </title>)",
        r"\g<1>2026-12-23T00:00:00\g<2>",
        produced.read_text(encoding="utf-8"),
    )
    (out_dir / f"{name}.svg").write_text(svg, encoding="utf-8")
    produced.unlink()
    return True


def representative_mcu_symbol(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    blocks = re.split(r'(?=^\t\(symbol ")', text, flags=re.M)[1:]
    leaves = []
    bases = []
    for block in blocks:
        match = re.match(r'\t\(symbol "([^"]+)"', block)
        if not match:
            continue
        (leaves if "\n\t\t(extends " in block[:300] else bases).append(match.group(1))
    return sorted(leaves or bases)[0]


def symbol_table(symbols: list[Path]) -> str:
    lines = ["(sym_lib_table", "\t(version 7)"]
    for path in symbols:
        if path.stem == "STM32_Boards":
            descr = "STM32 board symbols"
        else:
            family = path.stem.removeprefix("STM32_MCU_")
            descr = f"STM32 MCU symbols ({family})"
        lines.append(
            f'\t(lib (name "{path.stem}") (type "KiCad") '
            f'(uri "${{STLIB}}/symbols/{path.name}") (options "") (descr "{descr}"))'
        )
    lines.append(")")
    return "\n".join(lines) + "\n"


def footprint_table() -> str:
    return (
        "(fp_lib_table\n"
        "\t(version 7)\n"
        '\t(lib (name "STM32_Boards") (type "KiCad") '
        '(uri "${STLIB}/footprints/STM32_Boards.pretty") (options "") '
        '(descr "Measured STM32 board footprints"))\n'
        ")\n"
    )


def write_zip(path: Path, files: list[tuple[str, Path]]) -> None:
    stamp = (2026, 12, 23, 0, 0, 0)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for arcname, source in sorted(files):
            info = zipfile.ZipInfo(arcname, date_time=stamp)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, source.read_bytes())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="1.0.0")
    parser.add_argument("--skip-previews", action="store_true", help="package without SVG previews")
    args = parser.parse_args()

    sym_files = sorted(KICAD_SYMBOLS.glob("*.kicad_sym"))
    mcu_files = [path for path in sym_files if path.name.startswith("STM32_MCU_")]
    board_file = KICAD_SYMBOLS / "STM32_Boards.kicad_sym"
    fp_files = sorted(KICAD_FOOTPRINTS.glob("*.kicad_mod"))
    if not mcu_files or not board_file.exists() or not fp_files:
        raise SystemExit("error: generated KiCad libraries missing; run scripts/rebuild.sh generate")

    cache = Path.home() / ".cache"
    cache.mkdir(parents=True, exist_ok=True)
    # Flatpak's kicad-cli sandbox cannot see /tmp, so stage under ~/.cache.
    stage = Path(tempfile.mkdtemp(prefix="stm32-kicad-release-", dir=cache))
    try:
        top = stage / "stm32-kicad-library"
        (top / "symbols").mkdir(parents=True)
        (top / "footprints" / "STM32_Boards.pretty").mkdir(parents=True)
        (top / "tables").mkdir()
        (top / "reports").mkdir()
        files: list[tuple[str, Path]] = []

        installer = ROOT / "scripts" / "install_kicad.py"
        if not installer.is_file():
            raise SystemExit("error: scripts/install_kicad.py missing")
        shutil.copy2(installer, top / "install.py")
        files.append(("stm32-kicad-library/install.py", top / "install.py"))
        license_file = ROOT / "LICENSE"
        if not license_file.is_file():
            raise SystemExit("error: LICENSE missing")
        shutil.copy2(license_file, top / "LICENSE")
        files.append(("stm32-kicad-library/LICENSE", top / "LICENSE"))

        for path in sym_files:
            target = top / "symbols" / path.name
            shutil.copy2(path, target)
            files.append((f"stm32-kicad-library/symbols/{path.name}", target))
        for path in fp_files:
            target = top / "footprints" / "STM32_Boards.pretty" / path.name
            shutil.copy2(path, target)
            files.append((f"stm32-kicad-library/footprints/STM32_Boards.pretty/{path.name}", target))

        for name, content in (
            ("INSTALL.md", INSTALL),
            ("NOTICE.md", NOTICE),
            ("VERSION", f"{args.version}\n"),
            ("tables/sym-lib-table", symbol_table(sym_files)),
            ("tables/fp-lib-table", footprint_table()),
        ):
            target = top / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            files.append((f"stm32-kicad-library/{name}", target))

        for name in (
            "summary.md",
            "verification.md",
            "footprint_mapping.csv",
            "unmatched_footprints.csv",
            "missing_dims.csv",
            "f1_remap.md",
        ):
            source = GEN / name
            if source.exists():
                target = top / "reports" / name
                shutil.copy2(source, target)
                files.append((f"stm32-kicad-library/reports/{name}", target))

        preview_count = 0
        if not args.skip_previews:
            cli = kicad_cli_base()
            svg_dir = stage / "svg-work"
            svg_dir.mkdir()
            preview_dir = top / "previews"
            preview_dir.mkdir()
            selections: list[tuple[Path, str, str]] = []
            for path in mcu_files:
                selections.append((path, representative_mcu_symbol(path), f"MCU_{path.stem}"))
            for board in REPRESENTATIVE_BOARDS:
                selections.append((board_file, board, f"Board_{board}"))
            for lib, symbol, label in selections:
                if export_svg(cli, lib, symbol, svg_dir, label):
                    target = preview_dir / f"{label}.svg"
                    shutil.move(svg_dir / f"{label}.svg", target)
                    files.append((f"stm32-kicad-library/previews/{label}.svg", target))
                    preview_count += 1
                else:
                    print(f"warning: preview export failed for {symbol}", file=sys.stderr)

        DIST.mkdir(parents=True, exist_ok=True)
        zip_path = DIST / f"stm32-kicad-library-v{args.version}.zip"
        write_zip(zip_path, files)
        digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        (DIST / f"stm32-kicad-library-v{args.version}.sha256").write_text(
            f"{digest}  {zip_path.name}\n", encoding="utf-8"
        )
        print(
            f"package_release: {zip_path} ({zip_path.stat().st_size / 1_000_000:.1f} MB, "
            f"{len(files)} files: {len(mcu_files)} MCU libs + 1 board lib, "
            f"{len(fp_files)} footprints, {preview_count} previews)"
        )
        print(f"  sha256: {digest}")
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
