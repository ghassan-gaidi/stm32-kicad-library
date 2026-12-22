#!/usr/bin/env python3
"""STM32 Nucleo-64 boards on the MB1360 PCB: Arduino and morpho header tables from UM2324 Rev 5.

Source: https://www.st.com/resource/en/user_manual/um2324-stm32-nucleo64-boards-mb1360-stmicroelectronics.pdf
(10-Jul-2024), Table 12 (ARDUINO connectors CN5, CN6, CN8, CN9) and Figure 17 (ST morpho
connectors CN7, CN10; the figure is drawn for NUCLEO-G070RB and presented as the MB1360
morpho pinout). The manual covers NUCLEO-G070RB, NUCLEO-G071RB and NUCLEO-G0B1RE, which
share one Arduino table; the morpho figure is applied to all three. Geometry is not
available as text (mechanical dimensions are an image), so physical stays null.

Usage: write_nucleo64_mb1360.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM2324 STM32 Nucleo-64 boards (MB1360)",
    "url": "https://www.st.com/resource/en/user_manual/um2324-stm32-nucleo64-boards-mb1360-stmicroelectronics.pdf",
    "commit": "Rev 5 (10-Jul-2024)",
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
    # UM2324 Table 12, shared by all three MB1360 boards.
    return [
        {"name": "CN6", "pins": [pin(1, None), pin(2, "IOREF"), pin(3, "RESET", alt=["NRST"]), pin(4, "+3.3V"), pin(5, "+5V"), pin(6, "GND"), pin(7, "GND"), pin(8, "VIN")]},
        {"name": "CN8", "pins": [pin(1, "A0", "PA0"), pin(2, "A1", "PA1"), pin(3, "A2", "PA4"), pin(4, "A3", "PB1"), pin(5, "A4", alt=["PB11", "PB9"]), pin(6, "A5", alt=["PB12", "PB8"])]},
        {"name": "CN5", "pins": [pin(1, "D8", "PA9"), pin(2, "D9", "PC7"), pin(3, "D10", "PB0"), pin(4, "D11", "PA7"), pin(5, "D12", "PA6"), pin(6, "D13", "PA5"), pin(7, "GND"), pin(8, "AREF", alt=["AVDD"]), pin(9, "D14", "PB9"), pin(10, "D15", "PB8")]},
        {"name": "CN9", "pins": [pin(1, "D0", "PC5"), pin(2, "D1", "PC4"), pin(3, "D2", "PA10"), pin(4, "D3", "PB3"), pin(5, "D4", "PB5"), pin(6, "D5", "PB4"), pin(7, "D6", "PB14"), pin(8, "D7", "PA8")]},
    ]


def morpho_entry(pos, label):
    # 'PB11/PB9' solder-bridge alternative; plain MCU pin names carry mcu_pin.
    if "/" in label:
        primary, alt = label.split("/", 1)
        return pin(pos, f"{primary} or {alt}", alt=[primary, alt])
    if label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
        return pin(pos, label, label)
    return pin(pos, label)


# UM2324 Figure 17 (drawn for NUCLEO-G070RB). Index = position 1..38; odd pins are the
# left-hand labels, even pins the right-hand labels in the figure.
CN7 = ["PC10", "PC11", "PC12", "PD2", "VDD", "E5V", "PA14", "GND", "PD0", "PD1", "PD3", "IOREF", "PA13", "NRST", "PD4", "+3.3V",
       "PA15", "+5V", "GND", "GND", "PB7", "GND", "PC13", "VIN", "PC14", "PD5", "PC15", "PA0", "PF0", "PA1", "PF1", "PA4",
       "VBAT", "PB1", "PC2", "PB11/PB9", "PC3", "PB12/PB8"]
CN10 = ["PC9", "PC8", "PB8", "PC6", "PB9", "PA3", "AVDD", "5V-USB-CHG", "GND", "PD6", "PA5", "PA12", "PA6", "PA11", "PA7", "PC1",
        "PB0", "PC0", "PC7", "GND", "PA9", "PB2", "PA8", "PB6", "PB14", "PB15", "PB4", "PB10", "PB5", "PB13", "PB3", "AGND",
        "PA10", "PA2", "PC4", "PD8", "PC5", "PD9"]


def morpho():
    return [
        {"name": "CN7", "pins": [morpho_entry(i, label) for i, label in enumerate(CN7, start=1)]},
        {"name": "CN10", "pins": [morpho_entry(i, label) for i, label in enumerate(CN10, start=1)]},
    ]


HEADERS = arduino() + morpho()

for slug in ("nucleo-g070rb", "nucleo-g071rb", "nucleo-g0b1re"):
    notes = [
        "UM2324 Rev 5: ARDUINO connectors Table 12, ST morpho connectors Figure 17 (drawn for NUCLEO-G070RB, presented as the MB1360 pinout).",
        "CN7 and CN10 are 2x19 headers; position is the connector pin number (odd pins one row, even pins the other). A4/A5 and CN7 pins 36/38 are solder-bridge alternatives, recorded as names.",
        "Table 12 gives D0/D1 as PC5/PC4; the Figure 17 note says PA2/PA3. Table 12 and the figure labels are recorded.",
        "No pad coordinates or outline: the mechanical drawing in the manual is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM2324 connector table and morpho figure",
        "headers": HEADERS,
        "physical": None,
        "notes": notes,
    })
