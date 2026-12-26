<div align="center">
  <h1>STM32 KiCad Library</h1>

  <p><strong>The biggest STM32 symbol library for KiCad</strong><br>
  3,283 concrete MCU symbols across 30 family libraries, 243 board symbols and 31 measured board footprints, generated reproducibly from pinned upstream data.</p>

  <p>
    <a href="https://github.com/ghassan-gaidi/stm32-kicad-library/releases"><img alt="Latest release" src="https://img.shields.io/github/v/release/ghassan-gaidi/stm32-kicad-library?style=flat-square&labelColor=3B352C&color=840000"></a>
    <a href="https://github.com/ghassan-gaidi/stm32-kicad-library/actions/workflows/verify.yml"><img alt="Verify" src="https://github.com/ghassan-gaidi/stm32-kicad-library/actions/workflows/verify.yml/badge.svg"></a>
    <img alt="KiCad 10" src="https://img.shields.io/badge/KiCad-10-840000?style=flat-square&labelColor=3B352C">
    <img alt="MCU symbols: 3,283" src="https://img.shields.io/badge/MCU%20symbols-3%2C283-0F6B6B?style=flat-square&labelColor=3B352C">
    <img alt="Board symbols: 243" src="https://img.shields.io/badge/Board%20symbols-243-7A5E00?style=flat-square&labelColor=3B352C">
    <img alt="Footprints: 31" src="https://img.shields.io/badge/Footprints-31-2F6B3A?style=flat-square&labelColor=3B352C">
  </p>

  <img src="docs/images/readme-hero.png" alt="Rendered KiCad symbols from the library: STM32L011D3Px, STM32C011F4Px and STM32F100C4Tx MCUs beside BlackPill and BluePill board symbols" width="100%">
</div>

## Contents

| Artifact | Count | Location |
|---|:---:|---|
| MCU family symbol libraries | 30 | `kicad/symbols/STM32_MCU_*.kicad_sym` |
| Concrete MCU symbols | 3,283 | plus 545 shared parent symbols with `extends` |
| Board symbol library | 1 | `kicad/symbols/STM32_Boards.kicad_sym` |
| Board symbols (boards with real pin data) | 243 | 89 header-mapped, 154 used-pin |
| Measured board footprints | 31 | `kicad/footprints/STM32_Boards.pretty/` (24 with `Edge.Cuts` outline, 7 pads-only) |
| Pinout tables | 460 | `gen/pinout/<slug>.csv` + `.md` |
| Canonical board / MCU documents | 460 / 2,625 | `data/canonical/` |
| Verification checks | 25 | `gen/verification.md` (22 pure-Python with `--skip-kicad`) |
| Unit tests | 26 | `make test`; run in CI with pure-Python verification |

## Why this library

Official KiCad libraries provide 20 STM32 symbol libraries with 2,820 symbols
(2,290 of which match concrete parts here) and 13 STM32 module symbols, with
little board-level coverage. This project normalizes ST pin data, ST board
`.ioc` files, modm-devices STM32C5/G5/H7P pin data, vendor header maps,
PlatformIO metadata, Arduino pin names and KiCad footprint geometry into one
canonical document per board and MCU, records where every field came from, and
generates installable KiCad 10 libraries:

- **MCU symbols** (`STM32_MCU_<family>.kicad_sym`): one symbol per concrete
  part name (`st_ref_name` expansion). Parts sharing a pinout use a parent
  symbol with `extends` leaves; pin electrical types come from ST pin data
  (`I/O`→bidirectional, `Power`→power_in, `Reset`/`Boot`→input, `NC`→no_connect);
  alternate pin names and AF numbers come from ST signals and GPIO XML (modm
  devices for C5/G5/H7P). Stock KiCad `Footprint`/`Datasheet` values and
  `ki_fp_filters` are reused for matching parts (2,290), 92 more get exact
  ST-prefixed official KiCad footprints through curated package mappings (8
  packages), unique package matches add 588 (2,970 mapped), and the remaining
  313 are left blank and listed in
  [`gen/unmatched_footprints.csv`](gen/unmatched_footprints.csv).
  All 2,970 concrete symbols with a footprint and all 31 board symbols with a
  footprint carry a `ki_fp_filters` property. Every concrete MCU symbol also
  carries hidden `Manufacturer` (`STMicroelectronics`) and `MPN` (part name)
  properties; redundant pin-name decorations (`NRST (NRST)`,
  `VSS (exposed pad)`, `PB3(JTDO/TRACESWO)`) are cleaned while dual-name forms
  (`NRST(PB11)`, `PA11/PA9`) are preserved.
