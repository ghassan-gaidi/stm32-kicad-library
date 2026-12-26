# STM32 KiCad Library — Implementation Plan

**Goal:** the biggest STM32 library for KiCad — installable KiCad 10 symbol
libraries covering concrete STM32 MCU parts and STM32 board symbols, generated
deterministically from pinned upstream sources with KiCad-only outputs.

**Architecture:** Pure-Python deterministic pipeline (`scripts/`) reads pinned
source repos (default `~/stm32-kicad-research/resources`, recorded in
`SOURCES.md`) → canonical JSON per board/MCU (`data/canonical/`,
schema-validated) → generated
`kicad/symbols/*.kicad_sym`, `kicad/footprints/STM32_Boards.pretty/*.kicad_mod`,
`gen/pinout/` and reports. Single entry `scripts/rebuild.sh`; KiCad CLI
validation in `verify_outputs.py`.

## Current state (v1)

- **MCU symbols:** 3,283 concrete STM32 part symbols in 30 family libraries
  (`STM32_MCU_<family>.kicad_sym`) from 2,625 canonical MCU documents (2,282
  from ST pin data with ST GPIO AF numbers, 343 from modm-devices for
  C5/G5/H7P), emitted as 545 shared parent symbols with `extends` leaves plus
  standalone bases. Pin electrical types from ST pin data; alternate pin names
  from ST signals; Footprint/Datasheet/ki_fp_filters reused from stock KiCad
  STM32 symbols where the concrete part matches (2,290), unique package
  curated package mapping adds 92 (8 packages), unique package fallback adds
  588 (2,970 mapped; all mapped symbols and 31 board symbols carry
  `ki_fp_filters`), 313 blank and reported in
  `gen/unmatched_footprints.csv`. Every concrete MCU symbol carries hidden
  `Manufacturer` (`STMicroelectronics`) and `MPN` properties; pin-name
  normalization removes redundant decorations. All 58 STM32F1 MCU documents
  carry RM0008 `AFIO_MAPR`/`AFIO_MAPR2` remap metadata (29 fields; see
  `gen/f1_remap.md`).
- **Board symbols:** 243 boards with real pin data in
  `STM32_Boards.kicad_sym` (89 header-mapped, 154 used-pin boards; connector-
  prefixed pin numbers where headers share positions). 217 zero-pin boards are
  omitted instead of emitting stubs.
- **Board footprints:** 31 measured board footprints in `STM32_Boards.pretty`
  with pads matching symbol pin numbers: 24 with `Edge.Cuts`/`F.Fab`/`F.CrtYd`
  outlines and 7 pads-only Nucleo-32 boards (outline unknown, not guessed);
  every footprint has Reference/Value/Datasheet/Description properties, a
  `through_hole` attribute and a 3D model reference (STEP files are not
  bundled). 3 WeAct boards with an outline but no pad data have no footprint;
  gaps are listed in `gen/missing_dims.csv`.
- **Validation:** `gen/verification.md` runs 25 checks: schema/coverage,
  `ki_fp_filters`, semantic pin read-back (351,183 pins), `Manufacturer`/`MPN`
  metadata, STM32F1 remap metadata, conflict-log consistency,
  footprint/symbol pairing, footprint drawing metadata and references,
  unmatched-footprint report, and `kicad-cli` 10 symbol/footprint upgrade + SVG
  export on temp copies; `--skip-kicad` runs the pure-Python checks for CI.
- **Release package:** `make package` writes `dist/stm32-kicad-library-v1.0.0.zip`
  (+ `.sha256`): 31 symbol libraries (30 MCU family libs + 1 board lib), 31
  footprints, 38 preview SVGs, `${STLIB}` table snippets, install docs,
  per-source NOTICE and reports. Published v1.0.0 assets were refreshed on
  2026-12-26 (zip sha256
  `db3270799622225167ba0bdb162586b9dd57945e0e4bf528d0c3ec811762ea62`).
- **Reproducible rebuild:** `scripts/fetch.sh` populates `data/raw/` from all
  seven pinned commits, sparse-checking out the STM32 symbol directories and
  the seven footprint libraries used. `make clean && make rebuild` regenerates
  canonical, `gen/` and `kicad/` from those raw checkouts alone (verified
  2026-12-26: 2,625 MCU + 460 board docs, 3,283 symbols, 31 footprints, 25/25
  checks); locally installed KiCad stock libraries are only a fallback.
- **Pinout tables:** 460 per-board CSV/MD pairs under `gen/pinout/`.
- **Installer:** `scripts/install_kicad.py` (also `install.py` in release zips)
  copies libraries to `~/kicad-libs/stm32-kicad-library` and updates KiCad 10
  `sym-lib-table`/`fp-lib-table` entries.
- **Tests / CI:** 26 unit tests in `tests/` (installer, curated package map, F1
  remap application, pin-name cleanup, board footprints, verification parsers,
  pinned source resolution) run via `make test`;
  `.github/workflows/verify.yml` runs the tests and
  `scripts/verify_outputs.py --skip-kicad`.
- **License:** original scripts, tests, schemas and documentation are MIT
  (`LICENSE`); generated artifacts retain upstream terms in `SOURCES.md`.
  Previously used unlicensed sources (piit79, WeAct G474, ST manual pin tables)
  are kept as-is with attribution.

## File layout

```
data/canonical/            canonical boards + MCUs (generated, schema-validated)
data/curated/              human/vendor header maps and outlines
gen/                       summary, verification, mapping reports, pinout tables
kicad/symbols/             STM32_MCU_<family>.kicad_sym (30) + STM32_Boards.kicad_sym
kicad/footprints/          STM32_Boards.pretty (31 measured footprints)
schema/                    JSON Schemas + validate.py
scripts/                   fetch, parse, merge, generate, report, verify, package, install
tests/                     installer, generator and verification parser tests
.github/workflows/         CI verification workflow
docs/                      plan, specs, tooling notes
```

## Remaining work

- Transcribe board pin tables from cited ST manuals (never guess geometry):
  UM2953, UM2591, UM2397, UM3121, UM3062, UM3343/44/45, UM2823, UM3610,
  UM3103, UM3301, UM3448, UM3418, UM3580 to grow header-mapped coverage beyond
  89 and add pin data for the 217 zero-pin boards.
- Resolve the remaining 313 unmatched MCU footprints and measured pad geometry
  for the 3 outline-only WeAct boards.
- Add ERC/KLC lint checks beyond the current semantic read-back and structural
  verification, and parser/generator coverage for every source parser.
