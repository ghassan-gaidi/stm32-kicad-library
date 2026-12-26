#!/usr/bin/env bash
# Single entry point: fetch -> normalize -> validate -> generate -> report.
# Deterministic and idempotent: every run rebuilds canonical data from pinned
# sources with no hidden state. Pass a stage name to run only that stage.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

STAGE="${1:-all}"
case "$STAGE" in
  all|fetch|normalize|validate|generate|report|verify) ;;
  *) echo "usage: $0 [all|fetch|normalize|validate|generate|report|verify]" >&2; exit 2 ;;
esac

PY=python3

fetch_sources() {
  bash scripts/fetch.sh
}

normalize_sources() {
  mkdir -p data/normalized data/canonical/boards data/canonical/mcus
  rm -f data/normalized/*.json
  rm -f data/canonical/boards/*.json data/canonical/mcus/*.json

  "$PY" scripts/parse_st_xml.py
  "$PY" scripts/parse_modm.py
  "$PY" scripts/parse_st_ioc.py
  "$PY" scripts/parse_platformio.py
  "$PY" scripts/parse_arduino.py
  "$PY" scripts/parse_kicad.py
  "$PY" scripts/merge.py
  "$PY" scripts/apply_f1_remap.py
}

validate_output() {
  "$PY" schema/validate.py schema/mcu.schema.json data/canonical/mcus --quiet
  "$PY" schema/validate.py schema/board.schema.json data/canonical/boards --quiet
}

generate_output() {
  rm -rf gen/pinout gen/kicad gen/footprint_mapping.csv gen/unmatched_footprints.csv kicad
  mkdir -p gen/pinout kicad/symbols kicad/footprints
  "$PY" scripts/generate_pinout.py
  "$PY" scripts/generate_kicad_mcu.py
  "$PY" scripts/generate_kicad_sym.py
  "$PY" scripts/generate_kicad_mod.py
}

write_report() {
  "$PY" scripts/report.py
  "$PY" scripts/verify_outputs.py
}

if [ "$STAGE" = "all" ] || [ "$STAGE" = "fetch" ]; then fetch_sources; fi
if [ "$STAGE" = "all" ] || [ "$STAGE" = "normalize" ]; then normalize_sources; fi
if [ "$STAGE" = "all" ] || [ "$STAGE" = "validate" ]; then validate_output; fi
if [ "$STAGE" = "all" ] || [ "$STAGE" = "generate" ]; then generate_output; fi
if [ "$STAGE" = "all" ] || [ "$STAGE" = "report" ]; then write_report; fi
if [ "$STAGE" = "verify" ]; then "$PY" scripts/verify_outputs.py; fi

echo "rebuild: $STAGE complete"