- **F1 remap metadata:** all 58 STM32F1 MCU documents include the RM0008
  `AFIO_MAPR`/`AFIO_MAPR2` remap fields (29 fields) so pinout tools can
  distinguish default and remapped F1 alternate functions; see
  [`gen/f1_remap.md`](gen/f1_remap.md).
- **Board symbols** (`STM32_Boards.kicad_sym`): only the 243 boards with real
  pin data; header-mapped boards use connector-prefixed pin numbers
  (`CN7-1` style) when headers share positions. The 217 zero-pin boards are
  omitted rather than emitted as stubs.
- **Board footprints** (`STM32_Boards.pretty`): only the 31 boards with measured
  pad coordinates, emitted with pads matching the symbol pin numbers; the
  measured board outline is drawn on `Edge.Cuts`, `F.Fab` and `F.CrtYd` for
  the 24 that have one (7 Nucleo-32 boards are pads-only, outline unknown and
  not guessed). Mounting holes are included where measured; every footprint
  carries `Reference`/`Value`/`Datasheet`/`Description` properties, a
  `through_hole` attribute and a 3D model reference
  (`${KICAD10_3DMODEL_DIR}/STM32_Boards.3dshapes/<slug>.step`; STEP files are
  not bundled).

Nothing in `data/canonical/`, `gen/`, or `kicad/` is hand-edited; it is all
rewritten by `make rebuild` from committed inputs. Human inputs are
`data/curated/`, `scripts/`, `tests/`, `schema/`, `sources.json`, `SOURCES.md`,
`Makefile`, `.github/` and `docs/`.

## Install

### Quick install (release package)

```bash
unzip stm32-kicad-library-v1.0.0.zip
cd stm32-kicad-library
python3 install.py
```

`install.py` copies the libraries to `~/kicad-libs/stm32-kicad-library` and
registers all 31 symbol libraries and the `STM32_Boards` footprint library in
every detected KiCad 10 configuration (Linux native and Flatpak, macOS,
Windows). It is idempotent and backs up any library table it modifies.

| Option | Effect |
|---|---|
| `--dry-run` | Print planned copies and table edits without writing |
| `--uninstall` | Remove managed table entries and the destination folder |
| `--dest PATH` | Install somewhere other than `~/kicad-libs/stm32-kicad-library` |
| `--config-dir PATH` | Target a specific KiCad version config directory (repeatable) |

From a checkout, run `python3 scripts/install_kicad.py`.

<details>
<summary>Manual installation (step by step)</summary>

Release packages are self-contained; from a checkout you can add the libraries
directly instead of running the installer:

1. Symbol libraries: **Preferences → Manage Symbol Libraries → Add Existing**
   and add every `.kicad_sym` from `symbols/` (release package) or
   `kicad/symbols/` (checkout); nickname = filename without extension, e.g.
   `STM32_MCU_F1`, `STM32_Boards`.
2. Footprint library: **Preferences → Manage Footprint Libraries → Add
   Existing** and add `footprints/STM32_Boards.pretty` (release package) or
   `kicad/footprints/STM32_Boards.pretty` (checkout) with nickname
   `STM32_Boards`.

</details>

See [`docs/tooling.md`](docs/tooling.md) for tool versions and verification.

## Rebuild

```bash
make rebuild                 # fetch → normalize → validate → generate → report
make clean && make rebuild   # full rebuild from data/raw/ only
make verify                  # coverage + kicad-cli parse/upgrade/SVG checks
```

