# STM32 KiCad quality gaps — first implementation slice

**Goal:** land concrete, verifiable improvements across footprints, F1 AFIO remap
data, KLC metadata, and verification/CI.

**Architecture:** keep the pinned-source pipeline; curated data lives in
`data/curated/` and is applied deterministically during rebuild. Generated
outputs remain under `gen/`/`kicad/` and are not hand-edited.

## Tasks

- [x] Add `data/curated/package_footprints.json` mapping 8 unique ST package
      names to official KiCad footprints and merge it in
      `scripts/generate_kicad_mcu.py` as `curated_package`.
- [x] Extend `scripts/generate_kicad_mod.py` with `F.Fab` outline, `F.CrtYd`
      outline (when board outline is measured), and 3D model reference.
- [x] Add RM0008-derived `data/curated/stm32f1_afio_remap.json`,
      `scripts/apply_f1_remap.py`, MCU schema support, and `gen/f1_remap.md`
      report; populate all 58 F1 canonical documents.
- [x] Add `Manufacturer`/`MPN` symbol properties and pin-name cleanup in
      `scripts/kicad_common.py` and the MCU symbol generator.
- [x] Extend `scripts/verify_outputs.py` with semantic MCU pin readback,
      metadata checks, footprint existence, footprint KLC metadata, conflict
      report sanity checks, and `--skip-kicad` for CI.
- [x] Add unit tests for `kicad_common`, F1 remap application, curated package
      mapping, and board footprint emission.
- [x] Add `.github/workflows/verify.yml` running tests and pure-Python
      verification; update docs and run full verification.

## Verification

- `make test`
- `python3 scripts/rebuild.sh generate && python3 scripts/report.py && python3 scripts/verify_outputs.py`
- `python3 scripts/verify_outputs.py --skip-kicad`

## Results (2026-12-25)

- Footprint mapping: 2,290 official-symbol + 92 curated package (8 packages) +
  588 unique package = 2,970 mapped; 313 unmapped listed in
  `gen/unmatched_footprints.csv`.
- Board footprints: all 31 carry Reference/Value/Datasheet/Description, a 3D
  model reference and through-hole attr; the 24 outlined boards have matching
  4-line `Edge.Cuts`, `F.Fab` and `F.CrtYd` outlines.
- STM32F1: RM0008 `AFIO_MAPR`/`AFIO_MAPR2` metadata (29 fields, 2 registers)
  attached to all 58 F1 canonical MCU documents; `gen/f1_remap.md` generated.
- Symbols: 3,283 concrete MCU symbols carry hidden `Manufacturer` and `MPN`;
  `NRST (NRST)`, `VSS (exposed pad)`, `PB3(JTDO/TRACESWO)` and similar pin
  decorations are cleaned while `NRST(PB11)` and the stock-style slash-remap
  names (`PA11/PA9`) are preserved.
- Verification: 25/25 checks pass including 351,183-pin semantic read-back,
  metadata, remap, conflict-log and footprint-reference checks
  (`gen/verification.md`); `make test` passes 24/24 at original completion and
  26/26 after the follow-up.
- CI: `.github/workflows/verify.yml` runs unit tests and
  `scripts/verify_outputs.py --skip-kicad`.

## Follow-up (2026-12-26)

- `scripts/fetch.sh` now replaces stale symlinks and clones all seven pinned
  sources, sparse-checking out the STM32 symbol directories and used footprint
  libraries from `kicad-symbols`/`kicad-footprints`.
- `generate_kicad_mcu.py` and `verify_outputs.py` prefer the pinned
  `data/raw/` checkouts over locally installed KiCad libraries (installed
  libraries remain a fallback).
- `make clean && make rebuild` succeeded from raw sources alone in 2m27s with
  25/25 checks; canonical and `kicad/` outputs are byte-identical to committed
  outputs (only clean-build `data/canonical/index.json` records the 9 merged
  duplicate `.ioc` variants). `make test` passes 26/26.
