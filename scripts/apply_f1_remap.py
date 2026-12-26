#!/usr/bin/env python3
"""Apply curated STM32F1 AFIO remap metadata to canonical MCU documents.

The curated dataset is transcribed from ST RM0008 Rev 21 (AFIO_MAPR and
AFIO_MAPR2). Every canonical STM32F1 document gets the full register field map
so pinout reports and downstream tools can distinguish default functions from
remapped functions instead of treating all F1 alternate names as AF numbers.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pylib import CANON_MCUS, CURATED, ROOT, load_json, write_json  # noqa: E402

CURATED_PATH = CURATED / "stm32f1_afio_remap.json"


def load_source() -> dict:
    manifest = load_json(ROOT / "sources.json")
    for entry in manifest.get("sources", []) + manifest.get("vendor_sources", []):
        if entry.get("name") == "RM0008":
            return {
                "source": entry["name"],
                "commit": entry["commit"],
                "license": entry["license"],
            }
    data = load_json(CURATED_PATH)
    source = data["source"]
    return {"source": source["name"], "commit": source["commit"], "license": source["license"]}


def apply(doc: dict, remap: dict, stamp: dict) -> bool:
    if doc["identity"].get("family") != "STM32F1":
        return False
    doc["afio_remap"] = {
        "source": remap["source"],
        "registers": remap["registers"],
        "fields": remap["fields"],
    }
    doc["provenance"]["afio_remap"] = dict(stamp)
    tag = f"{stamp['license']} (RM0008)"
    licenses = doc.setdefault("licenses", {}).setdefault("data", [])
    if tag not in licenses:
        licenses.append(tag)
    return True


def main(argv: list[str]) -> int:
    remap_path = Path(argv[1]) if len(argv) > 1 else CURATED_PATH
    target = Path(argv[2]) if len(argv) > 2 else CANON_MCUS
    remap = load_json(remap_path)
    stamp = load_source()
    files = sorted(target.glob("*.json"))
    if not files:
        print(f"apply_f1_remap: no canonical MCU documents under {target}", file=sys.stderr)
        return 1
    count = 0
    for path in files:
        doc = load_json(path)
        if apply(doc, remap, stamp):
            write_json(path, doc)
            count += 1
    print(
        f"apply_f1_remap: added RM0008 AFIO remap metadata "
        f"({len(remap['fields'])} fields) to {count} STM32F1 documents"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
