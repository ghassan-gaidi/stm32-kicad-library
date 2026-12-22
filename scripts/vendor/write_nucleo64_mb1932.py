#!/usr/bin/env python3
"""STM32 Nucleo-64 boards on the MB1932 PCB: Arduino and morpho header tables from UM3256 Rev 2.

Source: https://www.st.com/resource/en/user_manual/um3256-stm32-nucleo64-boards-mb1932-stmicroelectronics.pdf
(September 2025), Table 10 (ARDUINO connectors CN5, CN6, CN8, CN9) and Table 11 (ST morpho
connectors CN7, CN10). The manual covers NUCLEO-U031R8 and NUCLEO-U083RC, which share one
pin table. Geometry is not available as text, so physical stays null.

Usage: write_nucleo64_mb1932.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM3256 STM32 Nucleo-64 boards (MB1932)",
    "url": "https://www.st.com/resource/en/user_manual/um3256-stm32-nucleo64-boards-mb1932-stmicroelectronics.pdf",
    "commit": "Rev 2 (Sep-2025)",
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
    # UM3256 Table 10 (CN5 and CN9 listed 10..1 / 8..1 in the manual; recorded by pin number).
    return [
        {"name": "CN6", "pins": [pin(1, None), pin(2, "IOREF"), pin(3, "RESET", alt=["NRST"]), pin(4, "+3.3V"), pin(5, "+5V"), pin(6, "GND"), pin(7, "GND"), pin(8, "VIN")]},
        {"name": "CN8", "pins": [pin(1, "A0", "PA0"), pin(2, "A1", "PA1"), pin(3, "A2", "PA4"), pin(4, "A3", "PB0"), pin(5, "A4", alt=["PC1", "PB9"]), pin(6, "A5", alt=["PC0", "PB8"])]},
        {"name": "CN5", "pins": [pin(1, "D8", "PA9"), pin(2, "D9", "PC7"), pin(3, "D10", "PB6"), pin(4, "D11", "PA7"), pin(5, "D12", "PA6"), pin(6, "D13", "PA5"), pin(7, "GND"), pin(8, "AVDD", alt=["VREF+"]), pin(9, "D14", "PB9"), pin(10, "D15", "PB8")]},
        {"name": "CN9", "pins": [pin(1, "D0", "PA3"), pin(2, "D1", "PA2"), pin(3, "D2", "PA10"), pin(4, "D3", "PB3"), pin(5, "D4", "PB5"), pin(6, "D5", "PB4"), pin(7, "D6", "PB10"), pin(8, "D7", "PA8")]},
    ]


def morpho_entry(pos, label):
    if label is None:
        return pin(pos, None)
    if "/" in label:
        parts = label.split("/")
        return pin(pos, " or ".join(parts), alt=parts)
    if label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
        return pin(pos, label, label)
    return pin(pos, label)


# UM3256 Table 11. Index = position 1..38 (odd pins one row, even pins the other).
CN7 = ["PC10", "PC11", "PC12", "PD2", "VDD", "E5V", "BOOT0", "GND", None, None, None, "+3.3V", "PA13", "NRST", "PA14", "+3.3V",
       "PA15", "+5V", "GND", "GND", "PB7", "GND", "PC13", "VIN", "PC14", None, "PC15", "PA0", "PF0", "PA1", "PF1", "PA4",
       "VBAT", "PB0", "PC2", "PC1/PB9", "PC3", "PC0/PB8"]
CN10 = ["PC9", "PC8", "PB8", "PC6", "PB9", "PC5", "AVDD", "VBUS_STLK", "AGND", None, "PA5", "PA12", "PA6", "PA11", "PA7", "PB12",
        "PB6", "PB11", "PC7", "GND", "PA9", "PB2", "PA8", "PB1", "PB10", "PB15", "PB4", "PB14", "PB5", "PB13", "PB3", "AGND",
        "PA10", "PC4", "PA2", None, "PA3", None]


def morpho():
    return [
        {"name": "CN7", "pins": [morpho_entry(i, label) for i, label in enumerate(CN7, start=1)]},
        {"name": "CN10", "pins": [morpho_entry(i, label) for i, label in enumerate(CN10, start=1)]},
    ]


for slug in ("nucleo-u031r8", "nucleo-u083rc"):
    notes = [
        "UM3256 Rev 2: ARDUINO connectors Table 10, ST morpho connectors Table 11 (shared by NUCLEO-U031R8 and NUCLEO-U083RC).",
        "CN7 and CN10 are 2x19 headers; position is the connector pin number (odd pins one row, even pins the other).",
        "Pin names 'None' are pins the manual lists as '-' (not connected). CN7 pin 7 is BOOT0 (default 0; jumper to VDD enables 1).",
        "PA13/PA14 are shared with SWD; PA2/PA3 and PA9/PA10 are selectable as USART2/USART1 via solder bridges (manual footnote 2); A4/A5 and CN7 pins 36/38 carry solder-bridge alternatives, recorded as names.",
        "No pad coordinates or outline: the mechanical drawing in the manual is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM3256 connector tables",
        "headers": arduino() + morpho(),
        "physical": None,
        "notes": notes,
    })
