#!/usr/bin/env python3
"""STM32 Nucleo-64 boards on the MB2046 PCB: Arduino and morpho header tables from UM3353 Rev 3.

Source: https://www.st.com/resource/en/user_manual/um3353-stm32-nucleo64-board-mb2046-stmicroelectronics.pdf
(December 2025), Table 12 (ARDUINO connectors CN5, CN6, CN8, CN9) and Table 13 (ST morpho
connectors CN7, CN10). The manual covers NUCLEO-C071RB and NUCLEO-C092RC, which share one
pin table. Geometry is not available as text, so physical stays null.

Usage: write_nucleo64_mb2046.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM3353 STM32 Nucleo-64 boards (MB2046)",
    "url": "https://www.st.com/resource/en/user_manual/um3353-stm32-nucleo64-board-mb2046-stmicroelectronics.pdf",
    "commit": "Rev 3 (Dec-2025)",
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


def arduino():
    # UM3353 Table 12 (CN5 listed 10..1 in the manual; recorded by pin number).
    return [
        {"name": "CN6", "pins": [pin(1, None), pin(2, "IOREF"), pin(3, "RESET", alt=["NRST"]), pin(4, "+3.3V"), pin(5, "+5V"), pin(6, "GND"), pin(7, "GND"), pin(8, "VIN")]},
        {"name": "CN8", "pins": [pin(1, "A0", "PA0"), pin(2, "A1", "PA1"), pin(3, "A2", "PA4"), pin(4, "A3", "PB0"), pin(5, "A4", "PC4"), pin(6, "A5", "PC5")]},
        {"name": "CN5", "pins": [pin(1, "D8", "PA9"), pin(2, "D9", "PB3"), pin(3, "D10", "PA15"), pin(4, "D11", "PA7"), pin(5, "D12", "PA6"), pin(6, "D13", "PA5"), pin(7, "GND"), pin(8, "AREF", alt=["VREF+"]), pin(9, "D14", "PB9"), pin(10, "D15", "PB8")]},
        {"name": "CN9", "pins": [pin(1, "D0", "PB7"), pin(2, "D1", "PB6"), pin(3, "D2", "PA10"), pin(4, "D3", "PC7"), pin(5, "D4", "PB5"), pin(6, "D5", "PB4"), pin(7, "D6", "PC8"), pin(8, "D7", "PA8")]},
    ]


def morpho_entry(pos, label):
    if label is None:
        return pin(pos, None)
    if label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
        return pin(pos, label, label)
    return pin(pos, label)


# UM3353 Table 13. Index = position 1..38 (odd pins one row, even pins the other).
CN7 = ["PC10", "PC11", "PC12", "PD2", "VDD", "5V_EXT", "PD4", "GND", "PD0", "PD1", "PD3", "+3.3V", "PA13", "NRST", "PA14", "+3.3V",
       "PC6", "+5V", "GND", "GND", "PC2", "GND", "PC13", "VIN", "PC14", "PD5", "PC15", "PA0", "PF0", "PA1", "PF1", "PA4",
       "PF3", "PB0", "PB2", "PC4", "PB11", "PC5"]
CN10 = ["PC3", "PC9", "PB8", "PC1", "PB9", "PA3", "VREF", "5V_STLK", "GND", "PD6", "PA5", "PA12", "PA6", "PA11", "PA7", "PB12",
        "PA15", "PA2", "PB3", "GND", "PA9", "PC0", "PA8", "PB1", "PC8", "PB15", "PB4", "PB14", "PB5", "PB13", "PC7", "GND",
        "PA10", "PB10", "PB6", "PD8", "PB7", "PD9"]


def morpho():
    return [
        {"name": "CN7", "pins": [morpho_entry(i, label) for i, label in enumerate(CN7, start=1)]},
        {"name": "CN10", "pins": [morpho_entry(i, label) for i, label in enumerate(CN10, start=1)]},
    ]


for slug in ("nucleo-c071rb", "nucleo-c092rc"):
    notes = [
        "UM3353 Rev 3: ARDUINO connectors Table 12, ST morpho connectors Table 13 (shared by NUCLEO-C071RB and NUCLEO-C092RC).",
        "CN7 and CN10 are 2x19 headers; position is the connector pin number (odd pins one row, even pins the other).",
        "PA13/PA14 are shared with SWD; PC14/PC15/PF0/PF1 depend on oscillator solder bridges (Section 7.5); PA11/PA12 depend on Section 7.10; VREF is an ADC reference input (manual footnotes 1-4).",
        "No pad coordinates or outline: the mechanical drawing in the manual is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM3353 connector tables",
        "headers": arduino() + morpho(),
        "physical": None,
        "notes": notes,
    })
