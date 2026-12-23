"""Shared helpers for the STM32 KiCad library pipeline.

Constants, pinned-source metadata, slugging, part-number expansion, and
deterministic JSON output. Standard library only.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
NORMALIZED = ROOT / "data" / "normalized"
CANONICAL = ROOT / "data" / "canonical"
CURATED = ROOT / "data" / "curated"
CANON_BOARDS = CANONICAL / "boards"
CANON_MCUS = CANONICAL / "mcus"
GEN = ROOT / "gen"
KICAD = ROOT / "kicad"
KICAD_SYMBOLS = KICAD / "symbols"
KICAD_FOOTPRINTS = KICAD / "footprints" / "STM32_Boards.pretty"

_SCHEMA_VERSION = "1.0"


def load_sources() -> dict:
    return json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))


def source_entry(name: str) -> dict:
    for src in load_sources()["sources"]:
        if src["name"] == name:
            return src
    raise KeyError(f"unknown source: {name}")


def source_commit(name: str) -> str:
    """Actual checked-out commit when available, else the pinned commit."""
    path = RAW / name
    try:
        result = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()
    except Exception:
        return source_entry(name)["commit"]


def source_license(name: str):
    return source_entry(name)["license"]


def provenance(name: str, commit: str | None = None) -> dict:
    return {
        "source": name,
        "commit": commit or source_commit(name),
        "license": source_license(name),
    }


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=False)
    path.write_text(text + "\n", encoding="utf-8")


def load_json(path: Path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "unnamed"


def safe_filename(value: str) -> str:
    """Keep ST part names readable while removing path separators only."""
    return value.replace("/", "_").replace("\\", "_").strip()


def expand_part_numbers(stem: str) -> list[str]:
    """Expand ST package placeholders like STM32F103C(8-B)Tx.

    Returns the base part numbers (trailing package letter removed) so that
    STM32F103C(8-B)Tx -> [STM32F103C8, STM32F103CB].
    """
    match = re.match(r"^(.*?)\(([^)]*)\)(.*)$", stem)
    if not match:
        candidates = [stem]
    else:
        pre, inside, post = match.groups()
        # ST writes variant lists, not numeric ranges: (4-6) means parts 4 and 6,
        # (8-B) means 8 and B, and (C-D-E) means C, D and E.
        options = [token for token in inside.split("-") if token]
        candidates = [pre + option + post for option in options] if options else [pre + post]

    result = []
    for candidate in candidates:
        result.append(re.sub(r"[TUPY]x$", "", candidate).upper())
    return sorted(set(result))


def normalize_part_number(part: str) -> str:
    part = part.strip().upper()
    part = re.sub(r"[TUPY]x$", "", part)
    return part


def parse_int(value, default=None):
    if value is None:
        return default
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def first_int(value, default=None):
    if value is None:
        return default
    match = re.search(r"\d+", str(value))
    return int(match.group(0)) if match else default


def pin_position(value):
    """KiCad/ST positions are ints for QFP/QFN and strings for BGA."""
    if isinstance(value, int):
        return value
    text = str(value).strip()
    return int(text) if text.isdigit() else text
