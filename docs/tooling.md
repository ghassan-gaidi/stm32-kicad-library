# Tooling (verified 2026-12-24)

| Tool | Version / path | Required |
|---|---|---|
| Python | 3.12.3 | yes |
| jsonschema | 4.10.3 (falls back to internal validator if absent) | optional |
| kicad-cli | 10.0.9 (Flatpak `org.kicad.KiCad`; `flatpak run --command=kicad-cli org.kicad.KiCad`) | yes for `report`/`verify` and package SVG previews |
| KiCad stock symbol libraries | `/var/lib/flatpak/runtime/org.kicad.KiCad.Library.Symbols/x86_64/stable/active/files/symbols` (or set `STM32_KICAD_SYMBOLS_DIR`) | yes for `generate` |
| make | 4.3 | optional wrapper for `scripts/rebuild.sh` |
| git | 2.43.0 | required by `scripts/fetch.sh` |

The data pipeline is pure Python standard library. Generation reads the
installed KiCad 10 stock `MCU_ST_STM32*.kicad_sym` libraries only to reuse
their `Footprint` and `Datasheet` property values for matching concrete parts;
it never edits the stock libraries or copies stock symbol drawings.

The `verify` stage (also run at the end of `report`, and therefore `make
rebuild`) calls `kicad-cli sym upgrade`, `kicad-cli fp upgrade` and `kicad-cli
sym export svg` on temporary copies under `~/.cache` (the Flatpak sandbox cannot
see `/tmp`) to prove every generated library and footprint parses in KiCad 10.
`scripts/package_release.py` uses the same `~/.cache` staging for its SVG
previews and writes release archives to ignored `dist/`.

## Installer and tests

`python3 scripts/install_kicad.py` (shipped as `install.py` in release zips)
copies the generated libraries to `~/kicad-libs/stm32-kicad-library` and
registers them in detected KiCad 10 user configs. Its stdlib tests run with
`make test` (`python3 -m unittest discover -s tests -v`).
