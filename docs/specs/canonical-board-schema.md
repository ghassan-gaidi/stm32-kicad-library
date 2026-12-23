# Spec: Canonical Board/Card Schema

Annotated YAML (see report/04-schema-and-architecture.md for full example). Key sections: identity, mcu, headers (connectors with pin order + geometry + per-ecosystem names + AFs), onboard (LEDs/buttons/crystals/debugger), physical (outline/mounting holes, null if unknown), provenance (per-field source+commit), licenses (per-field).

Source precedence: ST open_pin_data (pins/signals) > embassy (AF numbers) > Arduino core (Arduino pin names for third-party) > platformio (board metadata) > KiCad (physical dims) > manual.

Missing fields: null + provenance {source: null}. Conflicts logged in analysis/conflicts.csv.