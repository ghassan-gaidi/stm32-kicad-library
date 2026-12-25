# Spec: KiCad User Installer

## Goal

Make installing the STM32 KiCad libraries a single command. One stdlib-only
Python script copies the generated symbol and footprint libraries to a stable
user library folder and registers them in every detected KiCad 10 user
configuration, on Linux (native and Flatpak), macOS and Windows.

## Entry points and layout

- Repository: `scripts/install_kicad.py`
- Release package: `install.py` at the root of the extracted release folder
  (beside `symbols/` and `footprints/`). `scripts/package_release.py` copies
  the script into the zip from `scripts/install_kicad.py`.

The script is a single self-contained file (standard library only). It
resolves its source layout from its own location:

1. Package layout: `<script dir>/symbols/STM32_Boards.kicad_sym` and
   `<script dir>/footprints/STM32_Boards.pretty`.
2. Repository layout: `<script dir>/../kicad/symbols/STM32_Boards.kicad_sym`
   and `<script dir>/../kicad/footprints/STM32_Boards.pretty`.

If neither layout is present the script exits with a clear error.

## Command-line interface

```
python3 scripts/install_kicad.py [options]     # repository
python3 install.py [options]                   # release package (py install.py on Windows)
```

Options:

- `--dest PATH` — installed library folder; default
  `~/kicad-libs/stm32-kicad-library`.
- `--config-dir PATH` — KiCad version config directory (e.g.
  `~/.config/kicad/10.0`); repeatable. Overrides automatic detection.
- `--dry-run` — print planned copies, table edits and backup paths without
  modifying anything.
- `--uninstall` — remove managed table entries and the installed `--dest`
  folder.

No interactive prompts. Exit status 0 on success, 1 on error. Errors go to
stderr and nothing is modified when validation fails.

## Installed library folder

- Symbols: copy all `*.kicad_sym` from the source symbols directory into
  `<dest>/symbols/`. Delete stale `*.kicad_sym` files in that destination
  folder that are not in the source list.
- Footprints: copy all `*.kicad_mod` from the source
  `STM32_Boards.pretty/` into `<dest>/footprints/STM32_Boards.pretty/`. Delete
  stale `*.kicad_mod` files there that are not in the source list.
- Leave unrelated files and folders in `<dest>` untouched.
- Re-running install syncs in place.

## KiCad 10 configuration detection

Each KiCad user configuration contains a version directory (for KiCad 10:
`10.0`) holding `sym-lib-table` and `fp-lib-table`.

Automatic detection scans these root locations for existing `10.*`
subdirectories that are directories, deduplicating resolved paths:

- If `KICAD_CONFIG_HOME` is set: `$KICAD_CONFIG_HOME` (as root containing
  version dirs).
- Linux native: `$XDG_CONFIG_HOME/kicad` when set, else `~/.config/kicad`.
- Linux Flatpak: `~/.var/app/org.kicad.KiCad/config/kicad`.
- macOS: `~/Library/Preferences/kicad` and
  `~/Library/Application Support/kicad`.
- Windows: `%APPDATA%/kicad` and `%LOCALAPPDATA%/kicad`.

`--config-dir` values are used directly as version config directories and
replace automatic detection entirely. Each must be an existing directory.

If no KiCad 10 configuration is found, exit with an error that names the
candidate roots and recommends `--config-dir`; do not copy or edit anything.

## Library table registration

Managed symbol nicknames are the source `.kicad_sym` file stems
(`STM32_MCU_*` plus `STM32_Boards`, 31 entries currently). The managed
footprint nickname is `STM32_Boards`.

For each detected config directory:

- Edit `<config-dir>/sym-lib-table` (symbols) and `<config-dir>/fp-lib-table`
  (footprints).
- Before modifying an existing table file, copy it to
  `<file>.bak-YYYYMMDD-HHMMSS` in the same directory. Creating a missing table
  file needs no backup.
- If a table file is missing, create it with `(sym_lib_table` or
  `(fp_lib_table`, a `(version 7)` line, our entries and a closing `)`.
- Preserve unrelated `(lib ...)` entries and the rest of the file verbatim.
- Replace any existing `(lib ...)` entry whose nickname is a managed nickname
  (regardless of its previous URI) and append the managed entries at the end
  in sorted nickname order, so re-running is idempotent and legacy manual
  entries pointing at old paths are corrected.
- Entry format (absolute URI with forward slashes):

  ```
  (lib (name "STM32_MCU_F1") (type "KiCad") (uri "<dest>/symbols/STM32_MCU_F1.kicad_sym") (options "") (descr "STM32 MCU symbols (F1)"))
  ```

  Symbol descriptions: `STM32 MCU symbols (<family suffix>)` for
  `STM32_MCU_*` (`F1`, `C5`, …) and `STM32 board symbols` for
  `STM32_Boards`. Footprint entry description:
  `Measured STM32 board footprints`.

- Table editing uses a balanced-parenthesis scanner that respects quoted
  strings and escapes so existing formatting and unrelated entries are left
  untouched. Overwriting preserves existing file permissions.

### Uninstall

With `--uninstall`:

- Remove managed entries (by nickname set) from each detected table; create
  no tables for configs that lack them; back up tables that are modified.
- Remove the `--dest` library folder recursively (success if already absent).
- Leave all other entries and files untouched.

### Built-in table snippets

The package's generated `tables/sym-lib-table` and `tables/fp-lib-table`
snippets use the same clean descriptions as the installer entries.

## Package and documentation integration

- `scripts/package_release.py`: include `install.py` in the release zip and
  update the in-package `INSTALL.md` with a quick start at the top:

  ```
  unzip stm32-kicad-library-v1.0.0.zip
  cd stm32-kicad-library
  python3 install.py
  ```

  Keep manual installation instructions as a fallback below it.
- `README.md`: add the same quick start to the Install section before the
  manual steps; mention `--dry-run`, `--uninstall`, `--dest` and
  `--config-dir`.
- `docs/tooling.md`: document the installer and the new `make test` target.

## Testing

Add `tests/test_install_kicad.py` (stdlib `unittest`) and a `test` Makefile
target (`python3 -m unittest discover -s tests -v`). Test with temporary
directories and controlled environment/platform inputs:

- Cold install creates destination files, both tables with expected entries
  and valid S-expression output.
- Re-running install is idempotent (no duplicate entries, no unexpected file
  changes).
- Existing unrelated table entries and formatting are preserved.
- Existing legacy managed entries pointing at another path are replaced.
- Missing table files are created; existing tables are backed up first.
- `--dry-run` makes no filesystem changes.
- `--uninstall` removes managed entries and destination folder, leaves
  unrelated entries/files intact.
- Config detection finds Linux native, Flatpak, macOS and Windows candidate
  paths and honors `KICAD_CONFIG_HOME`, `--config-dir`, and the
  no-config-found error.

## Non-goals

- KiCad versions other than 10 (generated libraries use KiCad 10 format).
- Project-local table injection, GUI installers, or OS package managers.
- Removing user copies of the libraries outside the managed `--dest` folder.
