# Sources

All rebuild inputs are pinned by commit. `sources.json` is the machine-readable
copy used by `scripts/fetch.sh` and by provenance recorded in canonical output.
Research checkouts default to `~/stm32-kicad-research/resources`;
`scripts/fetch.sh` symlinks existing checkouts into `data/raw/`, or clones each
source at its pinned commit (sparse-checking the KiCad symbol and footprint
libraries), replacing stale symlinks and reporting drift. `resources/` and
`data/raw/` are gitignored and never committed.

## Repository license

Original work in this repository (scripts, tests, schemas and documentation) is
MIT-licensed; see [`LICENSE`](LICENSE). Data sources and generated or derived
artifacts remain under their upstream terms as listed below. Sources marked
"none stated" are kept as cited with attribution and are not relicensed.

| Repo | URL | Commit | License |
|---|---|---|---|
| STM32_open_pin_data | https://github.com/STMicroelectronics/STM32_open_pin_data | 45c04599e2e0a788c5ed9b6218dc5a28a36041f7 | BSD-3-Clause |
| modm-devices | https://github.com/modm-io/modm-devices | 738aae292ec529205f63b7047fd464efdfa310fb | MPL-2.0 |
| platform-ststm32 | https://github.com/platformio/platform-ststm32 | c419cfe0d69d7a7bbd43ccdfbc94beaf92d0270f | Apache-2.0 |
| Arduino_Core_STM32 | https://github.com/stm32duino/Arduino_Core_STM32 | 0bac153da08281138042177087090a120abcc971 | BSD-3-Clause (per-file) |
| Kicad-STM32 (piit79) | https://github.com/piit79/Kicad-STM32 | a6735f09fd0b003810c872f5f54c5c9e6135c137 | none stated |
| kicad-footprints | https://gitlab.com/kicad/libraries/kicad-footprints | 99c3ec924043f946957f50630b653cc6698d877a | CC-BY-SA-4.0 |
| kicad-symbols | https://gitlab.com/kicad/libraries/kicad-symbols | eaf473e70f034e0b6dd369d213b8aab9687d7d8b | CC-BY-SA-4.0 |

`scripts/fetch.sh` sparse-checks out only the STM32 symbol directories
(`MCU_ST_STM32*`, `MCU_Module`) from `kicad-symbols` and the footprint libraries
referenced by the generated boards and symbols (`Module`, `Package_BGA`,
`Package_CSP`, `Package_DFN_QFN`, `Package_QFP`, `Package_SO`, `RF_Module`)
from `kicad-footprints`. The MCU symbol generator reads the pinned
`data/raw/kicad-symbols` checkout (override with `STM32_KICAD_SYMBOLS_DIR`) to
reuse stock `Footprint`, `Datasheet` and `ki_fp_filters` property values for
matching concrete parts; no stock symbol drawings are copied.
`data/curated/package_footprints.json` pins 8 additional ST-prefixed stock
footprints from the `kicad-footprints` commit above for packages absent from
those symbols. `verify` resolves MCU footprint references against the pinned
`data/raw/kicad-footprints` checkout (override with
`STM32_KICAD_FOOTPRINTS_DIR`). Locally installed KiCad 10 stock libraries are an
optional fallback when `data/raw/` is absent.

## Vendor sources (curated tier)

Header pin tables for Nucleo boards and some third-party cards come from cited
ST user manuals or the vendor's own hardware repository. Manual transcriptions
live in `scripts/vendor/` and write `data/curated/<slug>.json`, which is
committed and is the only input `scripts/merge.py` reads for this tier (only
the WeAct extraction scripts need poppler). Curated data applies only when a
board has no headers from a higher tier; geometry is only recorded where
explicitly measured. The vendor checkouts are not fetched by
`scripts/fetch.sh`.

