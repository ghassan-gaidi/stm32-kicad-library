#!/usr/bin/env python3
"""STM32H7Rx/7Sx Nucleo-144 board on the MB1737 PCB: Zio and morpho header tables from UM3276 Rev 2.

Source: https://www.st.com/resource/en/user_manual/um3276-stm32h7rx7sx-nucleo144-board-mb1737-stmicroelectronics.pdf
(January 2025), Tables 11-14 (ARDUINO-included Zio connectors CN7, CN8, CN9, CN10) and
Table 15 (ST morpho connectors CN11, CN12). The manual covers NUCLEO-H7S3L8 only. Geometry is
not available as text, so physical stays null.

Usage: write_nucleo144_mb1737.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM3276 STM32H7Rx/7Sx Nucleo-144 board (MB1737)",
    "url": "https://www.st.com/resource/en/user_manual/um3276-stm32h7rx7sx-nucleo144-board-mb1737-stmicroelectronics.pdf",
    "commit": "Rev 2 (Jan-2025)",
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


def mk(pos, label):
    """label: 'D16:PC6' signal:mcu, 'A4:PC5|PB9' alternatives, 'NC'/'-' or a plain power name."""
    if ":" not in label:
        return pin(pos, None if label in ("NC", "-") else label)
    sig, mcu = label.split(":")
    if mcu == "NC":
        return pin(pos, sig, alt=["NC"])
    if "|" in mcu:
        return pin(pos, sig, alt=mcu.split("|"))
    return pin(pos, sig, mcu)


def interleave(odd, even):
    out = [mk(2 * i + 1, label) for i, label in enumerate(odd)]
    out += [mk(2 * i + 2, label) for i, label in enumerate(even)]
    return sorted(out, key=lambda p: p["position"])


# ---- ST Zio connectors (UM3276 Tables 11-14) ----
CN7_ODD = ["D16:PC6", "D17:PB15", "D18:PB13", "D19:PB12", "D20:PA15", "D21:PC7", "D22:PB2", "D23:PB3", "D24:PA4",
           "D25:PB4"]
CN7_EVEN = ["D15:PB8", "D14:PB9", "VREFP", "GND", "D13:PA5", "D12:PA6", "D11:PB5", "D10:PD14", "D9:PD15", "D8:PF5"]
CN8_ODD = ["NC", "IOREF", "NRST", "3V3", "5V", "GND", "GND", "VIN"]
CN8_EVEN = ["D43:PC8", "D44:PC9", "D45:PC10", "D46:PC11", "D47:PC12", "D48:PD2", "D49:PG2", "D50:PG3"]
CN9_ODD = ["A0:PA3", "A1:PC0", "A2:PC3", "A3:PC4", "A4:PC5|PB9", "A5:PF11|PB8", "D72:NC", "D71:NC", "D70:PF2",
           "D69:PF1", "D68:PF0", "GND", "D67:PD0", "D66:PD1", "D65:PG0"]
CN9_EVEN = ["D51:PD7", "D52:PD6", "D53:PD5", "D54:PA1", "D55:PD3", "GND", "D56:PG7", "D57:PE4", "D58:PE5", "D59:PC1",
            "D60:PF6", "D61:PF8", "D62:PF7", "D63:PF9", "D64:PG1"]
CN10_ODD = ["AVDD", "AGND", "GND", "A6:PB1", "A7:PC2", "A8:PF14", "D26:PO0", "D27:PO4", "GND", "D28:PP3",
            "D29:PP1", "D30:PP0", "D31:PP2", "GND", "D32:PA0", "D33:PB0", "D34:PE0"]
CN10_EVEN = ["D7:PF4", "D6:PE9", "D5:PE11", "D4:PF3", "D3:PE13", "D2:PF15", "D1:PB14", "D0:PA10", "D42:PE8",
             "D41:PE7", "GND", "D40:PE10", "D39:PE12", "D38:PE6", "D37:PE15", "D36:PB10", "D35:PB11"]


def zio():
    tables = {"CN7": (CN7_ODD, CN7_EVEN), "CN8": (CN8_ODD, CN8_EVEN), "CN9": (CN9_ODD, CN9_EVEN),
              "CN10": (CN10_ODD, CN10_EVEN)}
    return [{"name": conn, "pins": interleave(*tables[conn])} for conn in ("CN7", "CN8", "CN9", "CN10")]


# ---- ST morpho connectors CN11 / CN12 (Table 15) ----
CN11 = [("PC10", "PC11"), ("PC12", "PD2"), ("VDD", "5V_EXT"), ("BOOT0", "GND"), ("PF6", None), ("PF7", "IOREF"),
        ("PA13", "NRST"), ("PA14", "3V3"), ("PA15", "5V"), ("GND", "GND"), ("PB7", "GND"), ("PC13", "VIN"),
        ("PC14", None), ("PC15", "PA0"), ("PH0", "PA1"), ("PH1", "PA4"), ("VBAT", "PB0"), ("PC2", "PC1"),
        ("PC3", "PC0"), ("PD4", "PD3"), ("PD5", "PG2"), ("PD6", "PG3"), ("PD7", "PE2"), ("PE3", "PE4"), ("GND", "PE5"),
        ("PF1", "PF2"), ("PF0", "PF8"), ("PD1", "PF9"), ("PD0", "PG1"), ("PG0", "GND"), ("PE1", "PE6"), ("PG9", "PG15"),
        ("PG12", "PG10"), (None, "PG13"), ("PD9", "PG11")]
CN12 = [("PC9", "PC8"), ("PB8", "PC6"), ("PB9", "PC5"), ("VREFP", "5V_STLK"), ("GND", "PD8"), ("PA5", "PA12"),
        ("PA6", "PA11|PE6"), ("PA7", "PB12"), ("PB6", "PB11"), ("PC7", "GND"), ("PA9", "PB2"), ("PA8", "PB1"),
        ("PB10", "PB15"), ("PB4|PE15", "PB14"), ("PB5", "PB13"), ("PB3", "AGND"), ("PA10", "PC4"), ("PA2", "PF5"),
        ("PA3", "PF4"), ("GND", "PE8"), ("PD13", "PF10"), ("PD12", "PE7"), ("PD11", "PD14"), ("PE10", "PD15"),
        ("PE12", "PF14"), ("PE14", "PE9"), ("PE15", "GND"), ("PE13", "PE11"), ("PF13", "PF3"), ("PF12", "PF15"),
        ("PG14", "PF11"), ("GND", "PE0"), ("PD10", "PG8"), ("PG7", "PG5"), ("PG4", "PG6")]
assert len(CN11) == 35 and len(CN12) == 35


def morpho_pin(pos, label):
    if label is None:
        return pin(pos, None)
    if "|" in label:
        base, *alt = label.split("|")
        return pin(pos, base, alt=alt)
    if label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
        return pin(pos, label, label)
    return pin(pos, label)


def morpho():
    out = []
    for name, rows in (("CN11", CN11), ("CN12", CN12)):
        pins = []
        for i, (odd, even) in enumerate(rows):
            pins.append(morpho_pin(2 * i + 1, odd))
            pins.append(morpho_pin(2 * i + 2, even))
        out.append({"name": name, "pins": pins})
    return out


for slug in ("nucleo-h7s3l8",):
    notes = [
        "UM3276 Rev 2: ARDUINO-included Zio connectors Tables 11-14 (CN7, CN8, CN9, CN10), ST morpho connector Table 15 (CN11, CN12); NUCLEO-H7S3L8 only.",
        "CN7 is 2x10 (20 pins), CN8 2x8 (16), CN9 2x15 (30), CN10 2x17 (34); CN11 and CN12 are 2x35 footprints. Position is the connector pin number (odd pins one row, even pins the other). Zio pins carry the Dxx/Ax signal as pn with the STM32 pin as mcu_pin.",
        "Table 11: CN7 pin 6 VREFP (via SB48, ON by default); D23 (PB3) shares I2S3/SPI3 with JTAG SWO (exclusive). Table 12: CN8 pin 1 is NC (5V_VIN_RES); D47/D48 share SDMMC with JTAG trace (SB11/SB12 disconnect PC12/PD2).",
        "Table 13: A4/A5 default to ADC on PC5/PF11 with PB9/PB8 as I2C alternatives selected by SB7-SB10; D72/D71 are COMP1/COMP2 with NC pin.",
        "Table 14: D26-D31 are OCTOSPI1 on PO0/PO4/PP3/PP1/PP0/PP2 (quad mode, no DQS).",
        "Table 15: CN11 pin 7 BOOT0 (default 0, jumper CN11 5-7 sets 1); CN12 pin 8 5V_STLK from STLINK-V3EC; CN12 pin 14 PA11 shares the pin with PE6 (keep the other tristate), CN12 pin 27 PB4 with PE15 as motor-shield alternative (SB43/SB44); PA13/PA14 shared with SWD; PC14/PC15/PH0/PH1 disconnected by default (Table 16).",
        "No pad coordinates or outline: the mechanical drawing in the manual is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM3276 connector tables",
        "headers": zio() + morpho(),
        "physical": None,
        "notes": notes,
    })
