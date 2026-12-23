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
import subprocess
import sys
from pathlib import Path

root = Path(os.getcwd())
research = Path(os.path.expanduser(sys.argv[1]))
manifest = json.loads((root / "sources.json").read_text())
raw = root / "data" / "raw"
drift = []

for src in manifest["sources"]:
    name = src["name"]
    link = raw / name
    candidate = research / name

    if not link.exists():
        if candidate.exists():
            link.symlink_to(candidate, target_is_directory=True)
            print(f"link    {name} -> {candidate}")
        else:
            print(f"clone   {name}")
            subprocess.run(["git", "clone", "--quiet", src["url"], str(link)], check=True)
            subprocess.run(["git", "-C", str(link), "checkout", "--quiet", src["commit"]], check=True)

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
test -d data/raw/stm32-data-generated/data/chips
test -d data/raw/platform-ststm32/boards
echo "fetch: inputs ready under data/raw/"
