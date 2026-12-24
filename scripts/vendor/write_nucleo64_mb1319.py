#!/usr/bin/env python3
"""STM32 Nucleo-64-P boards on the MB1319 PCB: Arduino and morpho headers from UM2206 Rev 6.

Source: https://www.st.com/resource/en/user_manual/um2206-stm32-nucleo64p-boards-mb1319-stmicroelectronics.pdf
(24-Jun-2022), Table 14 (ARDUINO connectors CN8, CN10, CN7, CN9) and Figure 18 (ST morpho
connectors CN5, CN6; image-only pinout). The manual covers NUCLEO-L412RB-P, NUCLEO-L433RC-P
and NUCLEO-L452RE-P, which share one connector pinout. Geometry is not available as text,
so physical stays null.

Usage: write_nucleo64_mb1319.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM2206 STM32 Nucleo-64-P boards (MB1319)",
    "url": "https://www.st.com/resource/en/user_manual/um2206-stm32-nucleo64p-boards-mb1319-stmicroelectronics.pdf",
    "commit": "Rev 6 (24-Jun-2022)",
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
    # UM2206 Table 14. CN7/CN9 pin names print composite labels (SCL/D15, PWM/D9, TX/D1);
    # recorded as the D-number like the other Nucleo-64 tables.
    return [
        {"name": "CN8", "pins": [pin(1, None), pin(2, "IOREF"), pin(3, "RESET", alt=["NRST"]), pin(4, "+3.3V"), pin(5, "+5V"), pin(6, "GND"), pin(7, "GND"), pin(8, "VIN")]},
        {"name": "CN10", "pins": [pin(1, "A0", "PA0"), pin(2, "A1", "PA1"), pin(3, "A2", "PC3"), pin(4, "A3", "PC2"), pin(5, "A4", "PC1"), pin(6, "A5", "PC0")]},
        {"name": "CN7", "pins": [pin(1, "D8", "PB6"), pin(2, "D9", "PA8"), pin(3, "D10", "PA11"), pin(4, "D11", "PB15"), pin(5, "D12", "PB14"), pin(6, "D13", "PB13"), pin(7, "GND"), pin(8, "AVDD", alt=["VREF"]), pin(9, "D14", "PB7"), pin(10, "D15", "PB8")]},
        {"name": "CN9", "pins": [pin(1, "D0", alt=["PA3", "PA10"]), pin(2, "D1", alt=["PA2", "PA9"]), pin(3, "D2", "PA12"), pin(4, "D3", "PB3"), pin(5, "D4", "PB5"), pin(6, "D5", "PA15"), pin(7, "D6", "PB10"), pin(8, "D7", "PC7")]},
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


# UM2206 Figure 18 (image). Index = position 1..38; odd pins are the left-hand labels,
# even pins the right-hand labels in the figure. "NC" is recorded as None.
CN5 = ["PC10", "PC11", "PC12", "PD2", "VDD", "E5V", "BOOT0", "GND", None, None, None, "IOREF", "PB12", "NRST", "PA13", "+3.3V",
       "PA14", "+5V", "GND", "GND", None, "GND", "PC13", "VIN", "PC14", None, "PC15", "PA0", "PH0", "PA1", "PH1", "PC3",
       "VBAT", "PC2", "PB4", "PC1", "PB9", "PC0"]
CN6 = ["PC9", "PC8", "PB8", "PC6", "PB7", "PC5", "AVDD", "5V-STLINK", "GND", "PB0", "PB13", "PA10", "PB14", "PA9", "PB15", "PB11",
       "PA11", "PB2", "PA8", "GND", "PB6", "PB1", "PC7", "PA7", "PB10", "PA6", "PA15", "PA5", "PB5", "PA4", "PB3", "AGND",
       "PA12", "PC4", "PA2/PA9", "PA3", "PA3/PA10", "PA2"]
assert len(CN5) == 38 and len(CN6) == 38

for slug in ("nucleo-l412rb-p", "nucleo-l433rc-p", "nucleo-l452re-p"):
    notes = [
        "UM2206 Rev 6: ARDUINO connectors CN8 power, CN10 analog, CN7 digital D15-D8 and CN9 digital D7-D0 (Table 14); ST morpho connectors CN5 and CN6 (Figure 18, image-only pinout).",
        "CN5 and CN6 are 2x19 headers; position is the connector pin number (odd pins one row, even pins the other). NC pins are recorded as None.",
        "Figure 18 prints 3V3/5V on CN5 pins 16/18 (recorded +3.3V/+5V); CN5 pin 7 is BOOT0 (Table 16: PH3-BOOT0).",
        "CN9 D0/D1 and CN6 pins 37/35 list PA3/PA10 and PA2/PA9 solder-bridge alternatives, recorded as names; ARDUINO D0/D1 default to USART1 (PA10/PA9) per the Figure 18 note and Section 6.9.",
        "CN7 pin 8 AVDD carries VREF (Figure 18: AVDD); no pad coordinates or outline: the mechanical drawing is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM2206 connector table and morpho figure",
        "headers": arduino() + [
            {"name": "CN5", "pins": [morpho_entry(i, label) for i, label in enumerate(CN5, start=1)]},
            {"name": "CN6", "pins": [morpho_entry(i, label) for i, label in enumerate(CN6, start=1)]},
        ],
        "physical": None,
        "notes": notes,
    })
