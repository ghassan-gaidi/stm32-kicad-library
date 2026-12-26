"""Shared helpers for KiCad 10 S-expression symbol/footprint generation."""
from __future__ import annotations

import re

SYMBOL_VERSION = "20251024"
FOOTPRINT_VERSION = "20260206"
SPACING = 2.54
PIN_LENGTH = 2.54

TYPE_MAP = {
    "I/O": "bidirectional",
    "MonoIO": "bidirectional",
    "Power": "power_in",
    "Reset": "input",
    "Boot": "input",
    "NC": "no_connect",
}


def esc(value) -> str:
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", " ")
        .replace("\r", " ")
    )


def fmt_num(value) -> str:
    v = round(float(value), 3)
    if abs(v) < 0.0005:
        return "0"
    return f"{v:.3f}".rstrip("0").rstrip(".")


def natural_key(text):
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", str(text))]


def concrete_variants(ref_name: str) -> list[tuple[str, int]]:
    """Expand e.g. STM32F103C(8-B)Tx -> [(STM32F103C8Tx, 0), (STM32F103CBTx, 1)]."""
    match = re.match(r"^(.*?)\(([^)]*)\)(.*)$", ref_name)
    if not match:
        return [(ref_name, 0)]
    pre, inside, post = match.groups()
    tokens = [token for token in inside.split("-") if token]
    return [(pre + token + post, index) for index, token in enumerate(tokens)]


def parent_symbol_name(ref_name: str) -> str | None:
    match = re.match(r"^(.*?)\(([^)]*)\)(.*)$", ref_name)
    if not match:
        return None
    pre, inside, post = match.groups()
    return f"{pre}_{inside}_{post}"


def clean_pin_name(pin: dict) -> str:
    base = (pin.get("name_base") or "").strip()
    if re.match(r"^[A-Za-z0-9_+\-]+$", base):
        return base
    name = str(pin.get("name", "")).strip()
    name = re.sub(r"\s*\[[^\]]*\]\s*$", "", name).strip()
    if "(" in name:
        head, inner = name.split("(", 1)
        head = head.strip()
        inner = inner.rstrip(")").strip()
        if re.match(r"^[A-Z]{1,3}\d+$", head):
            return head
        if re.match(r"^[A-Z][A-Z0-9_+\-]*$", head):
            if inner.upper() == head.upper() or inner.lower().startswith("exposed"):
                return head
        return re.sub(r"\s+", "", name)
    if "-" in name:
        head = name.split("-", 1)[0]
        if re.match(r"^[A-Z]{1,3}\d+$", head):
            return head
    return re.split(r"[\s/]", name)[0]


def electrical_type(types: list[str]) -> str:
    mapped = [TYPE_MAP.get(t) for t in types if t]
    if "bidirectional" in mapped:
        return "bidirectional"
    if "power_in" in mapped:
        return "power_in"
    if "input" in mapped:
        return "input"
    if "power_out" in mapped:
        return "power_out"
    return "no_connect"


def mcu_pins(doc: dict) -> list[dict]:
    """Collapse ST positions that carry several alternate pin names into one pin."""
    groups: dict[str, list[dict]] = {}
    for pin in doc["pins"]:
        groups.setdefault(str(pin["position"]), []).append(pin)

    result = []
    for position, entries in groups.items():
        cleaned = []
        for entry in entries:
            name = clean_pin_name(entry)
            if name not in cleaned:
                cleaned.append(name)
        non_nc = [name for name in cleaned if name.upper() != "NC"]
        display_names = non_nc or ["NC"]
        relevant = [
            entry
            for entry in entries
            if not (clean_pin_name(entry).upper() == "NC" and non_nc)
        ]
        etype = electrical_type([entry.get("type") or "" for entry in relevant])
        alternates = set()
        if len(display_names) > 1:
            for entry in relevant:
                cname = clean_pin_name(entry)
                for signal in entry.get("signals", []):
                    sname = signal.get("name", "")
                    if sname and sname not in ("GPIO", cname):
                        alternates.add(f"{sname} ({cname})")
            alternates.update(display_names)
        else:
            cname = display_names[0]
            for entry in relevant:
                for signal in entry.get("signals", []):
                    sname = signal.get("name", "")
                    if sname and sname not in ("GPIO", cname):
                        alternates.add(sname)
        result.append(
            {
                "number": position,
                "name": "/".join(display_names),
                "type": etype,
                "alternates": sorted(alternates),
            }
        )
    result.sort(key=lambda pin: natural_key(pin["number"]))
    return result