Requirements: `python3` (stdlib only), `git`, `bash`, network access for the
initial `make fetch`, and `kicad-cli` (via PATH or Flatpak `org.kicad.KiCad`)
for `report`/`verify` and package SVG previews. `make fetch` populates
`data/raw/` from all seven pinned sources and sparse-checks only the STM32
symbol directories and footprint libraries needed from `kicad-symbols` /
`kicad-footprints`; stale symlinks are replaced. A clean rebuild from raw
sources was verified in ~2.5 minutes (25/25 checks). Locally installed KiCad
stock libraries are only a fallback when `data/raw/` is absent.
`python3 scripts/verify_outputs.py --skip-kicad` runs the 22 pure-Python checks
used by CI when KiCad is unavailable.

<details>
<summary>Single stages</summary>

```bash
make fetch        # link/clone pinned upstream repos into data/raw
make normalize    # parse every source, merge into data/canonical/
make validate     # JSON-schema validate every canonical document
make generate     # pinout tables, MCU/board symbol libraries, board footprints
make report       # gen/summary.md + gen/verification.md (runs verify)
make verify       # coverage + kicad-cli parse/upgrade/SVG checks
make package      # dist/stm32-kicad-library-v1.0.0.zip + .sha256
make test         # installer and generator/verification unit tests
```

</details>

`make package` bundles the symbol libraries, measured footprints, representative
SVG previews, `sym-lib-table`/`fp-lib-table` snippets (using `${STLIB}`), install
instructions and per-source NOTICE under `dist/`.

## Verification and CI

`python3 scripts/verify_outputs.py` runs 25 acceptance checks and writes
[`gen/verification.md`](gen/verification.md): schema and coverage, unique pin
numbers, `ki_fp_filters`, semantic read-back of 351,183 pins from canonical MCU
documents, hidden `Manufacturer`/`MPN` metadata, STM32F1 AFIO remap metadata,
conflict-log consistency, board coverage and measured footprints, footprint
metadata and stock-footprint references, unmatched-footprint reporting, and
`kicad-cli 10.0.9` parse/upgrade/SVG checks. `--skip-kicad` runs the 22
pure-Python checks. `make test` runs 26 stdlib unit tests (installer, curated
package mapping, F1 remap, pin-name cleanup, board footprint emission,
verification parsers and pinned source resolution). `.github/workflows/verify.yml`
runs the unit tests and pure-Python checks on every push.

## Pipeline

```mermaid
flowchart LR
    subgraph SRC["Pinned sources"]
      A1["STM32_open_pin_data<br/>ST pin DB + GPIO AF + .ioc"]
      A2["modm-devices<br/>C5/G5/H7P pins + AF"]
      A3["platform-ststm32<br/>board metadata"]
      A4["Arduino_Core_STM32<br/>variant names"]
      A5["Kicad-STM32 + kicad libs<br/>footprint geometry"]
      A6["Vendor manuals / schematics<br/>curated headers"]
    end
    A1 & A2 & A3 & A4 & A5 & A6 --> N["parse_*.py<br/>normalize"]
    N --> M["merge.py<br/>field-wise precedence"]
    M --> C[("data/canonical<br/>boards + mcus")]
    C --> V["JSON Schema validate"]
    V --> G["generate_*.py"]
    G --> O1["kicad/symbols/*.kicad_sym"]
    G --> O2["kicad/footprints/*.pretty"]
    G --> O3["gen/pinout/*.csv + .md"]
    G --> R["gen/summary.md + mapping reports"]
    O1 & O2 --> K["kicad-cli verify<br/>parse/upgrade/SVG"]
```

Every canonical document carries a `provenance` map naming the source repo,
commit and license for each field group, so a value can always be traced back.

## Repository layout

```
data/normalized/       intermediate per-source extracts (regenerated, committed)
data/canonical/        canonical boards + MCUs (regenerated, committed)
  conflicts.csv        every field where sources disagreed, with the winner
data/curated/          manually transcribed vendor pin tables, package footprint map, F1 remap
gen/                   pinout tables, summary, verification, mapping reports
kicad/                 generated installable KiCad libraries
  symbols/             30 MCU family libs + STM32_Boards.kicad_sym
  footprints/          STM32_Boards.pretty (31 measured boards)
schema/                JSON Schemas + validate.py
scripts/               fetch, parse, merge, generate, report, verify, package, install
tests/                 installer, generator and verification parser tests
.github/workflows/     CI: unit tests + pure-Python verification (--skip-kicad)
docs/                  plan, specs, tooling notes
SOURCES.md             pinned sources, commits, licenses
```

