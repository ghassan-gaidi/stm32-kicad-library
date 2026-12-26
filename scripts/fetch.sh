#!/usr/bin/env bash
# Link (preferred) or clone the pinned research sources into data/raw/.
# Idempotent: existing clones are reused; commit drift is reported, never
# rewritten, so an operator can decide whether to bump sources.json.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

RESEARCH_ROOT="${STM32_RESEARCH_RESOURCES:-$HOME/stm32-kicad-research/resources}"
mkdir -p data/raw

python3 - "$RESEARCH_ROOT" <<'PY'
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(os.getcwd())
research = Path(os.path.expanduser(sys.argv[1]))
manifest = json.loads((root / "sources.json").read_text())
raw = root / "data" / "raw"
drift = []

# Large KiCad library repos only need the STM32 symbol dirs and the footprint
# libraries referenced by the generated STM32 symbols plus Module.pretty.
SPARSE_FOOTPRINT_PATHS = [
    "Module.pretty",
    "Package_BGA.pretty",
    "Package_CSP.pretty",
    "Package_DFN_QFN.pretty",
    "Package_QFP.pretty",
    "Package_SO.pretty",
    "RF_Module.pretty",
]


def fetch_pinned(link: Path, src: dict) -> None:
    name = src["name"]
    link.mkdir(parents=True)
    subprocess.run(["git", "-C", str(link), "init", "--quiet"], check=True)
    subprocess.run(
        ["git", "-C", str(link), "remote", "add", "origin", src["url"]], check=True
    )
    sparse = name in {"kicad-symbols", "kicad-footprints"}
    cmd = ["git", "-C", str(link), "fetch", "--quiet", "--depth", "1"]
    if sparse:
        cmd.append("--filter=blob:none")
    cmd += ["origin", src["commit"]]
    if subprocess.run(cmd).returncode == 0:
        if sparse:
            paths = SPARSE_FOOTPRINT_PATHS
            if name == "kicad-symbols":
                tree = subprocess.run(
                    ["git", "-C", str(link), "ls-tree", "--name-only", "FETCH_HEAD"],
                    check=True, capture_output=True, text=True,
                ).stdout.splitlines()
                paths = [
                    entry
                    for entry in tree
                    if entry == "MCU_Module.kicad_symdir"
                    or (entry.startswith("MCU_ST_STM32") and entry.endswith(".kicad_symdir"))
                ]
            if paths:
                subprocess.run(
                    ["git", "-C", str(link), "sparse-checkout", "init", "--cone"],
                    check=True,
                )
                subprocess.run(
                    ["git", "-C", str(link), "sparse-checkout", "set", *paths],
                    check=True,
                )
        subprocess.run(
            ["git", "-C", str(link), "checkout", "--quiet", "FETCH_HEAD"], check=True
        )
        return
    shutil.rmtree(link)
    print(f"clone   {name} (full fallback)")
    subprocess.run(["git", "clone", "--quiet", src["url"], str(link)], check=True)
    subprocess.run(
        ["git", "-C", str(link), "checkout", "--quiet", src["commit"]], check=True
    )


for src in manifest["sources"]:
    name = src["name"]
    link = raw / name
    candidate = research / name

    if link.is_symlink() and not link.exists():
        print(f"unlink  {name}: stale symlink")
        link.unlink()
    elif link.exists() and not (link / ".git").exists():
        raise SystemExit(f"error: {link} exists but is not a git checkout")

    if not link.exists():
        if candidate.exists():
            link.symlink_to(candidate, target_is_directory=True)
            print(f"link    {name} -> {candidate}")
        else:
            print(f"clone   {name}")
            fetch_pinned(link, src)

    if not (link / ".git").exists():
        raise SystemExit(f"error: {link} is not a git checkout")

    actual = subprocess.run(
        ["git", "-C", str(link), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True
    ).stdout.strip()
    if actual != src["commit"]:
        drift.append((name, src["commit"], actual))
        print(f"drift   {name}: pinned {src['commit'][:12]} actual {actual[:12]}")
    else:
        print(f"ok      {name} @ {actual[:12]}")

if drift:
    print("\nwarning: source commit drift detected; provenance records the actual commit.")
    print("Bump sources.json (and SOURCES.md) to silence this.")
PY

test -d data/raw/STM32_open_pin_data/mcu
test -d data/raw/modm-devices/devices/stm32
test -d data/raw/platform-ststm32/boards
test -f data/raw/Arduino_Core_STM32/boards.txt
test -d data/raw/Kicad-STM32/Footprints
test -d data/raw/kicad-symbols/MCU_ST_STM32F1.kicad_symdir
test -d data/raw/kicad-symbols/MCU_Module.kicad_symdir
test -d data/raw/kicad-footprints/Module.pretty
echo "fetch: inputs ready under data/raw/"
