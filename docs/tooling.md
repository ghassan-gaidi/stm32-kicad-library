# Tooling (verified 2026-12-23)

| Tool | Version / path | Required |
|---|---|---|
| Python | 3.12.3 | yes |
| jsonschema | 4.10.3 (falls back to internal validator if absent) | optional |
| kicad-cli | 10.0.9 (Flatpak `org.kicad.KiCad`; `flatpak run --command=kicad-cli org.kicad.KiCad`) | yes for `verify` |
| KiCad stock symbol libraries | `/var/lib/flatpak/runtime/org.kicad.KiCad.Library.Symbols/x86_64/stable/active/files/symbols` (or set `STM32_KICAD_SYMBOLS_DIR`) | yes for `generate` |
| make | present | optional wrapper for `scripts/rebuild.sh` |
| git | present | required by `scripts/fetch.sh` |

The data pipeline is pure Python standard library. Generation reads the
installed KiCad 10 stock `MCU_ST_STM32*.kicad_sym` libraries only to reuse
their `Footprint` and `Datasheet` property values for matching concrete parts;
it never edits the stock libraries or copies stock symbol drawings.

The `verify` stage calls `kicad-cli sym upgrade`, `kicad-cli fp upgrade` and
`kicad-cli sym export svg` on temporary copies under `~/.cache` (the Flatpak
sandbox cannot see `/tmp`) to prove every generated library and footprint
parses in KiCad 10.
