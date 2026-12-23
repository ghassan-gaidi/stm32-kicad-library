# Verification

Checks: **17**, failed: **0**

| Check | Result | Detail |
|---|---|---|
| index board count matches files | PASS | 460 vs 460 |
| index MCU count matches files | PASS | 2282 vs 2282 |
| board coverage >= 419 | PASS | 460 |
| MCU coverage >= 2282 | PASS | 2282 |
| MCU union >= 2700 | PASS | 3114 |
| conflicts >= 3 | PASS | 220 |
| schema validation | PASS | validate(jsonschema): 2282/2282 valid; validate(jsonschema): 460/460 valid |
| MCU symbol coverage | PASS | 2940 concrete symbols in 28 libraries (545 shared parents, 3485 entries) |
| MCU pin numbers unique | PASS | 3485 symbol entries checked |
| board symbol coverage | PASS | 243 board symbols (217 zero-pin boards omitted) |
| measured footprints | PASS | 31 footprints, 3576 pads matching symbol pins, 24 Edge.Cuts outlines (7 pads-only) |
| unmatched footprints reported | PASS | 276 symbols left blank and listed in gen/unmatched_footprints.csv |
| no placeholder artifacts | PASS | 29 symbol libs + 31 footprints clean |
| kicad-cli available | PASS | 10.0.9 |
| kicad-cli symbol libraries parse | PASS | 29 libraries upgraded by kicad-cli 10.0.9 |
| kicad-cli footprints parse | PASS | 31 upgraded vs 31 generated |
| kicad-cli SVG export | PASS | 1 SVG(s) |
