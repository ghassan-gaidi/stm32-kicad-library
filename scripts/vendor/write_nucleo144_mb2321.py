#!/usr/bin/env python3
"""STM32H5 Nucleo-144 board on the MB2321 PCB: Arduino, morpho and expansion headers from UM3651 Rev 1.

Source: https://www.st.com/resource/en/user_manual/um3651-stm32h5-nucleo144-board-mb2321-stmicroelectronics.pdf
(November 2026), Tables 13-16 (ARDUINO connectors CN6, CN8, CN9, CN5), Tables 17-18 (ST morpho
connectors CN7, CN10) and Tables 19-20 (expansion connectors CN11, CN12). The manual covers
NUCLEO-H553ZG only. Geometry is not available as text, so physical stays null.

Usage: write_nucleo144_mb2321.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM3651 STM32H5 Nucleo-144 board (MB2321)",
    "url": "https://www.st.com/resource/en/user_manual/um3651-stm32h5-nucleo144-board-mb2321-stmicroelectronics.pdf",
    "commit": "Rev 1 (Nov-2026)",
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
    if label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
        return pin(pos, label, label)
    return pin(pos, label)


def pairs(name, rows):
    pins = []
    for i, (odd, even) in enumerate(rows):
        pins.append(mp(2 * i + 1, odd))
        pins.append(mp(2 * i + 2, even))
    return {"name": name, "pins": pins}


# ---- ARDUINO connectors (UM3651 Tables 13-16) ----
CN6 = [pin(1, None), pin(2, "IOREF"), pin(3, "NRST"), pin(4, "3V3"), pin(5, "5V"), pin(6, "GND"), pin(7, "GND"), pin(8, "VIN")]
CN8 = [gpio_pin(1, "A0", "PA6"), gpio_pin(2, "A1", "PC0"), gpio_pin(3, "A2", "PA4"), gpio_pin(4, "A3", "PB0"),
       gpio_pin(5, "A4", "PF12"), gpio_pin(6, "A5", "PA3")]
CN9 = [gpio_pin(1, "D0", "PF6"), gpio_pin(2, "D1", "PF7"), gpio_pin(3, "D2", "PA10"), gpio_pin(4, "D3", "PB3"),
       gpio_pin(5, "D4", "PB7"), gpio_pin(6, "D5", "PB5"), gpio_pin(7, "D6", "PB10"), gpio_pin(8, "D7", "PA8")]
CN5 = [gpio_pin(1, "D8", "PA9"), gpio_pin(2, "D9", "PC7"), gpio_pin(3, "D10", "PE11"), gpio_pin(4, "D11", "PE14"),
       gpio_pin(5, "D12", "PE13"), gpio_pin(6, "D13", "PE12"), pin(7, "GND"), pin(8, "AREF"), gpio_pin(9, "D14", "PF0"),
       gpio_pin(10, "D15", "PF1")]

# ---- ST morpho connectors (Tables 17-18) ----
CN7 = [("PC10", "PC11"), ("PC12", "PD2"), ("3V3", "5V"), ("BOOT0", "GND"), ("PG0", "PG1"), ("PF3", "IOREF"),
       ("PA13", "NRST"), ("PA14", "3V3"), ("PA15", "5V"), ("GND", "GND"), ("PG2", "GND"), ("PC13", "VIN"),
       ("PC14", "PG4"), ("PC15", "PA6"), ("PH0", "PC0"), ("PH1", "PA4"), ("VBAT", "PB0"), ("PC2", "PF12"),
       ("PC3", "PA3")]
CN10 = [("PC9", "PC8"), ("PF1", "PD14"), ("PF0", "PD3"), ("VREFP", "5V_STLK"), ("GND", "PE0"),
        ("PE12", "GPIO/USB_DM"), ("PE13", "GPIO/USB_DP"), ("PE14", "PB12"), ("PE11", "PF13"), ("PC7", "GND"),
        ("PA9", "PF2"), ("PA8", "PF5"), ("PB10", "PB1"), ("PB5", "PE10"), ("PB7", "PE8"), ("PB3", "AGND"),
        ("PA10", "PF14"), ("PF7", "PF8"), ("PF6", "PF9")]
assert len(CN7) == 19 and len(CN10) == 19

# ---- Expansion connectors (Tables 19-20) ----
CN11 = [("PD11", "PG7"), ("PD12", "PD10"), ("PA7", None), ("PD13", None), ("PE7", None), ("PD5", None),
        ("PE9", None), ("PG14", None), ("PG6", None), ("PB6", None), ("PB2", None), ("PF10", None),
        ("PF11", None), ("PF4", None), ("PG3", None), ("PB4", None)]
CN12 = [("PB9", "PG10"), ("PB8", "PG11"), ("PG5", "PG9"), ("PG15", "PD7"), (None, "PC1"), ("PE0", "PA2"),
        ("PD0", "PA1"), ("PD6", "PD1"), (None, "PC4"), (None, "PC5"), (None, "PA5"), (None, "PG13"),
        (None, "PB15"), (None, None), (None, None), (None, None)]
assert len(CN11) == 16 and len(CN12) == 16

for slug in ("nucleo-h553zg",):
    notes = [
        "UM3651 Rev 1: ARDUINO connectors CN6 power, CN8 analog, CN9 digital D7-D0, CN5 digital D15-D8 (Tables 13-16); ST morpho CN7, CN10 (Tables 17-18); expansion connectors CN11, CN12 (Tables 19-20), not mounted by default.",
        "CN7 and CN10 are 2x19 headers; CN11 and CN12 are 2x16 footprints; position is the connector pin number (odd pins one row, even pins the other). Morpho/expansion MCU pins use the STM32 pin as pn and mcu_pin.",
        "Morpho power/label rows: CN7 pins 5/6 3.3 V/5 V (recorded 3V3/5V), 7 BOOT0 (BOOT Mode), 12 IOREF, 14 NRST, 16 3.3 V, 18 5 V, 24 VIN, 33 VBAT; CN10 pin 7 VREFP/AREF, 8 5V_STLK, 32 AGND/VREFM.",
        "CN10 pins 12 and 14 carry GPIO/USB_DM and GPIO/USB_DP with NC as main function and no STM32 pin column value; recorded as their ST morpho signal names. VREF+ on CN7 pin 7 of older layouts is not present here; VREFP is on CN10 pin 7.",
        "Expansion connector pins carry OCTOSPI/GPIO/RMII functions enabled by solder bridges (SBxx); recorded by STM32 pin. No pad coordinates or outline: the mechanical drawing is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM3651 connector tables",
        "headers": [{"name": "CN6", "pins": CN6}, {"name": "CN8", "pins": CN8}, {"name": "CN9", "pins": CN9},
                    {"name": "CN5", "pins": CN5}, pairs("CN7", CN7), pairs("CN10", CN10),
                    pairs("CN11", CN11), pairs("CN12", CN12)],
        "physical": None,
        "notes": notes,
    })
