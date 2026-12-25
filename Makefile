.PHONY: rebuild fetch normalize validate generate report verify package test clean

rebuild:
	bash scripts/rebuild.sh

fetch:
	bash scripts/rebuild.sh fetch

normalize:
	bash scripts/rebuild.sh normalize

validate:
	bash scripts/rebuild.sh validate

generate:
	bash scripts/rebuild.sh generate

report:
	bash scripts/rebuild.sh report

verify:
	bash scripts/rebuild.sh verify

package:
	python3 scripts/package_release.py

test:
	python3 -m unittest discover -s tests -v

clean:
	rm -f data/normalized/*.json
	rm -f data/canonical/boards/*.json data/canonical/mcus/*.json
	rm -rf gen/pinout gen/kicad gen/footprint_mapping.csv gen/unmatched_footprints.csv kicad
