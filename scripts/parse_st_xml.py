#!/usr/bin/env python3
"""Parse STM32_open_pin_data/mcu/*.xml into canonical MCU documents.

One document per XML file (package/part-group variant). Each document carries
the full pin list, signal names, and alternate-function numbers from ST, plus
expanded part-number aliases and per-field provenance. AF numbers come from the
matching mcu/IP/GPIO-<Version>_Modes.xml file referenced by each MCU XML.
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pylib import (  # noqa: E402
    CANON_MCUS,
    RAW,
    expand_part_numbers,
    parse_int,
    pin_position,
    provenance,
    safe_filename,
    slugify,
    write_json,
)

SRC = "STM32_open_pin_data"
PROV = provenance(SRC)
GPIO_AF_RE = re.compile(r"^GPIO_AF(\d+)_(.+)$")
GPIO_PIN_RE = re.compile(r"^(P[A-K]\d+)")
_GPIO_CACHE: dict[Path, dict[str, dict[str, tuple[int, str]]]] = {}


def local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def load_gpio_modes(gpio_dir: Path, version: str | None) -> dict[str, dict[str, tuple[int, str]]]:
    """Map PA0 -> {signal name: (AF number, AF peripheral group)} for one GPIO IP version."""
    if not version:
        return {}
    path = gpio_dir / f"GPIO-{version}_Modes.xml"
    if path in _GPIO_CACHE:
        return _GPIO_CACHE[path]
    mapping: dict[str, dict[str, tuple[int, str]]] = {}
    if path.is_file():
        root = ET.parse(path).getroot()
        for node in root.iter():
            if local_tag(node.tag) != "GPIO_Pin":
                continue
            match_pin = GPIO_PIN_RE.match(node.get("Name") or "")
            if not match_pin:
                continue
            pins = mapping.setdefault(match_pin.group(1), {})
            for signal in node:
                if local_tag(signal.tag) != "PinSignal":
                    continue
                signal_name = (signal.get("Name") or "").strip()
                if not signal_name:
                    continue
                for possible in signal.iter():
                    if local_tag(possible.tag) != "PossibleValue":
                        continue
                    match_af = GPIO_AF_RE.match((possible.text or "").strip())
                    if match_af:
                        pins[signal_name] = (int(match_af.group(1)), match_af.group(2))
    _GPIO_CACHE[path] = mapping
    return mapping


def gpio_map_for(root, gpio_dir: Path) -> dict[str, dict[str, tuple[int, str]]]:
    for node in root.findall("{*}IP"):
        if node.get("Name") == "GPIO":
            return load_gpio_modes(gpio_dir, node.get("Version"))
    return {}


def text_of(node, tag, default=None):
    child = node.find(f"{{*}}{tag}")
    return child.text.strip() if child is not None and child.text else default


def parse_file(path: Path, gpio_dir: Path | None = None) -> dict:
    root = ET.parse(path).getroot()
    stem = path.stem
    gpio_map = gpio_map_for(root, gpio_dir or (path.parent / "IP"))

    flash_kb = []
    for node in root.findall("{*}Flash"):
        value = parse_int(node.text)
        if value is not None:
            flash_kb.append(value)
    ram_kb = parse_int(text_of(root, "Ram"))
    frequency = text_of(root, "Frequency")
    frequency_mhz = float(frequency) if frequency else None
    if frequency_mhz is not None and frequency_mhz.is_integer():
        frequency_mhz = int(frequency_mhz)

    pins = []
    af_by_pin: dict[str, set[tuple[str, str, int]]] = {}
    for node in root.findall("{*}Pin"):
        name = (node.get("Name") or "").strip()
        name_base = name.split("-")[0]
        match_pin = GPIO_PIN_RE.match(name)
        gpio_base = match_pin.group(1) if match_pin else name_base
        pin_gpio = gpio_map.get(gpio_base, {})
        signals = []
        for signal in node.findall("{*}Signal"):
            signal_name = (signal.get("Name") or "").strip()
            if not signal_name:
                continue
            af_value = None
            hit = pin_gpio.get(signal_name)
            if hit:
                af_value, peripheral = hit
                remainder = signal_name
                if signal_name.startswith(peripheral + "_"):
                    remainder = signal_name[len(peripheral) + 1 :]
                af_by_pin.setdefault(gpio_base, set()).add((peripheral, remainder, af_value))
            signals.append({"name": signal_name, "af": af_value})
        pins.append(
            {
                "position": pin_position(node.get("Position")),
                "name": name,
                "name_base": name_base,
                "type": node.get("Type"),
                "signals": signals,
            }
        )

    def sort_key(pin):
        pos = pin["position"]
        return (0, pos, "") if isinstance(pos, int) else (1, 0, str(pos))

    pins.sort(key=sort_key)
    flash_options = sorted({kb * 1024 for kb in flash_kb})
    af_map = {
        pin: [[peripheral, signal, af] for peripheral, signal, af in sorted(entries)]
        for pin, entries in sorted(af_by_pin.items())
    }

    return {
        "schema_version": "1.0",
        "identity": {
            "part_number": stem,
            "slug": slugify(safe_filename(stem)),
            "st_ref_name": stem,
            "family": root.get("Family"),
            "line": root.get("Line"),
            "package": root.get("Package"),
            "core": text_of(root, "Core"),
            "frequency_mhz": frequency_mhz,
            "part_aliases": expand_part_numbers(stem),
            "source": SRC,
        },
        "memory": {
            "flash_bytes": flash_options[0] if flash_options else None,
            "ram_bytes": ram_kb * 1024 if ram_kb is not None else None,
            "flash_options_bytes": flash_options,
        },
        "af": af_map,
        "pins": pins,
        "provenance": {
            "identity": PROV,
            "memory": PROV,
            "pins": PROV,
            "af": dict(PROV) if af_map else {"source": None, "commit": None, "license": None},
        },
        "licenses": {"data": ["BSD-3-Clause"]},
    }


def main(argv):
    source = Path(argv[1]) if len(argv) > 1 else RAW / SRC / "mcu"
    target = Path(argv[2]) if len(argv) > 2 else CANON_MCUS
    target.mkdir(parents=True, exist_ok=True)

    files = sorted(source.glob("*.xml"))
    if not files:
        print(f"parse_st_xml: no XML files under {source}", file=sys.stderr)
        return 1

    count = 0
    failures = 0
    for path in files:
        try:
            doc = parse_file(path)
        except ET.ParseError as exc:
            failures += 1
            print(f"parse_st_xml: {path.name}: {exc}", file=sys.stderr)
            continue
        write_json(target / f"{safe_filename(path.stem)}.json", doc)
        count += 1

    print(f"parse_st_xml: wrote {count} MCU documents to {target} ({failures} failures)")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
