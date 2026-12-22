#!/usr/bin/env python3
"""STM32 Nucleo-64 board on the MB1355 PCB: Arduino and morpho header tables from UM2819 Rev 1.

Source: https://www.st.com/resource/en/user_manual/um2819-stm32wb-nucleo64-board-mb1355-stmicroelectronics.pdf
(November 2025), Table 9 (ARDUINO connectors CN5, CN6, CN8, CN9) and Table 10 (ST morpho
connectors CN7, CN10). The manual covers NUCLEO-WB55RG only. Geometry is not available as
text (mechanical dimensions are an image), so physical stays null.

Usage: write_nucleo64_mb1355.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM2819 STM32 Nucleo-64 board (MB1355)",
    "url": "https://www.st.com/resource/en/user_manual/um2819-stm32wb-nucleo64-board-mb1355-stmicroelectronics.pdf",
    "commit": "Rev 1 (Nov-2025)",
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
    # UM2819 Table 9.
    return [
        {"name": "CN6", "pins": [pin(1, None), pin(2, "IOREF", alt=["3V3"]), pin(3, "RESET", alt=["NRST"]), pin(4, "+3.3V"), pin(5, "+5V"), pin(6, "GND"), pin(7, "GND"), pin(8, "VIN")]},
        {"name": "CN8", "pins": [pin(1, "A0", "PC0"), pin(2, "A1", "PC1"), pin(3, "A2", "PA1"), pin(4, "A3", "PA0"), pin(5, "A4", "PC3"), pin(6, "A5", "PC2")]},
        {"name": "CN9", "pins": [pin(1, "D0", "PA3"), pin(2, "D1", "PA2"), pin(3, "D2", "PC6"), pin(4, "D3", "PA10"), pin(5, "D4", "PC10"), pin(6, "D5", "PA15"), pin(7, "D6", "PA8"), pin(8, "D7", "PC13", alt=["SW1"])]},
        {"name": "CN5", "pins": [pin(1, "D8", "PC12"), pin(2, "D9", "PA9"), pin(3, "D10", alt=["PA4", "PB10"]), pin(4, "D11", "PA7"), pin(5, "D12", "PA6"), pin(6, "D13", "PA5"), pin(7, "GND"), pin(8, "AVDD", alt=["VDDA"]), pin(9, "D14", "PB9"), pin(10, "D15", "PB8")]},
    ]


def alts(pos, *names):
    """Solder-bridge alternative MCU pins (manual footnote 1), recorded as names."""
    return pin(pos, " or ".join(names), alt=list(names))


def morpho_entry(pos, label):
    if label is None:
        return pin(pos, None)
    if "/" in label:
        return alts(pos, *label.split("/"))
    if "(OSC32" in label:
        base = label.split(" ")[0]
        return pin(pos, base, base, alt=[label.split("(")[1].rstrip(")")])
    if label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
        return pin(pos, label, label)
    return pin(pos, label)


# UM2819 Table 10. Index = position 1..38 (odd pins one row, even pins the other).
CN7 = ["PB11", "PB2", "PC5", "PE4", "VDD", "5V_EXT", "PH3/BOOT0", "GND", None, None, None, "IOREF", "PA13", "NRST", "PA14", "+3.3V",
       None, "+5V", "GND", "GND", None, None, None, "VIN", "PC14 (OSC32_IN)", None, "PC15 (OSC32_OUT)", "PC0", None, "PC1", None, "PA1/PB6",
       "VBAT", "PA0", None, "PC3", None, "PC2"]
CN10 = ["PC4", None, "PB8", "PB4", "PB9", "PB7", "VDDA", "5V_USB_MCU", "GND", None, "PA5", "PA11", "PA6", "PA12", "PA7/PA10", "PB12",
        # Table 10 prints "PA12PA4/PB10(1)"; Figure 28 and Table 9 show PA4/PB10.
        "PA4/PB10", None, "PA9", "GND", "PC12", "PB0", "PC13", "PB1", "PA8", "PB15/PB5/PA9", "PA15", "PB14", "PC10", "PB13/PB3", "PA10", "GND",
        "PC6", "PB6", "PA2/PC11", "PD0", "PA3", "PD1"]


def morpho():
    return [
        {"name": "CN7", "pins": [morpho_entry(i, label) for i, label in enumerate(CN7, start=1)]},
        {"name": "CN10", "pins": [morpho_entry(i, label) for i, label in enumerate(CN10, start=1)]},
    ]


for slug in ("nucleo-wb55rg",):
    notes = [
        "UM2819 Rev 1: ARDUINO connectors Table 9, ST morpho connectors Table 10.",
        "CN7 and CN10 are 2x19 headers; position is the connector pin number (odd pins one row, even pins the other).",
        "Pin names 'None' are pins the manual lists as not connected ('nc'). CN7 pin 10 is 'nc (reserved for tests)'.",
        "Pins marked (1) in the manual require changing solder bridges: PA1/PB6, PA4/PB10, PA7/PA10, PA11, PA12, PB15/PB5/PA9, PB13/PB3, PA2/PC11 and D10; D7 is PC13 (SW1). Recorded as 'X or Y' alternatives.",
        "Table 10 prints CN10 pin 17 as 'PA12PA4/PB10(1)', apparently a typo: Figure 28 and Table 9 show PA4/PB10, which is recorded.",
        "No pad coordinates or outline: the mechanical drawing in the manual is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM2819 connector tables",
        "headers": arduino() + morpho(),
        "physical": None,
        "notes": notes,
    })
