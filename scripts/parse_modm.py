#!/usr/bin/env python3
"""Parse modm-io/modm-devices XML for STM32 families absent from ST pin data.

Adds canonical MCU documents for STM32C5, STM32G5 and STM32H7P4/P5 from the
MPL-2.0 modm device database (packages, pins, GPIO AF numbers, memory sizes,
core and max frequency). Existing ST open_pin_data documents always win: a
modm document is emitted only when its ST-style reference has no ST document.
"""
from __future__ import annotations

import collections
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pylib import (  # noqa: E402
    CANON_MCUS,
    NORMALIZED,
    RAW,
    expand_part_numbers,
    parse_int,
    pin_position,
    provenance,
    safe_filename,
    slugify,
    write_json,
)

SRC = "modm-devices"
PROV = provenance(SRC)
TARGET_FAMILIES = {"c5", "g5"}
TARGET_H7_NAMES = {"P4", "P5"}
FILTER_MAP = (
    ("device-pin", "pin"),
    ("device-package", "package"),
    ("device-variant", "variant"),
    ("device-size", "size"),
    ("device-name", "name"),
)
CORE_NAMES = {
    "cortex-m0": "ARM Cortex-M0",
    "cortex-m0+": "ARM Cortex-M0+",
    "cortex-m3": "ARM Cortex-M3",
    "cortex-m4": "ARM Cortex-M4",
    "cortex-m7": "ARM Cortex-M7",
    "cortex-m33": "ARM Cortex-M33",
}


