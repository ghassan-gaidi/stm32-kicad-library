# Verification

Checks: **17**, failed: **0**

| Check | Result | Detail |
|---|---|---|
| index board count matches files | PASS | 460 vs 460 |
| index MCU count matches files | PASS | 2625 vs 2625 |
| board coverage >= 419 | PASS | 460 |
| MCU coverage >= 2282 | PASS | 2625 |
| MCU union >= 2700 | PASS | 9761 |
| conflicts >= 3 | PASS | 202 |
| schema validation | PASS | validate(jsonschema): 2625/2625 valid; validate(jsonschema): 460/460 valid |
| MCU symbol coverage | PASS | 3283 concrete symbols in 30 libraries (545 shared parents, 3828 entries) |
| MCU pin numbers unique | PASS | 3828 symbol entries checked |
| board symbol coverage | PASS | 243 board symbols (217 zero-pin boards omitted) |
| measured footprints | PASS | 31 footprints, 3576 pads matching symbol pins, 24 Edge.Cuts outlines (7 pads-only) |
| unmatched footprints reported | PASS | 405 symbols left blank and listed in gen/unmatched_footprints.csv |
| no placeholder artifacts | PASS | 31 symbol libs + 31 footprints clean |
| kicad-cli available | PASS | 10.0.9 |
| kicad-cli symbol libraries parse | PASS | 31 libraries upgraded by kicad-cli 10.0.9 |
| kicad-cli footprints parse | PASS | 31 upgraded vs 31 generated |
| kicad-cli SVG export | PASS | 1 SVG(s) |
