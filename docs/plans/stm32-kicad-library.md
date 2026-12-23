# STM32 KiCad Library — Implementation Plan

**Goal:** the biggest STM32 library for KiCad — installable KiCad 10 symbol
libraries covering concrete STM32 MCU parts and STM32 board symbols, generated
deterministically from pinned upstream sources with no Proteus/DXF side outputs.

**Architecture:** Pure-Python deterministic pipeline (`scripts/`) reads pinned
source repos (`~/stm32-kicad-research/resources`, recorded in `SOURCES.md`) →
canonical JSON per board/MCU (`data/canonical/`, schema-validated) → generated
`kicad/symbols/*.kicad_sym`, `kicad/footprints/STM32_Boards.pretty/*.kicad_mod`,
`gen/pinout/` and reports. Single entry `scripts/rebuild.sh`; KiCad CLI
validation in `verify_outputs.py`.

## Current state (v1)

- **MCU symbols:** 2,940 concrete STM32 part symbols in 28 family libraries
  (`STM32_MCU_<family>.kicad_sym`), emitted as 545 shared parent symbols with
  `extends` leaves plus standalone bases. Pin electrical types from ST pin data;
  alternate pin names from ST signals; Footprint/Datasheet reused from stock
  KiCad STM32 symbols where the concrete part matches, unique package fallback
  otherwise (2,664 mapped, 276 blank and reported in
  `gen/unmatched_footprints.csv`).
- **Board symbols:** 243 boards with real pin data in
  `STM32_Boards.kicad_sym` (83 header-mapped, 160 used-pin boards; connector-
  prefixed pin numbers where headers share positions). 217 zero-pin boards are
  omitted instead of emitting stubs.
- **Board footprints:** 31 measured board footprints in `STM32_Boards.pretty`
  with pads matching symbol pin numbers: 24 with an `Edge.Cuts` outline and 7
  pads-only Nucleo-32 boards (outline unknown, not guessed). 3 WeAct boards
  with an outline but no pad data have no footprint; gaps are listed in
  `gen/missing_dims.csv`.
- **Validation:** `gen/verification.md` checks schema/coverage/pin uniqueness,
  footprint/symbol pairing, unmatched-footprint report, and runs
  `kicad-cli` 10 symbol/footprint upgrade + SVG export on temp copies.
- **Release package:** `make package` writes `dist/stm32-kicad-library-v1.0.0.zip`
  (+ `.sha256`): 29 symbol libraries, 31 footprints, 36 preview SVGs,
  `${STLIB}` table snippets, install docs, per-source NOTICE and reports.
- **Pinout tables:** 460 per-board CSV/MD pairs under `gen/pinout/`.

## File layout

```
data/canonical/            canonical boards + MCUs (generated, schema-validated)
data/curated/              human/vendor header maps and outlines
gen/                       summary, verification, mapping reports, pinout tables
kicad/symbols/             STM32_MCU_<family>.kicad_sym (28) + STM32_Boards.kicad_sym
kicad/footprints/          STM32_Boards.pretty (31 measured footprints)
schema/                    JSON Schemas + validate.py
scripts/                   fetch, parse, merge, generate, report, verify, package
docs/                      plan, specs, tooling notes
```

## Deferred to later coverage work (manual transcription only)

- Transcribe board pin tables from cited ST manuals (never guess geometry):
  UM2206 (3 L4 boards), UM2505 (3 G4 boards), then UM2953, UM2591, UM2397,
  UM3121, UM3062, UM3343/44/45, UM2823, UM3610, UM3103, UM3301, UM3448, UM3418,
  UM3580 to grow board coverage from 243 toward 460 symbols.
- Rename GitHub repo from `stm32-proteus-library` to `stm32-kicad-library` at
  release time and push the v1.0.0 release.
