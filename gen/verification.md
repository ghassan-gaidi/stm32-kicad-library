# Verification

Checks: **12**, failed: **0**

| Check | Result | Detail |
|---|---|---|
| index board count matches files | PASS | 460 vs 460 |
| index MCU count matches files | PASS | 2282 vs 2282 |
| board coverage >= 419 | PASS | 460 |
| MCU coverage >= 2282 | PASS | 2282 |
| MCU union >= 2700 | PASS | 3114 |
| conflicts >= 3 | PASS | 220 |
| artifact set per board | PASS | 460 complete |
| schema validation | PASS | validate(jsonschema): 2282/2282 valid; validate(jsonschema): 460/460 valid |
| KiCad parenthesis balance | PASS | 460 symbols + 460 footprints |
| DXF structure | PASS | 460 files |
| physical consistency | PASS | consistent |
| batch manifest coverage | PASS | batches 1-5 covered |
