#!/usr/bin/env python3
"""STM32 Nucleo-144 boards on the MB1312 PCB: ST Zio and morpho header tables from UM2179 Rev 10.

Source: https://www.st.com/resource/en/user_manual/um2179-stm32-nucleo144-boards-mb1312-stmicroelectronics.pdf
(October 2025), Table 11 (ST Zio connectors CN7, CN8, CN9, CN10) and Table 12 (ST morpho
connectors CN11, CN12). The manual covers NUCLEO-L496ZG, NUCLEO-L496ZG-P, NUCLEO-L4A6ZG,
NUCLEO-L4P5ZG, NUCLEO-L4R5ZI and NUCLEO-L4R5ZI-P, which share one pin table except footnote 5:
PB11 and PG15 are not available on the '-P' suffixed boards (figures 12 and 16 show CN10 pin 34
as D35/NC). Geometry is not available as text, so physical stays null.

Usage: write_nucleo144_mb1312.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM2179 STM32 Nucleo-144 boards (MB1312)",
    "url": "https://www.st.com/resource/en/user_manual/um2179-stm32-nucleo144-boards-mb1312-stmicroelectronics.pdf",
    "commit": "Rev 10 (Oct-2025)",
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
    """label: 'D16:PC6' signal:mcu, 'NC'/'-', or a plain power name."""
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


# ---- ST Zio connectors (UM2179 Table 11, shared by all six boards) ----
CN8_ODD = ["NC", "IOREF", "RESET", "+3.3V", "+5V", "GND", "GND", "VIN"]
CN8_EVEN = ["D43:PC8", "D44:PC9", "D45:PC10", "D46:PC11", "D47:PC12", "D48:PD2", "D49:PF3", "D50:PF5"]
CN9_ODD = ["A0:PA3", "A1:PC0", "A2:PC3", "A3:PC1", "A4:PC4", "A5:PC5", "D72:PB2", "D71:PB6", "D70:PF2", "D69:PF1",
           "D68:PF0", "GND", "D67:PD0", "D66:PD1", "D65:PG0"]
CN9_EVEN = ["D51:PD7", "D52:PD6", "D53:PD5", "D54:PD4", "D55:PD3", "GND", "D56:PE2", "D57:PE4", "D58:PE5", "D59:PE6",
            "D60:PE3", "D61:PF8", "D62:PF7", "D63:PF9", "D64:PG1"]
CN7_ODD = ["D16:PC6", "D17:PB15", "D18:PB13", "D19:PB12", "D20:PA4", "D21:PB4", "D22:PB5", "D23:PB3", "D24:PA4",
           "D25:PB4"]
CN7_EVEN = ["D15:PB8", "D14:PB9", "AREF", "GND", "D13:PA5", "D12:PA6", "D11:PA7", "D10:PD14", "D9:PD15", "D8:PF12"]
CN10_ODD = ["AVDD", "AGND", "GND", "A6:PB1", "A7:PC2", "A8:PA1", "D26:PA2", "D27:PB10", "GND", "D28:PE15",
            "D29:PB0", "D30:PE12", "D31:PE14", "GND", "D32:PA0", "D33:PB0", "D34:PE0"]
CN10_EVEN = ["D7:PF13", "D6:PE9", "D5:PE11", "D4:PF14", "D3:PE13", "D2:PF15", "D1:PD8", "D0:PD9", "D42:PE8",
             "D41:PE7", "GND", "D40:PE10", "D39:PE12", "D38:PE14", "D37:PE15", "D36:PB10", "D35:PB11"]


def zio():
    tables = {"CN8": (CN8_ODD, CN8_EVEN), "CN9": (CN9_ODD, CN9_EVEN), "CN7": (CN7_ODD, CN7_EVEN),
              "CN10": (CN10_ODD, CN10_EVEN)}
    return [{"name": conn, "pins": interleave(*tables[conn])} for conn in ("CN7", "CN8", "CN9", "CN10")]


# ---- ST morpho connectors CN11 / CN12 (Table 12) ----
CN11 = [("PC10", "PC11"), ("PC12", "PD2"), ("VDD", "E5V"), ("BOOT0", "GND"), ("PF6", None), ("PF7", "IOREF"),
        ("PA13", "RESET"), ("PA14", "+3.3V"), ("PA15", "+5V"), ("GND", "GND"), ("PB7", "GND"), ("PC13", "VIN"),
        ("PC14", None), ("PC15", "PA0"), ("PH0", "PA1"), ("PH1", "PA4"), ("VBAT", "PB0"), ("PC2", "PC1"),
        ("PC3", "PC0"), ("PD4", "PD3"), ("PD5", "PG2"), ("PD6", "PG3"), ("PD7", "PE2"), ("PE3", "PE4"),
        ("GND", "PE5"), ("PF1", "PF2"), ("PF0", "PF8"), ("PD1", "PF9"), ("PD0", "PG1"), ("PG0", "GND"),
        ("PE1", "PE6"), ("PG9", "PG15"), ("PG12", "PG10"), (None, "PG13"), ("PD9", "PG11")]
CN12 = [("PC9", "PC8"), ("PB8", "PC6"), ("PB9", "PC5"), ("VREFP", "U5V"), ("GND", "PD8"), ("PA5", "PA12"),
        ("PA6", "PA11"), ("PA7", "PB12"), ("PB6", "PB11"), ("PC7", "GND"), ("PA9", "PB2"), ("PA8", "PB1"),
        ("PB10", "PB15"), ("PB4", "PB14"), ("PB5", "PB13"), ("PB3", "AGND"), ("PA10", "PC4"), ("PA2", "PF5"),
        ("PA3", "PF4"), ("GND", "PE8"), ("PD13", "PF10"), ("PD12", "PE7"), ("PD11", "PD14"), ("PE10", "PD15"),
        ("PE12", "PF14"), ("PE14", "PE9"), ("PE15", "GND"), ("PE13", "PE11"), ("PF13", "PF3"), ("PF12", "PF15"),
        ("PG14", "PF11"), ("GND", "PE0"), ("PD10", "PG8"), ("PG7", "PG5"), ("PG4", "PG6")]
assert len(CN11) == 35 and len(CN12) == 35


def morpho(p_minus):
    out = []
    for name, rows in (("CN11", CN11), ("CN12", CN12)):
        pins = []
        for i, (odd, even) in enumerate(rows):
            for pos, label in ((2 * i + 1, odd), (2 * i + 2, even)):
                if label is None:
                    pins.append(pin(pos, None))
                elif p_minus and label in ("PG15", "PB11"):
                    pins.append(pin(pos, None))  # footnote 5: not available on '-P' boards
                elif label == "BOOT0":
                    pins.append(pin(pos, "BOOT0", alt=["PH3"]))
                elif label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
                    pins.append(pin(pos, label, label))
                else:
                    pins.append(pin(pos, label))
        out.append({"name": name, "pins": pins})
    return out


BOARDS = {
    "nucleo-l496zg": False,
    "nucleo-l496zg-p": True,
    "nucleo-l4a6zg": False,
    "nucleo-l4p5zg": False,
    "nucleo-l4r5zi": False,
    "nucleo-l4r5zi-p": True,
}

for slug, p_minus in BOARDS.items():
    headers = zio()
    if p_minus:
        # Figures 12 and 16 show CN10 pin 34 as D35/NC on the '-P' boards; CN12 pin 18 and
        # CN11 pin 64 are PB11/PG15 (footnote 5).
        cn10 = next(h for h in headers if h["name"] == "CN10")
        d35 = next(p for p in cn10["pins"] if p["position"] == 34)
        d35.pop("mcu_pin", None)
    headers += morpho(p_minus)
    notes = [
        "UM2179 Rev 10: ST Zio connectors Table 11 (CN7, CN8, CN9, CN10), ST morpho connectors Table 12 (CN11, CN12). Shared by NUCLEO-L496ZG, L496ZG-P, L4A6ZG, L4P5ZG, L4R5ZI and L4R5ZI-P.",
        "CN11 and CN12 are 2x35 headers; position is the connector pin number (odd pins one row, even pins the other). Zio headers carry the Dxx/Ax signal as pn with the STM32 pin as mcu_pin.",
        "Table 11 footnotes: A4/A5 do not support I2C; VREF+ is not connected to CN7 by default; QSPI signals (PA2, PB10, PE15, PB0, PE12, PE14) are shared with timer signals on CN10; PB11 is not available on '-P' suffixed boards.",
        "Table 12 footnotes: BOOT0 (PH3-BOOT0) defaults to 0 and can be set to 1 with a jumper on CN11 pins 5-7; VREF+ is not connected to CN12 by default; U5V is the +5 V power from the ST-LINK/V2-1 USB connector; PA13/PA14 are shared with SWD.",
        "On the '-P' boards (L496ZG-P, L4R5ZI-P), PB11 and PG15 are not available: CN10 pin 34 keeps pn D35 without an mcu_pin (figures 12 and 16 show NC), CN12 pin 18 and CN11 pin 64 are recorded as None.",
        "No pad coordinates or outline: the mechanical drawing in the manual is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM2179 connector tables (shared base plus '-P' board delta)",
        "headers": headers,
        "physical": None,
        "notes": notes,
    })
