#!/usr/bin/env python3
"""STM32WL Nucleo-64 boards on the MB1389 PCB: Arduino and morpho header tables from UM2592 Rev 4.

Source: https://www.st.com/resource/en/user_manual/um2592-stm32wl-nucleo64-board-mb1389-stmicroelectronics.pdf
(November 2025), Table 17 (ARDUINO connectors CN5, CN6, CN8, CN9) and Table 18 (ST morpho
connectors CN7, CN10). The manual covers NUCLEO-WL55JC1 and NUCLEO-WL55JC2, which share one
pin table. Geometry is not available as text, so physical stays null.

Usage: write_nucleo64_mb1389.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM2592 STM32WL Nucleo-64 board (MB1389)",
    "url": "https://www.st.com/resource/en/user_manual/um2592-stm32wl-nucleo64-board-mb1389-stmicroelectronics.pdf",
    "commit": "Rev 4 (Nov-2025)",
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
    # UM2592 Table 17; default solder-bridge configuration is bold in the manual.
    return [
        {"name": "CN6", "pins": [pin(1, None), pin(2, "IOREF"), pin(3, "RESET", alt=["NRST"]), pin(4, "+3.3V"), pin(5, "+5V"), pin(6, "GND"), pin(7, "GND"), pin(8, "VIN")]},
        {"name": "CN8", "pins": [pin(1, "A0", "PB1"), pin(2, "A1", "PB2"), pin(3, "A2", "PA10"), pin(4, "A3", "PB4"), pin(5, "A4", "PB14"), pin(6, "A5", "PB13")]},
        {"name": "CN5", "pins": [pin(1, "D8", "PC2"), pin(2, "D9", "PA9"), pin(3, "D10", "PA4"), pin(4, "D11", "PA7"), pin(5, "D12", "PA6"), pin(6, "D13", "PA5"), pin(7, "GND"), pin(8, "AVDD", alt=["VREF+"]), pin(9, "D14", "PA11"), pin(10, "D15", "PA12")]},
        {"name": "CN9", "pins": [pin(1, "D0", "PB7", alt=["PA3"]), pin(2, "D1", "PB6", alt=["PA2"]), pin(3, "D2", "PB12"), pin(4, "D3", "PB3"), pin(5, "D4", "PB5"), pin(6, "D5", "PB8"), pin(7, "D6", "PB10"), pin(8, "D7", "PC1")]},
    ]


def morpho_entry(pos, label):
    if label is None:
        return pin(pos, None)
    if "/" in label:
        # default configuration is bold: first option is the default MCU pin.
        default, alt = label.split("/")
        return pin(pos, default, default, alt=[alt])
    if label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
        return pin(pos, label, label)
    return pin(pos, label)


# UM2592 Table 18. The table lists odd and even pins separately; index = connector pin number.
CN7 = ["NC", "NC", "NC", "NC", "VDD_MCU", "E5V", "BOOT0", "GND", "NC", "NC", "NC", "IOREF", "PA13", "NRST", "PA14", "+3.3V",
       "PA15", "+5V", "GND", "GND", "NC", "GND", "PC13", "VIN", "PC14", "NC", "PC15", "PB1", "NC", "PB2", "NC", "PA10",
       "VBAT", "PB4", "NC", "PB14", "NC", "PB13"]
CN10 = ["PA0", "PC4", "PA12", "PC5", "PA11", "NC", "AVDD", "5V_USB_CHGR", "GND", "NC", "PA5", "PC6", "PA6", "PC0", "PA7", "PA8",
        "PA4", "NC", "PA9", "GND", "PC2", "PB0", "PC1", "NC", "PB10", "PB9", "PB8", "PB15", "PB5", "PB11", "PB3", "AGND",
        "PB12", "NC", "PB6/PA2", "PA1", "PB7/PA3", "PC3"]


def morpho():
    out = []
    for name, labels in (("CN7", CN7), ("CN10", CN10)):
        pins = []
        for pos, label in enumerate(labels, start=1):
            pins.append(pin(pos, None) if label == "NC" else morpho_entry(pos, label))
        out.append({"name": name, "pins": pins})
    return out


for slug in ("nucleo-wl55jc1", "nucleo-wl55jc2"):
    notes = [
        "UM2592 Rev 4: ARDUINO connectors Table 17, ST morpho connectors Table 18 (shared by NUCLEO-WL55JC1 and NUCLEO-WL55JC2).",
        "CN7 and CN10 are 2x19 headers; position is the connector pin number (odd pins one row, even pins the other).",
        "Pins marked NC are recorded as None. D0/D1 and CN10 pins 35/37 carry a bold default: D0=PB7, D1=PB6, CN10 35=PB6, CN10 37=PB7; the solder-bridge alternative (PA3/PA2) is recorded in names.",
        "PA13/PA14 are shared with SWD (STLINK-V3E). 5V_USB_CHGR is the 5 V from the STLINK-V3E USB connector.",
        "No pad coordinates or outline: the mechanical drawing in the manual is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM2592 connector tables",
        "headers": arduino() + morpho(),
        "physical": None,
        "notes": notes,
    })