## Coverage and known gaps

- **MCU coverage:** 3,283 concrete parts across 30 families (`C0` `C5` `F0`
  `F1` `F2` `F3` `F4` `F7` `G0` `G4` `G5` `H5` `H7` `L0` `L1` `L4` `L4+` `L5`
  `MP1` `MP2` `N6` `U0` `U3` `U5` `WB` `WB0` `WBA` `WL` `WL3` `WL4`), including
  newer families missing from the stock KiCad STM32 libraries.
- **Board coverage:** 243 of 460 canonical boards have real pin data today (89
  header-mapped from cited ST manuals and vendor sources, 154 from ST `.ioc`
  used pins). The remaining 217 have no pin source yet and are omitted, not
  stubbed.
- **Footprint gaps:** 313 MCU symbols have no matching stock footprint (new
  packages / BGA variants) and are listed in
  [`gen/unmatched_footprints.csv`](gen/unmatched_footprints.csv); 31 boards
  have measured pads ([`gen/missing_dims.csv`](gen/missing_dims.csv) lists the
  gaps, including 3 WeAct boards with an outline but no pad coordinates and 7
  pads-only Nucleo-32 boards without an outline).
- **Datasheets:** 2,290 concrete MCU symbols reuse the official KiCad ST
  datasheet URL; unmatched parts leave the property blank.
- **F1 AF numbers:** F1 parts use legacy AFIO remapping and ST's GPIO XML
  carries no numeric AF numbers for F1, so per-pin AF lists are empty (58
  documents); the RM0008 remap register fields are attached separately in
  canonical documents and [`gen/f1_remap.md`](gen/f1_remap.md).
- **C5/G5/H7P:** 343 MCU documents and 343 concrete symbols (plus new C5/G5
  family libraries) come from modm-devices, since ST open pin data has no
  entries for these families yet.

> [!NOTE]
> Missing data is left blank or tagged, never guessed.

## FAQ

### What is the STM32 KiCad Library?

It is a KiCad 10 symbol and footprint library for STM32 microcontrollers and
STM32 development boards. It contains 3,283 concrete MCU symbols in 30 family
libraries, 243 board symbols and 31 measured board footprints, generated from
pinned ST and vendor sources and rebuilt reproducibly with `make rebuild`.

### Does KiCad already include STM32 symbols?

KiCad's official libraries include 20 STM32 symbol libraries with 2,820 symbols
(2,290 match concrete parts here) and 13 STM32 module symbols, with little
board-level coverage. This library provides broader concrete part coverage
(including newer families such as C0, C5, G0, G4, G5, H5, H7, L4+, MP1, MP2,
N6, U0, U3, U5, WB, WBA, WL3 and WL4), 243 board symbols and 31 measured board
footprints.

### Which STM32 parts and boards are covered?

MCU symbols cover STM32C0, C5, F0, F1, F2, F3, F4, F7, G0, G4, G5, H5, H7
(including H7P), L0, L1, L4, L4+, L5, MP1, MP2, N6, U0, U3, U5, WB, WB0, WBA,
WL, WL3 and WL4 — 3,283 concrete parts. Common parts such as STM32F103C8T6,
STM32F401CCU6, STM32F411CEU6, STM32G071RBT6, STM32H743VIT6 and STM32L476RGT6
are covered under KiCad-style part names (for example `STM32F103C8Tx`). Board
symbols cover 243 boards, including BluePill, BlackPill, Maple Mini,
Nucleo-32/64/144, Discovery, Olimex and WeAct boards; measured footprints are
provided for 31 boards including BluePill, BlackPill, Maple Mini, Nucleo and
WeAct boards.

### How do I install the STM32 symbols and footprints in KiCad?