def layout_pins(pins: list[dict]) -> dict:
    power = [pin for pin in pins if pin["type"] in ("power_in", "power_out")]
    signal = [pin for pin in pins if pin["type"] not in ("power_in", "power_out")]
    top = [pin for pin in power if not any(tag in pin["name"].upper() for tag in ("VSS", "GND"))]
    bottom = [pin for pin in power if any(tag in pin["name"].upper() for tag in ("VSS", "GND"))]
    for group in (top, bottom, signal):
        group.sort(key=lambda pin: (natural_key(pin["name"]), natural_key(pin["number"])))
    half_index = (len(signal) + 1) // 2
    left = signal[:half_index]
    right = signal[half_index:]

    rows = max(len(left), len(right), 1)
    max_row = max(len(top), len(bottom))
    max_left = max((len(pin["name"]) for pin in left), default=0)
    max_right = max((len(pin["name"]) for pin in right), default=0)
    half_h = max((rows - 1) * SPACING / 2 + 5.08, 10.16)
    half_w = max(
        (max_row - 1) * SPACING / 2 + 5.08 if max_row else 0,
        (max_left + max_right) * 0.85 / 2 + 5.08,
        10.16,
    )

    placements = []
    for index, pin in enumerate(left):
        y = (len(left) - 1) * SPACING / 2 - index * SPACING
        placements.append((pin, -(half_w + PIN_LENGTH), y, 0))
    for index, pin in enumerate(right):
        y = (len(right) - 1) * SPACING / 2 - index * SPACING
        placements.append((pin, half_w + PIN_LENGTH, y, 180))
    for index, pin in enumerate(top):
        x = (index - (len(top) - 1) / 2) * SPACING if top else 0
        placements.append((pin, x, half_h + PIN_LENGTH, 270))
    for index, pin in enumerate(bottom):
        x = (index - (len(bottom) - 1) / 2) * SPACING if bottom else 0
        placements.append((pin, x, -(half_h + PIN_LENGTH), 90))
    return {"half_w": half_w, "half_h": half_h, "placements": placements}


def property_block(name: str, value: str, x, y, *, justify: str | None = None, hidden: bool = False) -> list[str]:
    lines = [
        f'\t\t(property "{esc(name)}" "{esc(value)}"',
        f"\t\t\t(at {fmt_num(x)} {fmt_num(y)} 0)",
        "\t\t\t(show_name no)",
        "\t\t\t(do_not_autoplace no)",
    ]
    if hidden:
        lines.append("\t\t\t(hide yes)")
    lines += [
        "\t\t\t(effects",
        "\t\t\t\t(font",
        "\t\t\t\t\t(size 1.27 1.27)",
        "\t\t\t\t)",
    ]
    if justify:
        lines.append(f"\t\t\t\t(justify {justify})")
    lines += ["\t\t\t)", "\t\t)"]
    return lines


def symbol_properties(
    value: str,
    footprint: str,
    datasheet: str,
    description: str,
    keywords: str,
    layout: dict,
    fp_filters: str = "",
    manufacturer: str = "",
    mpn: str = "",
) -> list[str]:
    half_w = layout["half_w"]
    half_h = layout["half_h"]
    top_y = half_h + 5.08
    lines = []
    lines += property_block("Reference", "U", -half_w, top_y, justify="left")
    lines += property_block("Value", value, half_w, top_y, justify="right")
    lines += property_block("Footprint", footprint, -half_w, -(half_h + 5.08), justify="right", hidden=True)
    lines += property_block("Datasheet", datasheet, 0, 0, hidden=True)
    lines += property_block("Description", description, 0, 0, hidden=True)
    lines += property_block("ki_keywords", keywords, 0, 0, hidden=True)
    if fp_filters:
        lines += property_block("ki_fp_filters", fp_filters, 0, 0, hidden=True)
    if manufacturer:
        lines += property_block("Manufacturer", manufacturer, 0, 0, hidden=True)
    if mpn:
        lines += property_block("MPN", mpn, 0, 0, hidden=True)
    return lines


