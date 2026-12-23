#!/usr/bin/env python3
"""STM32U3 Nucleo-144 board on the MB2222 PCB: Arduino, morpho and expansion headers from UM3599 Rev 1.

Source: https://www.st.com/resource/en/user_manual/um3599-stm32u3-nucleo144-board-mb2222-stmicroelectronics.pdf
(February 2026), Tables 11-14 (ARDUINO connectors CN6, CN8, CN9, CN5), Table 15 (ST morpho
connectors CN7, CN10) and Table 16 (ST morpho connector footprint CN11, CN12). The manual covers
NUCLEO-U3C5ZI-Q only. Geometry is not available as text, so physical stays null.

Usage: write_nucleo144_mb2222.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM3599 STM32U3 Nucleo-144 board (MB2222)",
    "url": "https://www.st.com/resource/en/user_manual/um3599-stm32u3-nucleo144-board-mb2222-stmicroelectronics.pdf",
    "commit": "Rev 1 (Feb-2026)",
    "license": "(c) STMicroelectronics, no license stated; factual pin assignments only",
    "files": [],
}


def pin(pos, pn, mcu=None, alt=None):
    entry = {"position": pos, "pn": pn}
    if mcu:
        entry["mcu_pin"] = mcu
    if alt:
        entry["names"] = alt
    return entry


def gpio_pin(pos, pn, mcu):
    return pin(pos, pn, mcu)


def mp(pos, label):
    """Morpho/expansion pin: an MCU pin name carries mcu_pin; others are power/signal/None."""
    if label is None:
        return pin(pos, None)
    if label == "PH3-BOOT0":
        return pin(pos, "BOOT0", alt=["PH3"])
    if label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
        return pin(pos, label, label)
    return pin(pos, label)


def pairs(name, rows):
    pins = []
    for i, (odd, even) in enumerate(rows):
        pins.append(mp(2 * i + 1, odd))
        pins.append(mp(2 * i + 2, even))
    return {"name": name, "pins": pins}


# ---- ARDUINO connectors (UM3599 Tables 11-14) ----
CN6 = [pin(1, None), pin(2, "IOREF"), pin(3, "NRST"), pin(4, "3V3"), pin(5, "5V"), pin(6, "GND"), pin(7, "GND"), pin(8, "VIN")]
CN8 = [gpio_pin(1, "A0", "PA0"), gpio_pin(2, "A1", "PA1"), gpio_pin(3, "A2", "PA4"), gpio_pin(4, "A3", "PB0"),
       gpio_pin(5, "A4", "PC1"), gpio_pin(6, "A5", "PC0")]
# Table 13 (D7..D0): D4 and D3 each list two STM32 pins (solder-bridge alternative).
CN9 = [gpio_pin(1, "D0", "PD9"), gpio_pin(2, "D1", "PD8"), gpio_pin(3, "D2", "PE13"),
       pin(4, "D3", alt=["PB3", "PE9"]), pin(5, "D4", alt=["PB5", "PE10"]),
       gpio_pin(6, "D5", "PC6"), gpio_pin(7, "D6", "PB10"), gpio_pin(8, "D7", "PA8")]
CN5 = [gpio_pin(1, "D8", "PE11"), gpio_pin(2, "D9", "PC7"), gpio_pin(3, "D10", "PD14"), gpio_pin(4, "D11", "PA7"),
       gpio_pin(5, "D12", "PA6"), gpio_pin(6, "D13", "PA5"), pin(7, "GND"), pin(8, "AREF"), gpio_pin(9, "SDA", "PB7"),
       gpio_pin(10, "SCL", "PB6")]

# ---- ST morpho connectors CN7 / CN10 (Table 15) ----
CN7 = [("PC10", "PC11"), ("PC12", "PD2"), ("VDD", "5V_EXT"), ("PH3-BOOT0", "GND"), ("PF6", "PD1"), ("PF7", "IOREF"),
       ("PA13", "NRST"), ("PA14", "3V3"), ("PA15", "5V"), ("GND", "GND"), ("PD13", "GND"), ("PC13", "VIN"),
       ("PC14", "PD5"), ("PC15", "PA0"), ("PH0", "PA1"), ("PH1", "PA4"), ("VBAT", "PB0"), ("PC2", "PC1"),
       ("PC3", "PC0")]
CN10 = [("PC9", "PC8"), ("PB6", "PD15"), ("PB7", "PB4"), (None, "5V_STLK"), ("GND", "PB11"),
        ("PA5", "PA12"), ("PA6", "PA11"), ("PA7", "PE15"), ("PD14", "PA2"), ("PC7", "GND"),
        ("PE11", "PB2"), ("PA8", "PB1"), ("PB10", "PB15"), ("PC6", "PB14"), ("ARD_D4", "PB13"),
        ("ARD_D3", "AGND"), ("PE13", "PA3"), ("PD8", "PD12"), ("PD9", "PD11")]
assert len(CN7) == 19 and len(CN10) == 19

# ---- ST morpho connector footprints CN11 / CN12 (Table 16) ----
CN11 = [("PE2", "PE3"), ("PE5", "PE6"), ("PE4", None), ("PF2", "PF0"), (None, "PF1"), ("GND", "PF4"),
        ("PF5", "PF3"), ("PF9", "PA9"), (None, "PA10"), ("PD0", "PE1"), ("PD4", "GND"), ("PF13", "PF12"),
        ("PG1", "PG0"), ("PD6", "PD7"), ("PB9", None), ("PB8", None)]
CN12 = [("GND", "PD3"), ("PE0", "PF8"), ("PF10", "PD10"), ("PE14", "PE12"), ("PE10", "PE9"), ("PE8", "PE7"),
        ("PF15", "PF14"), ("PF11", "GND"), ("PG8", "PG7"), ("PG5", "PG6"), ("PG3", "PG4"), ("PG15", "PG2"),
        ("GND", "PG9"), ("PG13", None), ("PG14", "PG10"), (None, "PG12")]
assert len(CN11) == 16 and len(CN12) == 16

for slug in ("nucleo-u3c5zi-q",):
    notes = [
        "UM3599 Rev 1: ARDUINO connectors CN6 power, CN8 analog, CN9 digital D7-D0, CN5 digital D15-D8 (Tables 11-14); ST morpho CN7, CN10 (Table 15); unmounted ST morpho footprint CN11, CN12 (Table 16).",
        "CN7 and CN10 are 2x19 headers; CN11 and CN12 are 2x16 footprints; position is the connector pin number (odd pins one row, even pins the other). Morpho/expansion MCU pins use the STM32 pin as pn and mcu_pin.",
        "Table 13: D4 lists PB5 and PE10 and D3 lists PB3 and PE9; recorded as alternatives in names. Table 15 names those nets ARD_D4 and ARD_D3 on CN10 pins 29 and 31.",
        "CN7 pin 7 is PH3-BOOT0 (recorded BOOT0 with PH3 as alternative); CN7 pin 5 VDD, 6 5V_EXT; CN10 pin 8 5V_STLK; CN5 pin 8 AREF is connected to VREFP through SB62 (NC).",
        "No pad coordinates or outline: the mechanical drawing in the manual is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM3599 connector tables",
        "headers": [{"name": "CN6", "pins": CN6}, {"name": "CN8", "pins": CN8}, {"name": "CN9", "pins": CN9},
                    {"name": "CN5", "pins": CN5}, pairs("CN7", CN7), pairs("CN10", CN10),
                    pairs("CN11", CN11), pairs("CN12", CN12)],
        "physical": None,
        "notes": notes,
    })