Download the release zip, extract it and run `python3 install.py` inside the
extracted folder (from a checkout, run `python3 scripts/install_kicad.py`). The
installer copies the 31 symbol libraries and `STM32_Boards.pretty` into
`~/kicad-libs/stm32-kicad-library` and registers them in every detected KiCad
10 configuration on Linux (native and Flatpak), macOS and Windows. Manual
installation through **Manage Symbol Libraries** and **Manage Footprint
Libraries** is documented above.

### Are MCU footprints included?

No. The package bundles symbol libraries, `STM32_Boards` board symbols and 31
measured board footprints. MCU symbols use KiCad's stock footprints where
available (2,290 official matches, 92 curated package mappings across 8
packages, plus 588 unique-package matches); 313 symbols have no matching stock
footprint and are listed in
[`gen/unmatched_footprints.csv`](gen/unmatched_footprints.csv).

### Is the library generated or hand-edited?

Every file in `data/normalized/`, `data/canonical/`, `gen/` and `kicad/` is
generated by `make rebuild` from pinned upstream commits plus human inputs in
`data/curated/`, `scripts/`, `schema/` and `docs/`. Each canonical document
carries a `provenance` map naming the source repo, commit and license for every
field group.

### Can I use the library in commercial projects?

Original code, tests, schemas and documentation are released under the MIT
License (`LICENSE`). Generated libraries and data combine upstream sources with
different terms: ST data (BSD-3-Clause), modm-devices (MPL-2.0), PlatformIO
metadata (Apache-2.0), STM32duino names (BSD-3-Clause), KiCad libraries
(CC-BY-SA-4.0 with KiCad exception), and previously used unlicensed geometry
(piit79, WeAct G474) kept as-is. Check [`SOURCES.md`](SOURCES.md), each
canonical document's `provenance` map and the package `NOTICE.md` before
redistributing or using a given generated file.

## Sources, attribution and licenses

Rebuild inputs are pinned by commit in [`sources.json`](sources.json) and listed
with commits and licenses in [`SOURCES.md`](SOURCES.md). Research checkouts
default to `~/stm32-kicad-research/resources`; `scripts/fetch.sh` symlinks
existing checkouts into `data/raw/`, or clones each source at its pinned commit
(sparse-checking the KiCad libraries), replacing stale symlinks and reporting
drift. Neither directory is committed.

- ST pin/signal/AF data — BSD-3-Clause (STMicroelectronics)
- modm-devices (STM32C5/G5/H7P pins, packages, memory, AF) — MPL-2.0 (modm-io)
- PlatformIO metadata — Apache-2.0
- STM32duino pin names — BSD-3-Clause (per-file)
- piit79 `Kicad-STM32` geometry — no license file found; used only where
  already present in canonical data with attribution
- KiCad libraries (stock footprints/symbols; footprint reference names and
  datasheet URLs) — CC-BY-SA-4.0 with KiCad exception
- Vendor manuals/pin tables (curated headers) — cited in `SOURCES.md`

> [!IMPORTANT]
> Original scripts, tests, schemas and documentation are **MIT-licensed**
> (`LICENSE`). Generated artifacts still derive from multiple upstream licenses,
> so check `SOURCES.md`, the per-field `provenance` entries in canonical JSON,
> and the per-source NOTICE in release packages before redistributing a given
> generated file. Previously used unlicensed sources are kept as-is with
> attribution.

## Documentation

| Document | Contents |
|---|---|
| [`docs/plans/stm32-kicad-library.md`](docs/plans/stm32-kicad-library.md) | plan, current state, remaining manual transcription work |
| [`docs/specs/canonical-board-schema.md`](docs/specs/canonical-board-schema.md) | canonical board and MCU document contract |
| [`docs/tooling.md`](docs/tooling.md) | toolchain, pinned-library resolution, clean rebuild, KiCad CLI verification and CI notes |
| [`LICENSE`](LICENSE) | MIT license for original scripts, tests, schemas and documentation |
| [`SOURCES.md`](SOURCES.md) | pinned sources, commits, licenses |
| [`gen/summary.md`](gen/summary.md) | build summary and conflict table |
| [`gen/verification.md`](gen/verification.md) | latest acceptance checks |
| [`llms.txt`](llms.txt) | concise machine-readable overview for AI assistants and agents |
