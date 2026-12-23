#!/usr/bin/env python3
"""STM32N6 Nucleo-144 board on the MB1940 PCB: Arduino and ST morpho header tables from UM3417 Rev 4.

Source: https://www.st.com/resource/en/user_manual/um3417-stm32n6-nucleo144-board-mb1940-stmicroelectronics.pdf
(September 2026), Tables 16-19 (ARDUINO Uno V3 connectors CN5 power, CN4 analog, CN14 digital
D15-D8, CN13 digital D7-D0), Table 20 (ST morpho connectors CN3, CN15) and Table 21 (ST morpho
connectors CN2, CN16). The manual covers NUCLEO-N657X0-Q only. Geometry is not available as text,
so physical stays null.

Usage: write_nucleo144_mb1940.py   (no checkout needed)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import write_curated  # noqa: E402

SOURCE = {
    "name": "UM3417 STM32N6 Nucleo-144 board (MB1940)",
    "url": "https://www.st.com/resource/en/user_manual/um3417-stm32n6-nucleo144-board-mb1940-stmicroelectronics.pdf",
    "commit": "Rev 4 (Sep-2026)",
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


def zio_pin(pos, pn, mcu):
    return pin(pos, pn, mcu)


def morpho_pin(pos, label):
    if label is None or label == "NC":
        return pin(pos, None)
    if label.startswith("NC/"):
        return pin(pos, label, label.split("/", 1)[1])
    if label.endswith("_CON"):
        return pin(pos, label, label[:-4])
    if label.startswith("P") and len(label) > 2 and label[1].isalpha() and label[2:].isdigit():
        return pin(pos, label, label)
    return pin(pos, label)


def pairs(name, rows):
    pins = []
    for i, (odd, even) in enumerate(rows):
        pins.append(morpho_pin(2 * i + 1, odd))
        pins.append(morpho_pin(2 * i + 2, even))
    return {"name": name, "pins": pins}


# ---- ARDUINO Uno V3 connectors (UM3417 Tables 16-19) ----
CN5 = [pin(1, None), pin(2, "IOREF"), pin(3, "RESET"), pin(4, "+3V3"), pin(5, "+5V"), pin(6, "GND"),
       pin(7, "GND"), pin(8, "VIN")]
CN4 = [pin(1, "A0", alt=["PF5", "PA8"]), pin(2, "A1", alt=["PC10", "PA9"]), pin(3, "A2", alt=["PF6", "PA10"]),
       pin(4, "A3", alt=["PA2", "PA12"]), pin(5, "A4", alt=["PC12", "PF3", "PC1"]),
       pin(6, "A5", alt=["PH2", "PG15", "PH9"])]
CN14 = [zio_pin(1, "D8", "PD12"), zio_pin(2, "D9", "PD7"), zio_pin(3, "D10", "PA3"), zio_pin(4, "D11", "PG2"),
        zio_pin(5, "D12", "PG1"), zio_pin(6, "D13", "PE15"), pin(7, "GND"), pin(8, "AREF"),
        zio_pin(9, "D14", "PC1"), zio_pin(10, "D15", "PH9")]
CN13 = [zio_pin(1, "D0", "PD9"), zio_pin(2, "D1", "PD8"), zio_pin(3, "D2", "PD0"), zio_pin(4, "D3", "PE9"),
        zio_pin(5, "D4", "PE0"), zio_pin(6, "D5", "PE10"), zio_pin(7, "D6", "PD5"), zio_pin(8, "D7", "PE11")]

# ---- ST morpho connectors (Tables 20-21) ----
CN3 = [("NC", "OTG1_HSDM_CON"), ("PC2", "OTG1_HSDP_CON"), ("VDDIO", "5V"), ("BOOT0", "GND"),
       ("PH0", "VDDIO4"), ("PH1", "IOREF"), ("PC4", "NRST"), ("PC5", "3V3"), ("PC0", "5V"), ("GND", "GND"),
       ("PE4", "GND"), ("PC13", "VIN"), ("PC3", "PH4"), ("PC15", "PF5"), ("PC14", "PC10"), ("VDDIO5", "PF6"),
       ("VBAT", "PA2"), ("BOOT1", "PC12"), ("PC8", "PH2")]
CN15 = [("PE12", "PE6"), ("PH9", "PE5"), ("PC1", "PD6"), ("VREFP", "5V_STLK"), ("GND", "PB2"),
        ("PE15", "NC/PB3"), ("PG1", "PB8"), ("PG2", "PB9"), ("PA3", "PB14"), ("PD7", "GND"), ("PD12", "PE7"),
        ("PE11", "PE1"), ("PD5", "PE14"), ("PE10", "PE13"), ("PE0", "PE2"), ("PE9", "AGND"), ("PD0", "PD10"),
        ("PD8", "PD11"), ("PD9", "PA1")]
CN2 = [("PF8", "NC/PB1"), ("PG7", "PF2"), ("NC", "PF1"), ("NC", "PF0"), ("NC", "PF9"), ("GND", "PH5"),
       ("PG5", "NC"), ("NC", "NC/PB13"), ("PG14", "PG4"), ("NC", "PG6"), ("NC/PG12", "GND"), ("PG3", "NC/PG9"),
       ("PC9", "PB15"), ("PC11", "PC6"), ("PH8", "PH7"), ("NC", "PH3")]
CN16 = [("GND", "PP1"), ("PP0", "PP2"), ("PO0", "PP3"), ("PO1", "PP4"), ("PO2", "PP5"), ("PO3", "PP6"),
        ("PO4", "PP7"), ("PE8", "GND"), ("NC", "PP8"), ("PD13", "PP9"), ("PA4", "PP10"), ("PD15", "PP11"),
        ("GND", "PP12"), ("PD3", "PP13"), ("PG13", "PP14"), ("PN12", "PP15")]
assert len(CN3) == 19 and len(CN15) == 19 and len(CN2) == 16 and len(CN16) == 16

for slug in ("nucleo-n657x0-q",):
    notes = [
        "UM3417 Rev 4: ARDUINO Uno V3 connectors CN5 power (Table 16), CN4 analog (Table 17), CN14 digital D15-D8 (Table 18), CN13 digital D7-D0 (Table 19); ST morpho connectors CN3, CN15 (Table 20) and CN2, CN16 (Table 21). NUCLEO-N657X0-Q only.",
        "CN3 and CN15 are 2x38 headers; CN2 and CN16 are 2x32 footprints not soldered by default. Position is the connector pin number (odd pins one row, even pins the other).",
        "Table 17: each Arduino analog pin connects to two or three MCU pins (one 3.3 V digital and one 1.8 V analog through an amplifier; A4/A5 also list the I2C1 pins PC1/PH9). Recorded as alternatives in names; I2C1 is disabled by default (SB2/SB4 OFF, SB3/SB5 ON).",
        "CN5 pin 1 has no pin name (5V_IN test); pin 3 RESET is the MCU NRST.",
        "Morpho CN3 pins 2/4 carry OTG1_HSDM_CON/OTG1_HSDP_CON (MCU pins OTG1_HSDM/OTG1_HSDP). CN15/CN2 NC/<pin> labels (PB3, PB1, PB13, PG9, PG12) are disconnected by default per Table 21 footnote 1.",
        "No pad coordinates or outline: the mechanical drawing in the manual is an image.",
    ]
    write_curated(slug, {
        "source": SOURCE,
        "method": "manual transcription of UM3417 connector tables",
        "headers": [{"name": "CN5", "pins": CN5}, {"name": "CN4", "pins": CN4}, {"name": "CN14", "pins": CN14},
                    {"name": "CN13", "pins": CN13}, pairs("CN3", CN3), pairs("CN15", CN15),
                    pairs("CN2", CN2), pairs("CN16", CN16)],
        "physical": None,
        "notes": notes,
    })