def pin_block(pin: dict, x, y, angle) -> list[str]:
    lines = [
        f"\t\t\t(pin {pin['type']} line",
        f"\t\t\t\t(at {fmt_num(x)} {fmt_num(y)} {angle})",
        f"\t\t\t\t(length {PIN_LENGTH})",
        f'\t\t\t\t(name "{esc(pin["name"])}"',
        "\t\t\t\t\t(effects",
        "\t\t\t\t\t\t(font",
        "\t\t\t\t\t\t\t(size 1.27 1.27)",
        "\t\t\t\t\t\t)",
        "\t\t\t\t\t)",
        "\t\t\t\t)",
        f'\t\t\t\t(number "{esc(pin["number"])}"',
        "\t\t\t\t\t(effects",
        "\t\t\t\t\t\t(font",
        "\t\t\t\t\t\t\t(size 1.27 1.27)",
        "\t\t\t\t\t\t)",
        "\t\t\t\t\t)",
        "\t\t\t\t)",
    ]
    alt_type = pin["type"] if pin["type"] != "no_connect" else "no_connect"
    for alternate in pin.get("alternates", []):
        lines.append(f'\t\t\t\t(alternate "{esc(alternate)}" {alt_type} line)')
    lines.append("\t\t\t)")
    return lines


def symbol_library(lib_name: str, blocks: list[str]) -> str:
    lines = [
        "(kicad_symbol_lib",
        f"\t(version {SYMBOL_VERSION})",
        '\t(generator "stm32_kicad")',
        '\t(generator_version "1.0")',
    ]
    for block in blocks:
        lines.extend(block.rstrip("\n").split("\n"))
    lines.append(")")
    return "\n".join(lines) + "\n"


def base_symbol(
    key: str,
    value: str,
    pins: list[dict],
    footprint: str,
    datasheet: str,
    description: str,
    keywords: str,
    fp_filters: str = "",
    manufacturer: str = "",
    mpn: str = "",
) -> tuple[str, dict]:
    layout = layout_pins(pins)
    half_w = layout["half_w"]
    half_h = layout["half_h"]
    lines = [
        f'\t(symbol "{esc(key)}"',
        "\t\t(exclude_from_sim no)",
        "\t\t(in_bom yes)",
        "\t\t(on_board yes)",
        "\t\t(in_pos_files yes)",
        "\t\t(duplicate_pin_numbers_are_jumpers no)",
    ]
    lines += symbol_properties(
        value, footprint, datasheet, description, keywords, layout,
        fp_filters, manufacturer, mpn,
    )
    lines += [
        f'\t\t(symbol "{esc(key)}_0_1"',
        "\t\t\t(rectangle",
        f"\t\t\t\t(start {fmt_num(-half_w)} {fmt_num(-half_h)})",
        f"\t\t\t\t(end {fmt_num(half_w)} {fmt_num(half_h)})",
        "\t\t\t\t(stroke",
        "\t\t\t\t\t(width 0.254)",
        "\t\t\t\t\t(type default)",
        "\t\t\t\t)",
        "\t\t\t\t(fill",
        "\t\t\t\t\t(type background)",
        "\t\t\t\t)",
        "\t\t\t)",
        "\t\t)",
        f'\t\t(symbol "{esc(key)}_1_1"',
    ]
    for pin, x, y, angle in layout["placements"]:
        lines += pin_block(pin, x, y, angle)
    lines += [
        "\t\t)",
        "\t\t(embedded_fonts no)",
        "\t)",
    ]
    return "\n".join(lines), layout


def derived_symbol(
    key: str,
    parent: str,
    footprint: str,
    datasheet: str,
    description: str,
    keywords: str,
    layout: dict,
    fp_filters: str = "",
    manufacturer: str = "",
    mpn: str = "",
) -> str:
    lines = [
        f'\t(symbol "{esc(key)}"',
        f'\t\t(extends "{esc(parent)}")',
    ]
    lines += symbol_properties(
        key, footprint, datasheet, description, keywords, layout,
        fp_filters, manufacturer, mpn,
    )
    lines += ["\t\t(embedded_fonts no)", "\t)"]
    return "\n".join(lines)