| Repo | Commit | License | Boards |
|---|---|---|---|
| leaflabs/maple | af0703b5f8715e1023687d42c2bbe3822ca3b6be | CC-BY-SA-2.0 | maple, maple-ret6 (pin names only) |
| OLIMEX/OLIMEXINO-STM32F3 | 0284b217ba395e54405febc39ebc37b7aefb7881 | GPL-3.0 per repository LICENSE | olimex-olimexino-stm32f3 |
| WeActStudio/MiniSTM32H7xx | ff1e3d67589293ed734df6b17e751b4668077f90 | GPL-3.0 | weact-studio-ministm32h743vitx, weact-studio-ministm32h750vbtx (pin names and outline) |
| WeActStudio/WeActStudio.STM32G474CoreBoard | fb6a85770c56dba0c774d5fa59a7978a2dc8474c | none stated | weact-studio-stm32g474-coreboard (pin names and outline) |
| UM1724 STM32 Nucleo-64 boards (MB1136), https://www.st.com/resource/en/user_manual/DM00105823-.pdf | Rev 17 (30-Sep-2025) | (c) STMicroelectronics, no license stated | 18 Nucleo-64 boards: F030R8, F070RB, F072RB, F091RC, F103RB, F302R8, F303RE, F334R8, F401RE, F410RB, F411RE, F446RE, L010RB, L053R8, L073RZ, L152RE, L452RE, L476RG (Arduino and morpho pin tables, no geometry) |
| UM1974 STM32 Nucleo-144 boards (MB1137), https://www.st.com/resource/en/user_manual/um1974-stm32-nucleo144-boards-mb1137-stmicroelectronics.pdf | Rev 11 (07-Aug-2025) | (c) STMicroelectronics, no license stated | 12 Nucleo-144 boards: F207ZG, F303ZE, F412ZG, F413ZH, F429ZI, F439ZI, F446ZE, F722ZE, F746ZG, F756ZG, F767ZI, H743ZI (Zio and morpho pin tables, no geometry) |
| UM1956 STM32 Nucleo-32 boards (MB1180), https://www.st.com/resource/en/user_manual/dm00231744-stm32-nucleo32-boards-mb1180-stmicroelectronics.pdf | Rev 6 (26-Mar-2025) | (c) STMicroelectronics, no license stated | 7 Nucleo-32 boards: F031K6, F042K6, F303K8, L011K4, L031K6, L412KB, L432KC (Arduino Nano pin tables, no geometry) |
| KiCad footprint ST_Morpho_and_Zio_Connectors_144_STLink, https://github.com/TehDmitry/kicad-footprints/blob/master/Module.pretty/ST_Morpho_and_Zio_Connectors_144_STLink.kicad_mod (KiCad MR 2045) | d4a72570347ea54c3bc9183e054dc2a2d65675f7 | CC-BY-SA-4.0 with the KiCad libraries exception | pad coordinates, mounting holes and outline for the 12 MB1137 Nucleo-144 boards |
| barafael/nucleo32-kicad (nucleo32.kicad_mod), https://github.com/barafael/nucleo32-kicad | fed25b9589499a9a39dc4a1e9e471312ca169b05 | MIT | pad coordinates only (no outline) for the 7 MB1180 Nucleo-32 boards |
| UM2407 STM32H7 Nucleo-144 boards (MB1364), https://www.st.com/resource/en/user_manual/um2407-stm32h7-nucleo144-boards-mb1363-stmicroelectronics.pdf | Rev 6 (15-Apr-2026) | (c) STMicroelectronics, no license stated | NUCLEO-H723ZG and NUCLEO-H753ZI (Zio and morpho pin tables, no geometry) |
| UM2324 STM32 Nucleo-64 boards (MB1360), https://www.st.com/resource/en/user_manual/um2324-stm32-nucleo64-boards-mb1360-stmicroelectronics.pdf | Rev 5 (10-Jul-2024) | (c) STMicroelectronics, no license stated | 3 Nucleo-64 boards: G070RB, G071RB, G0B1RE (Arduino Table 12 and morpho Figure 17 pin tables, no geometry) |
| UM2819 STM32WB Nucleo-64 board (MB1355), https://www.st.com/resource/en/user_manual/um2819-stm32wb-nucleo64-board-mb1355-stmicroelectronics.pdf | Rev 1 (Nov-2025) | (c) STMicroelectronics, no license stated | NUCLEO-WB55RG (Arduino Table 9 and morpho Table 10 pin tables, no geometry) |
| UM3353 STM32 Nucleo-64 boards (MB2046), https://www.st.com/resource/en/user_manual/um3353-stm32-nucleo64-board-mb2046-stmicroelectronics.pdf | Rev 3 (Dec-2025) | (c) STMicroelectronics, no license stated | NUCLEO-C071RB and NUCLEO-C092RC (Arduino Table 12 and morpho Table 13 pin tables, no geometry) |
| UM3256 STM32 Nucleo-64 boards (MB1932), https://www.st.com/resource/en/user_manual/um3256-stm32-nucleo64-boards-mb1932-stmicroelectronics.pdf | Rev 2 (Sep-2025) | (c) STMicroelectronics, no license stated | NUCLEO-U031R8 and NUCLEO-U083RC (Arduino Table 10 and morpho Table 11 pin tables, no geometry) |
| UM2592 STM32WL Nucleo-64 board (MB1389), https://www.st.com/resource/en/user_manual/um2592-stm32wl-nucleo64-board-mb1389-stmicroelectronics.pdf | Rev 4 (Nov-2025) | (c) STMicroelectronics, no license stated | NUCLEO-WL55JC1 and NUCLEO-WL55JC2 (Arduino Table 17 and morpho Table 18 pin tables, no geometry) |
| UM2408 STM32H7 Nucleo-144 boards (MB1363), https://www.st.com/resource/en/user_manual/um2408-stm32h7-nucleo144-boards-mb1363-stmicroelectronics.pdf | Rev 6 (Feb-2025) | (c) STMicroelectronics, no license stated | NUCLEO-H745ZI-Q, NUCLEO-H755ZI-Q and NUCLEO-H7A3ZI-Q (Zio Tables 17/18 and morpho Table 19 pin tables, no geometry) |
| UM2179 STM32 Nucleo-144 boards (MB1312), https://www.st.com/resource/en/user_manual/um2179-stm32-nucleo144-boards-mb1312-stmicroelectronics.pdf | Rev 10 (Oct-2025) | (c) STMicroelectronics, no license stated | NUCLEO-L496ZG, L496ZG-P, L4A6ZG, L4P5ZG, L4R5ZI and L4R5ZI-P (Zio Table 11 and morpho Table 12 pin tables, no geometry) |
| UM2861 STM32U5 Nucleo-144 board (MB1549), https://www.st.com/resource/en/user_manual/um2861-stm32u5-nucleo144-board-mb1549-stmicroelectronics.pdf | Rev 10 (Mar-2025) | (c) STMicroelectronics, no license stated | NUCLEO-U575ZI-Q and NUCLEO-U5A5ZJ-Q (Zio Tables 15-18 and morpho Table 19 pin tables, no geometry) |
| UM3115 STM32H5 Nucleo-144 board (MB1404), https://www.st.com/resource/en/user_manual/um3115-stm32h5-nucleo144-board-mb1404-stmicroelectronics.pdf | Rev 3 (Apr-2025) | (c) STMicroelectronics, no license stated | NUCLEO-H563ZI (Zio Tables 21-24 and morpho Table 25 pin tables, no geometry) |
| UM3651 STM32H5 Nucleo-144 board (MB2321), https://www.st.com/resource/en/user_manual/um3651-stm32h5-nucleo144-board-mb2321-stmicroelectronics.pdf | Rev 1 (Nov-2026) | (c) STMicroelectronics, no license stated | NUCLEO-H553ZG (Arduino Tables 13-16, morpho Tables 17-18 and expansion Tables 19-20 pin tables, no geometry) |
| UM3601 STM32H5 Nucleo-144 board (MB2129), https://www.st.com/resource/en/user_manual/um3601-stm32h5-nucleo144-board-mb2129-stmicroelectronics.pdf | Rev 1 (Feb-2026) | (c) STMicroelectronics, no license stated | NUCLEO-H5E5ZJ (Arduino Tables 13-16, morpho Tables 17-18 and expansion Tables 19-20 pin tables, no geometry) |
| UM3599 STM32U3 Nucleo-144 board (MB2222), https://www.st.com/resource/en/user_manual/um3599-stm32u3-nucleo144-board-mb2222-stmicroelectronics.pdf | Rev 1 (Feb-2026) | (c) STMicroelectronics, no license stated | NUCLEO-U3C5ZI-Q (Arduino Tables 11-14, morpho Table 15 and footprint Table 16 pin tables, no geometry) |
| UM3276 STM32H7Rx/7Sx Nucleo-144 board (MB1737), https://www.st.com/resource/en/user_manual/um3276-stm32h7rx7sx-nucleo144-board-mb1737-stmicroelectronics.pdf | Rev 2 (Jan-2025) | (c) STMicroelectronics, no license stated | NUCLEO-H7S3L8 (Zio Tables 11-14 and morpho Table 15 pin tables, no geometry) |
| UM3417 STM32N6 Nucleo-144 board (MB1940), https://www.st.com/resource/en/user_manual/um3417-stm32n6-nucleo144-board-mb1940-stmicroelectronics.pdf | Rev 4 (Sep-2026) | (c) STMicroelectronics, no license stated | NUCLEO-N657X0-Q (Arduino Tables 16-19 and morpho Tables 20-21 pin tables, no geometry) |
| UM2206 STM32 Nucleo-64-P boards (MB1319), https://www.st.com/resource/en/user_manual/um2206-stm32-nucleo64p-boards-mb1319-stmicroelectronics.pdf | Rev 6 (24-Jun-2022) | (c) STMicroelectronics, no license stated | NUCLEO-L412RB-P, NUCLEO-L433RC-P and NUCLEO-L452RE-P (Arduino Table 14 and morpho Figure 18 pin tables, no geometry) |
| UM2505 STM32G4 Nucleo-64 boards (MB1367), https://www.st.com/resource/en/user_manual/um2505-stm32g4-nucleo64-boards-mb1367-stmicroelectronics.pdf | Rev 7 (May-2026) | (c) STMicroelectronics, no license stated | NUCLEO-G431RB, NUCLEO-G474RE and NUCLEO-G491RE (Arduino Table 15 and morpho Table 16 pin tables, no geometry) |
| RM0008 STM32F101xx, STM32F102xx, STM32F103xx, STM32F105xx and STM32F107xx reference manual, https://www.st.com/resource/en/reference_manual/cd00171190-stm32f101xx-stm32f102xx-stm32f103xx-stm32f105xx-and-stm32f107xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf | Rev 21 (February 2021) | (c) STMicroelectronics, no license stated; factual register mapping only | `AFIO_MAPR` / `AFIO_MAPR2` remap fields (29 fields) transcribed into `data/curated/stm32f1_afio_remap.json` and attached to all 58 STM32F1 canonical MCU documents |

Updating a source: bump the commit in `sources.json` (and this table), run
`bash scripts/rebuild.sh`, and review `data/canonical/conflicts.csv` plus
`gen/summary.md` before committing generated output.
