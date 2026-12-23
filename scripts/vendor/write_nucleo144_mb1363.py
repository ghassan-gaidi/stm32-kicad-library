#!/usr/bin/env python3
"""STM32H7 Nucleo-144 boards on the MB1363 PCB: ST Zio and morpho header tables from UM2408 Rev 6.

Source: https://www.st.com/resource/en/user_manual/um2408-stm32h7-nucleo144-boards-mb1363-stmicroelectronics.pdf
(February 2025), Table 17 (NUCLEO-H745ZI-Q and NUCLEO-H755ZI-Q pin assignments), Table 18
(NUCLEO-H7A3ZI-Q pin assignments) and Table 19 (ST morpho connectors CN11, CN12). Tables 17
and 18 share one base with three differences, applied as deltas. Geometry is not available as
text (the mechanical drawing is an image), so physical stays null.

Usage: write_nucleo144_mb1363.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM2408 STM32H7 Nucleo-144 boards (MB1363)",
    "url": "https://www.st.com/resource/en/user_manual/um2408-stm32h7-nucleo144-boards-mb1363-stmicroelectronics.pdf",
    "commit": "Rev 6 (Feb-2025)",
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
    """label: 'D16:PC6' signal:mcu, 'A4:PC2_C|PB9' alternatives, 'NC' or a plain power name."""
    if ":" not in label:
        return pin(pos, None if label == "NC" else label)
    sig, mcu = label.split(":", 1)
    if "|" in mcu:
        return pin(pos, sig, alt=mcu.split("|"))
    return pin(pos, sig, mcu)


def interleave(odd, even):
    out = []
    for i, label in enumerate(odd):
        out.append(mk(2 * i + 1, label))
    for i, label in enumerate(even):
        out.append(mk(2 * i + 2, label))
    return sorted(out, key=lambda p: p["position"])


# ---- ST Zio connectors (UM2408 Table 17, H745ZI-Q / H755ZI-Q) ----
CN8_ODD = ["NC", "IOREF", "RESET", "+3.3V", "+5V", "GND", "GND", "VIN"]
CN8_EVEN = ["D43:PC8", "D44:PC9", "D45:PC10", "D46:PC11", "D47:PC12", "D48:PD2", "D49:PG10", "D50:PG8"]
CN9_ODD = ["A0:PA3", "A1:PC0", "A2:PC3_C", "A3:PB1", "A4:PC2_C|PB9", "A5:PF11|PB8", "D72:PB2", "D71:PE9", "D70:PB5",
           "D69:PF14", "D68:PF15", "GND", "D67:PD0", "D66:PD1", "D65:PB14"]
CN9_EVEN = ["D51:PD7", "D52:PD6", "D53:PD5", "D54:PD4", "D55:PD3", "GND", "D56:PE2", "D57:PE4", "D58:PE5", "D59:PE6",
            "D60:PE3", "D61:PF8", "D62:PF7", "D63:PF9", "D64:PD10"]
CN7_ODD = ["D16:PC6", "D17:PB15", "D18:PB13", "D19:PB12", "D20:PA15", "D21:PC7", "D22:PB5", "D23:PB3", "D24:PA4", "D25:PB4"]
CN7_EVEN = ["D15:PB8", "D14:PB9", "AREF", "GND", "D13:PA5", "D12:PA6", "D11:PB5", "D10:PD14", "D9:PD15", "D8:PG9"]
CN10_ODD = ["VDDA", "AGND", "GND", "A6:PF6", "A7:PF10", "A8:PA2", "D26:PG6", "D27:PB2", "GND", "D28:PD13", "D29:PD12",
            "D30:PD11", "D31:PE2", "GND", "D32:PA0", "D33:PB0", "D34:PE0"]
CN10_EVEN = ["D7:PG12", "D6:PA8", "D5:PE11", "D4:PE14", "D3:PE13", "D2:PG14", "D1:PB6", "D0:PB7", "D42:PE8", "D41:PE7",
             "GND", "D40:PE10", "D39:PE12", "D38:PE6", "D37:PE15", "D36:PB10", "D35:PB11"]

# Table 18 (H7A3ZI-Q) differs from Table 17 at these positions only.
H7A3_DELTAS = {("CN7", 14): "D11:PA7", ("CN10", 7): "A6:PC1", ("CN10", 9): "A7:PC5"}


def zio(deltas):
    tables = {"CN8": (CN8_ODD, CN8_EVEN), "CN9": (CN9_ODD, CN9_EVEN), "CN7": (CN7_ODD, CN7_EVEN), "CN10": (CN10_ODD, CN10_EVEN)}
    pending = {}
    for (conn, pos), label in deltas.items():
        pending.setdefault(conn, {})[pos] = label
    out = []
    for conn, (odd, even) in tables.items():
        odd, even = list(odd), list(even)
        for pos, label in pending.get(conn, {}).items():
            (odd if pos % 2 else even)[(pos - 1) // 2] = label
        out.append({"name": conn, "pins": interleave(odd, even)})
    return out


# ---- ST morpho connectors CN11 / CN12 (Table 19) ----
CN11 = [("PC10", "PC11"), ("PC12", "PD2"), ("3V3_VDD", "5V_EXT"), ("BOOT0", "GND"), ("PF6", None), ("PF7", "IOREF"),
        ("PA13", "RESET"), ("PA14", "+3.3V"), ("PA15", "+5V"), ("GND", "GND"), ("PB7", "GND"), ("PC13", "VIN"),
        ("PC14", None), ("PC15", "PA0"), ("PH0", "PA1"), ("PH1", "PA4"), ("VBAT", "PB0"), ("PC2", "PC1"),
        ("PC3", "PC0"), ("PD4", "PD3"), ("PD5", None), ("PD6", None), ("PD7", "PE2"), ("PE3", "PE4"), ("GND", "PE5"),
        (None, None), (None, "PF8"), ("PD1", "PF9"), ("PD0", None), (None, "GND"), ("PE1", "PE6"), ("PG9", None),
        ("PG12", "PG10"), (None, "PG13"), ("PD9", "PG11")]
CN12 = [("PC9", "PC8"), ("PB8", "PC6"), ("PB9", "PC5"), ("VREFP", "5V_USB_STLK"), ("GND", "PD8"), ("PA5", "PA12 or NC"),
        ("PA6", "PA11 or PE6"), ("PA7", "PB12"), ("PB6", "PB11"), ("PC7", "GND"), ("PA9", "PB2"), ("PA8", "PB1"),
        ("PB10", "PB15"), ("PB4", "PB14 or PE15"), ("PB5 or PA4", "PB13 or PE8"), ("PB3", "AGND"), ("PA10", "PC4"),
        ("PA2", None), ("PA3", None), ("GND", "PE8"), ("PD13", "PF10"), ("PD12", "PE7"), ("PD11", "PD14"),
        ("PE10", "PD15"), ("PE12", "PF14"), ("PE14", "PE9"), ("PE15", "GND"), ("PE13", "PE11"), (None, None),
        (None, "PF15"), ("PG14", "PF11"), ("GND", "PE0"), ("PD10", "PG8"), ("PG7", None), (None, "PG6")]
assert len(CN11) == 35 and len(CN12) == 35


def morpho_pin(pos, label):
    if label is None:
        return pin(pos, None)
    if " or " in label:
        parts = label.split(" or ")
        return pin(pos, label, alt=parts)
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


BOARDS = {
    "nucleo-h745zi-q": {},
    "nucleo-h755zi-q": {},
    "nucleo-h7a3zi-q": H7A3_DELTAS,
}

for slug, deltas in BOARDS.items():
    notes = [
        "UM2408 Rev 6: ST Zio connectors "
        + ("Table 18" if slug == "nucleo-h7a3zi-q" else "Table 17")
        + ", ST morpho connectors Table 19 (2x35, off by default).",
        "Zio pins carry the Dxx/Ax signal as pn with the STM32 pin as mcu_pin; unconnected pins are listed as NC.",
        "CN11 and CN12 are 2x35 footprints; position is the connector pin number (odd pins one row, even pins the other). Solder-bridge alternatives (CN12 pins 12, 14, 28, 29, 30) are recorded as names.",
        "Table 17 and Table 18 share the pinout except H7A3ZI-Q D11=PA7 (H745/H755 D11=PB5), A6=PC1 (vs PF6) and A7=PC5 (vs PF10). PB5 is shared by D11, D22 and D70 on H745/H755 per manual footnote 5.",
        "No pad coordinates or outline: the mechanical drawing in the manual is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM2408 connector tables (shared base plus per-board differences)",
        "headers": zio(deltas) + morpho(),
        "physical": None,
        "notes": notes,
    })
