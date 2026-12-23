# STM32 KiCad library — build summary

- Boards (canonical): **460**
- Board symbols (boards with real pin data): **243** (83 header-mapped)
- Board footprints (measured pads): **31** (24 with measured outline, 7 pads-only)
- MCU family libraries: **28**
- Concrete MCU symbols: **2940** (545 shared parent symbols)
- MCU documents: **2282**
- MCU union (ST aliases + embassy chips): **3114**
- Logged conflicts: **220**
- MCU footprint mapping: official symbols **2290**, unique package match **374**, unmapped **276**
- MCU symbols with ST datasheet URL: **2290**

## Boards by batch

| Batch | Boards |
|---|---|
| 1 | 22 |
| 2 | 104 |
| 3 | 165 |
| 4 | 169 |

## Boards by kind

| Kind | Boards |
|---|---|
| discovery | 100 |
| evaluation | 55 |
| expansion | 4 |
| nucleo | 104 |
| st_board | 10 |
| third_party | 187 |

## Known gaps

- Boards with no pin data are omitted from `STM32_Boards.kicad_sym` rather than emitted as stubs.
- Footprints are emitted only where measured pad coordinates exist (`kicad/footprints/STM32_Boards.pretty`);
  the measured board outline is drawn on `Edge.Cuts` where available (pads-only footprints omit it).
  Boards without pad data leave the symbol `Footprint` property blank and are listed in `gen/missing_dims.csv`.
- MCU symbols without a matching stock KiCad footprint (official symbol name or unique package match)
  leave the `Footprint` property blank and are listed in `gen/unmatched_footprints.csv`.
- ST datasheet URLs come from matching official KiCad STM32 symbols; unmatched parts leave `Datasheet` blank.
- F1 parts have no AF indices in the sources (AFIO remap instead), so their AF lists are empty.

## Conflicts

| Field | Source A | Value A | Source B | Value B | Winner |
|---|---|---|---|---|---|
| 3d-printer-control-board.mcu.flash_bytes | STM32_open_pin_data | 262144 | platform-ststm32 | 524288 | STM32_open_pin_data |
| 3d-printer-controller.mcu.flash_bytes | STM32_open_pin_data | 1048576 | platform-ststm32 | 2097152 | STM32_open_pin_data |
| 3d-printer-controller.mcu.ram_bytes | STM32_open_pin_data | 393216 | platform-ststm32 | 524288 | STM32_open_pin_data |
| 96boards-argonkey-steval-mki187v1.mcu.flash_bytes | STM32_open_pin_data | 524288 | platform-ststm32 | 1048576 | STM32_open_pin_data |
| 96boards-b96b-f446ve.mcu.flash_bytes | STM32_open_pin_data | 262144 | platform-ststm32 | 524288 | STM32_open_pin_data |
| 96boards-neonkey.mcu.flash_bytes | STM32_open_pin_data | 262144 | platform-ststm32 | 524288 | STM32_open_pin_data |
| 96boards-neonkey.mcu.flash_bytes | STM32_open_pin_data | 1048576 | platform-ststm32 | 2091752 | STM32_open_pin_data |
| 96boards-neonkey.mcu.ram_bytes | STM32_open_pin_data | 196608 | platform-ststm32 | 262144 | STM32_open_pin_data |
| acsip-s76s.mcu.flash_bytes | STM32_open_pin_data | 131072 | platform-ststm32 | 196608 | STM32_open_pin_data |
| afroflight-rev5-8mhz.mcu.flash_bytes | STM32_open_pin_data | 65536 | platform-ststm32 | 131072 | STM32_open_pin_data |
| armstrap-eagle-1024.mcu.flash_bytes | STM32_open_pin_data | 524288 | platform-ststm32 | 1048576 | STM32_open_pin_data |
| armstrap-eagle-1024.mcu.ram_bytes | STM32_open_pin_data | 131072 | platform-ststm32 | 196608 | STM32_open_pin_data |
| armstrap-eagle-2048.mcu.flash_bytes | STM32_open_pin_data | 1048576 | platform-ststm32 | 2091752 | STM32_open_pin_data |
| armstrap-eagle-2048.mcu.ram_bytes | STM32_open_pin_data | 196608 | platform-ststm32 | 262144 | STM32_open_pin_data |
| b-g473e-zest1s.mcu.flash_bytes | STM32_open_pin_data | 131072 | stm32-data-generated | 262144 | STM32_open_pin_data |
| b-g474e-dpow1.mcu.flash_bytes | STM32_open_pin_data | 131072 | stm32-data-generated | 262144 | STM32_open_pin_data |
| b-l475e-iot01a1.mcu.flash_bytes | STM32_open_pin_data | 262144 | stm32-data-generated | 524288 | STM32_open_pin_data |
| b-l475e-iot01a2.mcu.flash_bytes | STM32_open_pin_data | 262144 | stm32-data-generated | 524288 | STM32_open_pin_data |
| b-l4s5i-iot01a.mcu.flash_bytes | STM32_open_pin_data | 2097152 | stm32-data-generated | 4194304 | STM32_open_pin_data |
| blackpill-f103c8-128k.mcu.flash_bytes | STM32_open_pin_data | 65536 | platform-ststm32 | 131072 | STM32_open_pin_data |
| ... | | | | | (200 more in conflicts.csv) |