def local_tag(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def normalize_package(name: str) -> str:
    return re.sub(r"\s+\+", "+", name.strip())


def make_device_pattern(device, fields: list[str]) -> re.Pattern:
    attrs = device.attrib
    pattern = "^"
    for field in fields:
        if field in ("platform", "family"):
            pattern += re.escape(attrs[field].lower())
        else:
            options = sorted(attrs.get(field, "").lower().split("|"), key=len, reverse=True)
            pattern += f"(?P<{field}>{'|'.join(re.escape(option) for option in options)})"
    return re.compile(pattern + "$")


def make_ref(fields: list[str], dev: dict, attrs: dict) -> str:
    out = ""
    for field in fields:
        if field == "platform":
            out += attrs["platform"].upper()
        elif field == "family":
            out += attrs["family"].upper()
        elif field == "temperature":
            out += "x"
        elif field == "variant":
            out += dev.get("variant", "").upper()
        else:
            out += dev.get(field, "").upper()
    return out


def matches(el, dev: dict) -> bool:
    for attr, key in FILTER_MAP:
        allowed = el.get(attr)
        if allowed is not None and dev.get(key, "") not in allowed.split("|"):
            return False
    return True


def is_target(attrs: dict) -> bool:
    family = (attrs.get("family") or "").lower()
    if family in TARGET_FAMILIES:
        return True
    names = {token.upper() for token in (attrs.get("name") or "").split("|")}
    return family == "h7" and bool(names) and names <= TARGET_H7_NAMES


def find_driver(device, name: str):
    for node in device.findall("driver"):
        if node.get("name") == name:
            return node
    return None


def core_name(core) -> str | None:
    raw = (core.get("type") or "").strip().lower() if core is not None else ""
    if not raw:
        return None
    return CORE_NAMES.get(raw, raw)


def max_frequency_mhz(rcc) -> int | float | None:
    if rcc is None:
        return None
    values = []
    for node in rcc.findall("max-frequency"):
        value = parse_int(node.get("value"))
        if value:
            values.append(value)
    if not values:
        return None
    hz = max(values)
    return hz // 1_000_000 if hz % 1_000_000 == 0 else hz / 1_000_000


def line_name(core, family: str, dev: dict, attrs: dict) -> str:
    if core is not None:
        for node in core.findall("attribute-cmsis-define"):
            if (node.get("device-name") or "").upper() == dev.get("name", "").upper():
                value = (node.get("value") or "").strip()
                cleaned = re.sub(r"xx$", "", value, flags=re.IGNORECASE)
                if cleaned:
                    return cleaned
    return f"STM32{family.upper()}{dev.get('name', '').upper()}"


def memory_totals(core, dev: dict) -> tuple[int | None, int | None]:
    flash = 0
    ram = 0
    if core is not None:
        for block in core.findall("memory"):
            if block.get("alias") is not None:
                continue
            if not matches(block, dev):
                continue
            size = parse_int(block.get("size"), 0) or 0
            access = block.get("access") or ""
            name = block.get("name") or ""
            if name.startswith("flash") and "w" not in access:
                flash += size
            if "w" in access:
                ram += size
    return flash or None, ram or None


def build_pins(package, gpio_elements: list, dev: dict):
    signals_by_pin: dict[tuple[str, str], dict[str, int | None]] = {}
    triples_by_pin: dict[str, set[tuple[str, str, int]]] = {}
    for gpio in gpio_elements:
        key = ((gpio.get("port") or "").lower(), gpio.get("pin") or "")
        target = signals_by_pin.setdefault(key, {})
        for signal in gpio:
            if local_tag(signal.tag) != "signal":
                continue
            driver = (signal.get("driver") or "").strip().upper()
            instance = (signal.get("instance") or "").strip().upper()
            name = (signal.get("name") or "").strip().upper()
            peripheral = f"{driver}{instance}"
            full_name = f"{peripheral}_{name}" if name else peripheral
            af_raw = signal.get("af")
            af = int(af_raw) if af_raw is not None else None
            if full_name in target and target[full_name] != af:
                raise ValueError(f"conflicting AF for {key} {full_name}: {target[full_name]} vs {af}")
            target[full_name] = af
            if af is not None:
                pin_base = f"P{key[0].upper()}{key[1]}"
                triples_by_pin.setdefault(pin_base, set()).add((peripheral, name, af))

    pins = []
    for entry in package.findall("pin"):
        name = (entry.get("name") or "").strip()
        match_pin = re.match(r"^(P[A-K]\d+)", name)
        pin_signals = []
        if match_pin:
            base = match_pin.group(1)
            key = (base[1].lower(), base[2:])
            for signal_name, af in signals_by_pin.get(key, {}).items():
                pin_signals.append({"name": signal_name, "af": af})
            pin_signals.append({"name": "GPIO", "af": None})
        raw_type = (entry.get("type") or "").strip()
        if not raw_type:
            pin_type = "I/O"
        elif raw_type.lower() == "power":
            pin_type = "Power"
        elif raw_type.lower() == "reset":
            pin_type = "Reset"
        elif raw_type.lower() == "boot":
            pin_type = "Boot"
        else:
            pin_type = raw_type[:1].upper() + raw_type[1:]
        pins.append(
            {
                "position": pin_position(entry.get("position")),
                "name": name,
                "name_base": name.split("-")[0],
                "type": pin_type,
                "signals": pin_signals,
            }
        )

    def sort_key(pin):
        pos = pin["position"]
        return (0, pos, "") if isinstance(pos, int) else (1, 0, str(pos))

    pins.sort(key=sort_key)
    af_map = {
        pin: [[peripheral, signal, af] for peripheral, signal, af in sorted(triples)]
        for pin, triples in sorted(triples_by_pin.items())
    }
    return pins, af_map


def parse_file(path: Path):
    root = ET.parse(path).getroot()
    device = root.find("device")
    if device is None:
        return [], []
    attrs = device.attrib
    valid_names = [
        (node.text or "").strip().upper()
        for node in device.findall("valid-device")
        if (node.text or "").strip()
    ]
    if not is_target(attrs):
        return [], valid_names

    schema = device.findtext("naming-schema") or ""
    fields = re.findall(r"\{(\w+)\}", schema)
    pattern = make_device_pattern(device, fields)
    groups: dict[str, list[dict]] = collections.defaultdict(list)
    for raw in device.findall("valid-device"):
        text = (raw.text or "").strip().lower()
        if not text:
            continue
        match = pattern.match(text)
        if not match:
            raise ValueError(f"unmatched valid-device {text!r} in {path.name}")
        dev = match.groupdict()
        groups[make_ref(fields, dev, attrs)].append(dev)

    core = find_driver(device, "core")
    gpio = find_driver(device, "gpio")
    rcc = find_driver(device, "rcc")
    if gpio is None:
        raise ValueError(f"{path.name}: missing gpio driver")
    packages = gpio.findall("package")
    gpio_elements = gpio.findall("gpio")
    family = f"STM32{attrs['family'].upper()}"
    doc_core = core_name(core)
    doc_freq = max_frequency_mhz(rcc)

    docs = []
    for ref, devices in sorted(groups.items()):
        invariant = sorted(
            {tuple(sorted((k, v) for k, v in dev.items() if k != "temperature")) for dev in devices}
        )
        if len(invariant) != 1:
            raise ValueError(f"{path.name}: ref {ref} has mixed device variants")
        dev = devices[0]
        matched_packages = [pkg for pkg in packages if matches(pkg, dev)]
        if len(matched_packages) != 1:
            raise ValueError(
                f"{path.name}: ref {ref} resolved {len(matched_packages)} packages: "
                f"{[pkg.get('name') for pkg in matched_packages]}"
            )
        package = matched_packages[0]
        matched_gpio = [g for g in gpio_elements if matches(g, dev)]
        pins, af_map = build_pins(package, matched_gpio, dev)
        flash, ram = memory_totals(core, dev)
        if not flash:
            raise ValueError(f"{path.name}: ref {ref} has no flash memory entry")
        docs.append(
            {
                "schema_version": "1.0",
                "identity": {
                    "part_number": ref,
                    "slug": slugify(safe_filename(ref)),
                    "st_ref_name": ref,
                    "family": family,
                    "line": line_name(core, attrs["family"], dev, attrs),
                    "package": normalize_package(package.get("name") or ""),
                    "core": doc_core,
                    "frequency_mhz": doc_freq,
                    "part_aliases": expand_part_numbers(ref),
                    "source": SRC,
                },
                "memory": {
                    "flash_bytes": flash,
                    "ram_bytes": ram,
                    "flash_options_bytes": [flash] if flash else [],
                },
                "af": af_map,
                "pins": pins,
                "provenance": {
                    "identity": dict(PROV),
                    "memory": dict(PROV),
                    "pins": dict(PROV),
                    "af": dict(PROV) if af_map else {"source": None, "commit": None, "license": None},
                },
                "licenses": {"data": ["MPL-2.0"]},
            }
        )
    return docs, valid_names


def main(argv):
    source = Path(argv[1]) if len(argv) > 1 else RAW / SRC / "devices" / "stm32"
    target = Path(argv[2]) if len(argv) > 2 else CANON_MCUS
    target.mkdir(parents=True, exist_ok=True)

    files = sorted(source.glob("*.xml"))
    if not files:
        print(f"parse_modm: no XML files under {source}", file=sys.stderr)
        return 1

    existing = {path.stem for path in target.glob("*.json")}
    written = 0
    skipped = 0
    by_family: collections.Counter[str] = collections.Counter()
    all_valid: set[str] = set()
    for path in files:
        docs, valid_names = parse_file(path)
        all_valid.update(valid_names)
        for doc in docs:
            stem = safe_filename(doc["identity"]["part_number"])
            if stem in existing:
                skipped += 1
                continue
            write_json(target / f"{stem}.json", doc)
            existing.add(stem)
            written += 1
            by_family[doc["identity"]["family"]] += 1

    write_json(
        NORMALIZED / "modm.json",
        {
            "source": SRC,
            "commit": PROV["commit"],
            "license": PROV["license"],
            "valid_devices": sorted(all_valid),
        },
    )
    print(
        f"parse_modm: wrote {written} MCU documents "
        f"({', '.join(f'{k}={v}' for k, v in sorted(by_family.items()))}), "
        f"{skipped} skipped as ST-covered, {len(all_valid)} valid devices"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
