# Tooling (verified 2026-12-26)

| Tool | Version / path | Required |
|---|---|---|
| Python | 3.12.3 | yes |
| jsonschema | 4.10.3 (falls back to internal validator if absent) | optional |
| kicad-cli | 10.0.9 (Flatpak `org.kicad.KiCad`; `flatpak run --command=kicad-cli org.kicad.KiCad`) | yes for `report`/`verify` and package SVG previews |
| KiCad stock symbol libraries | pinned `data/raw/kicad-symbols` @ `eaf473e` (cloned by `scripts/fetch.sh`); override with `STM32_KICAD_SYMBOLS_DIR`; falls back to `/var/lib/flatpak/runtime/org.kicad.KiCad.Library.Symbols/x86_64/stable/active/files/symbols` | yes for `generate` |
| KiCad stock footprint libraries | pinned `data/raw/kicad-footprints` @ `99c3ec9` (sparse checkout by `scripts/fetch.sh`); override with `STM32_KICAD_FOOTPRINTS_DIR`; falls back to `/var/lib/flatpak/runtime/org.kicad.KiCad.Library.Footprints/x86_64/stable/active/files/footprints` | enables stock footprint reference existence check in `verify` |
| make | 4.3 | optional wrapper for `scripts/rebuild.sh` |
| git | 2.43.0 | required by `scripts/fetch.sh` |

The data pipeline is pure Python standard library. `make clean && make rebuild`
reconstructs canonical, generated and report outputs from the pinned checkouts
in `data/raw/` alone; locally installed KiCad stock libraries are only a
fallback when `data/raw/` is absent. Generation reads the pinned
`kicad-symbols` checkout only to reuse `Footprint`, `Datasheet` and
`ki_fp_filters` property values for matching concrete parts; it never edits the
stock libraries or copies stock symbol drawings. `scripts/fetch.sh` replaces
stale symlinks and sparse-checks out only the symbol directories and footprint
libraries needed by the build.

The `verify` stage (also run at the end of `report`, and therefore `make
rebuild`) checks coverage, `ki_fp_filters`, semantic pin read-back against the
canonical MCU documents, `Manufacturer`/`MPN` metadata, STM32F1 AFIO remap
metadata, conflict-log consistency, footprint references and footprint drawing
metadata. It also calls `kicad-cli sym upgrade`, `kicad-cli fp upgrade` and
`kicad-cli sym export svg` on temporary copies under `~/.cache` (the Flatpak
sandbox cannot see `/tmp`) to prove every generated library and footprint
parses in KiCad 10. Pass `--skip-kicad` to `scripts/verify_outputs.py` to run
only the pure-Python checks (used by CI when KiCad is not installed).
`scripts/package_release.py` uses the same `~/.cache` staging for its SVG
previews and writes release archives to ignored `dist/`.

## Installer and tests

`python3 scripts/install_kicad.py` (shipped as `install.py` in release zips)
copies the generated libraries to `~/kicad-libs/stm32-kicad-library` and
registers them in detected KiCad 10 user configs. Stdlib unit tests cover the
installer, curated package mapping, F1 remap application, pin-name cleanup,
board footprint emission and verification parsers; run them with `make test`
(`python3 -m unittest discover -s tests -v`). GitHub Actions runs the tests and
`python3 scripts/verify_outputs.py --skip-kicad`.
