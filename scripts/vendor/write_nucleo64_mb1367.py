#!/usr/bin/env python3
"""STM32G4 Nucleo-64 boards on the MB1367 PCB: Arduino and morpho headers from UM2505 Rev 7.

Source: https://www.st.com/resource/en/user_manual/um2505-stm32g4-nucleo64-boards-mb1367-stmicroelectronics.pdf
(May 2026), Table 15 (ARDUINO connectors CN6, CN8, CN5, CN9) and Table 16 (ST morpho
connectors CN7, CN10). The manual covers NUCLEO-G431RB, NUCLEO-G474RE and NUCLEO-G491RE,
which share one pinout. Geometry is not available as text, so physical stays null.

Usage: write_nucleo64_mb1367.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM2505 STM32G4 Nucleo-64 boards (MB1367)",
    "url": "https://www.st.com/resource/en/user_manual/um2505-stm32g4-nucleo64-boards-mb1367-stmicroelectronics.pdf",
    "commit": "Rev 7 (May-2026)",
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
    # UM2505 Table 15. CN5/CN9 pin names print composite labels (SCL/D15, PWM/D9, TX/D1);
    # recorded as the D-number like the other Nucleo-64 tables.
    return [
        {"name": "CN6", "pins": [pin(1, None), pin(2, "IOREF"), pin(3, "RESET", alt=["NRST"]), pin(4, "+3.3V"), pin(5, "+5V"), pin(6, "GND"), pin(7, "GND"), pin(8, "VIN")]},
        {"name": "CN8", "pins": [pin(1, "A0", "PA0"), pin(2, "A1", "PA1"), pin(3, "A2", "PA4"), pin(4, "A3", "PB0"), pin(5, "A4", alt=["PC1", "PB9"]), pin(6, "A5", alt=["PC0", "PA15"])]},
        {"name": "CN5", "pins": [pin(1, "D8", "PA9"), pin(2, "D9", "PC7"), pin(3, "D10", "PB6"), pin(4, "D11", "PA7"), pin(5, "D12", "PA6"), pin(6, "D13", "PA5"), pin(7, "GND"), pin(8, "VREFP", alt=["VREF+"]), pin(9, "D14", "PB9"), pin(10, "D15", "PB8")]},
        {"name": "CN9", "pins": [pin(1, "D0", alt=["PA3", "PC5"]), pin(2, "D1", alt=["PA2", "PC4"]), pin(3, "D2", "PA10"), pin(4, "D3", "PB3"), pin(5, "D4", "PB5"), pin(6, "D5", "PB4"), pin(7, "D6", "PB10"), pin(8, "D7", "PA8")]},
    ]


def morpho_entry(pos, label):
    if label is None:
        return pin(pos, None)
    if "/" in label:
        parts = label.split("/")
        return pin(pos, " or ".join(parts), alt=parts)
    if label == "BOOT0":
        return pin(pos, "BOOT0", alt=["PB8"])
    if label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
        return pin(pos, label, label)
    return pin(pos, label)


# UM2505 Table 16. Index = position 1..38 (odd pins one row, even pins the other).
CN7 = ["PC10", "PC11", "PC12", "PD2", "VDD", "E5V", "BOOT0", "GND", None, None, None, "IOREF", "PA13", "NRST", "PA14", "+3.3V",
       "PA15", "+5V", "GND", "GND", "PB7", "GND", "PC13", "VIN", "PC14", None, "PC15", "PA0", "PF0", "PA1", "PF1", "PA4",
       "VBAT", "PB0", "PC2", "PC1/PB9", "PC3", "PC0/PA15"]
CN10 = ["PC9", "PC8", "PB8", "PC6", "PB9", "PC5", "VREFP", "5V_USB_CHGR", "GND", None, "PA5", "PA12", "PA6", "PA11", "PA7", "PB12",
        "PB6", "PB11", "PC7", "GND", "PA9", "PB2", "PA8", "PB1", "PB10", "PB15", "PB4", "PB14", "PB5", "PB13", "PB3", "AGND",
        "PA10", "PC4", "PA2/PC4", None, "PA3/PC5", None]
assert len(CN7) == 38 and len(CN10) == 38

for slug in ("nucleo-g431rb", "nucleo-g474re", "nucleo-g491re"):
    notes = [
        "UM2505 Rev 7: ARDUINO connectors CN6 power, CN8 analog, CN5 digital D15-D8 and CN9 digital D7-D0 (Table 15); ST morpho connectors CN7 and CN10 (Table 16).",
        "CN7 and CN10 are 2x19 headers; position is the connector pin number (odd pins one row, even pins the other). NC pins are recorded as None.",
        "Table 15 CN5 pin 8 is VREFP (Figure 18 prints AVDD); Table 16 CN10 pin 7 is VREFP with AVDD tied to VREF+ and CN10 pin 8 is 5V_USB_CHGR.",
        "CN7 pin 7 is BOOT0 (Figure 18: PB8-BOOT0; Table 16 note 2: BOOT0 is not connected by default, PB8/BOOT0 when option bytes enable it); PB8 is recorded as an alternative.",
        "A4/A5, CN7 pins 36/38 and CN10 pins 35/37 list solder-bridge alternatives, recorded as names; D0/D1 default to USART1 (PC5/PC4) per the Figure 18 note. No pad coordinates or outline: the mechanical drawing is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM2505 connector tables",
        "headers": arduino() + [
            {"name": "CN7", "pins": [morpho_entry(i, label) for i, label in enumerate(CN7, start=1)]},
            {"name": "CN10", "pins": [morpho_entry(i, label) for i, label in enumerate(CN10, start=1)]},
        ],
        "physical": None,
        "notes": notes,
    })
