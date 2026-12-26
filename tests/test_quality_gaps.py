from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import apply_f1_remap  # noqa: E402
import generate_kicad_mcu as mcu_gen  # noqa: E402
import generate_kicad_mod as mod_gen  # noqa: E402
import verify_outputs  # noqa: E402
from kicad_common import (  # noqa: E402
    base_symbol,
    clean_pin_name,
    derived_symbol,
    mcu_pins,
    symbol_library,
)


class PackageFootprintTests(unittest.TestCase):
    def test_curated_package_map_entries_are_complete(self):
        mapping = mcu_gen.load_curated_package_map()
        self.assertEqual(len(mapping), 8)
        for package, (footprint, filters) in mapping.items():
            self.assertIn(":", footprint, package)
            self.assertTrue(all(footprint.split(":", 1)), package)
            self.assertTrue(filters, package)

    def test_map_part_precedence_and_sources(self):
        official = {
            "OFFICIAL": {
                "footprint": "Package_QFP:LQFP-64_10x10mm",
                "datasheet": "https://example.test/official.pdf",
                "filters": "LQFP*64*",
            }
        }
        curated = {"LGA86": ("RF_Module:ST-SiP-LGA-86-11x7.3mm", "ST*LGA*86*")}
        package_unique = {"LQFP48": ("Package_QFP:LQFP-48_7x7mm", "LQFP*48*")}

        footprint, datasheet, source, filters = mcu_gen.map_part(
            "OFFICIAL", "LGA86", official, package_unique, curated
        )
        self.assertEqual((footprint, source, filters), ("Package_QFP:LQFP-64_10x10mm", "official_symbol", "LQFP*64*"))
        self.assertEqual(datasheet, "https://example.test/official.pdf")

        footprint, datasheet, source, filters = mcu_gen.map_part(
            "NEWPART", "LGA86", official, package_unique, curated
        )
        self.assertEqual((footprint, source, filters), ("RF_Module:ST-SiP-LGA-86-11x7.3mm", "curated_package", "ST*LGA*86*"))
        self.assertEqual(datasheet, "")

        footprint, _, source, _ = mcu_gen.map_part(
            "NEWPART", "LQFP48", official, package_unique, curated
        )
        self.assertEqual((footprint, source), ("Package_QFP:LQFP-48_7x7mm", "package_unique"))

        self.assertEqual(
            mcu_gen.map_part("NEWPART", "UNKNOWN", official, package_unique, curated),
            ("", "", "unmapped", ""),
        )


class StockSourceResolutionTests(unittest.TestCase):
    def test_pinned_raw_symbols_preferred_and_parsed(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            symdir = raw / "kicad-symbols" / "MCU_ST_STM32F1.kicad_symdir"
            symdir.mkdir(parents=True)
            (symdir / "STM32F999C8Tx.kicad_sym").write_text(
                '(kicad_symbol_lib\n'
                '\t(symbol "STM32F999C8Tx"\n'
                '\t\t(extends "STM32F999C_8-Tx")\n'
                '\t\t(property "Footprint" "Package_QFP:LQFP-48_7x7mm")\n'
                '\t\t(property "Datasheet" "https://example.test/ds.pdf")\n'
                '\t\t(property "ki_fp_filters" "LQFP*48*")\n'
                '\t)\n'
                ')\n',
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("STM32_KICAD_SYMBOLS_DIR", None)
                with mock.patch.object(mcu_gen, "RAW", raw):
                    self.assertEqual(mcu_gen.stock_symbol_dir(), raw / "kicad-symbols")
                    official = mcu_gen.load_official_symbols()
            self.assertEqual(
                official["STM32F999C8Tx"],
                {
                    "footprint": "Package_QFP:LQFP-48_7x7mm",
                    "datasheet": "https://example.test/ds.pdf",
                    "filters": "LQFP*48*",
                },
            )

    def test_pinned_raw_footprints_preferred(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            (raw / "kicad-footprints" / "Package_QFP.pretty").mkdir(parents=True)
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("STM32_KICAD_FOOTPRINTS_DIR", None)
                with mock.patch.object(verify_outputs, "RAW", raw):
                    self.assertEqual(
                        verify_outputs.stock_footprint_dir(), raw / "kicad-footprints"
                    )


class F1RemapTests(unittest.TestCase):
    def test_apply_adds_metadata_to_f1_only(self):
        remap = {
            "source": {
                "name": "RM0008",
                "url": "https://example.test/rm0008.pdf",
                "commit": "Rev 21",
                "license": "(c) ST",
            },
            "registers": [{"name": "AFIO_MAPR", "offset": "0x04", "reset": "0x00000000"}],
            "fields": [{"name": "SPI1_REMAP", "register": "AFIO_MAPR", "values": [{"value": "0", "label": "no remap"}]}],
        }
        stamp = {"source": "RM0008", "commit": "Rev 21", "license": "(c) ST"}
        doc = {"identity": {"family": "STM32F1"}, "provenance": {}, "licenses": {"data": []}}
        self.assertTrue(apply_f1_remap.apply(doc, remap, stamp))
        self.assertEqual(doc["afio_remap"]["source"]["name"], "RM0008")
        self.assertEqual(doc["provenance"]["afio_remap"], stamp)
        self.assertIn("(c) ST (RM0008)", doc["licenses"]["data"])
        apply_f1_remap.apply(doc, remap, stamp)
        self.assertEqual(doc["licenses"]["data"].count("(c) ST (RM0008)"), 1)

        other = {"identity": {"family": "STM32G0"}, "provenance": {}}
        self.assertFalse(apply_f1_remap.apply(other, remap, stamp))
        self.assertNotIn("afio_remap", other)


class PinNameTests(unittest.TestCase):
    def test_clean_pin_name_removes_decorations(self):
        cases = [
            ({"name": "NRST (NRST)", "name_base": "NRST (NRST)"}, "NRST"),
            ({"name": "VSS (exposed pad)", "name_base": "VSS (exposed pad)"}, "VSS"),
            ({"name": "PB3(JTDO/TRACESWO)", "name_base": "PB3(JTDO/TRACESWO)"}, "PB3"),
            ({"name": "PA11 [PA9]", "name_base": "PA11 [PA9]"}, "PA11"),
            ({"name": "PC14-OSC32_IN (PC14)", "name_base": "PC14"}, "PC14"),
            ({"name": "NRST(PB11)", "name_base": "NRST(PB11)"}, "NRST(PB11)"),
        ]
        for pin, expected in cases:
            self.assertEqual(clean_pin_name(pin), expected)

    def test_mcu_pins_collapse_and_type(self):
        doc = {
            "pins": [
                {
                    "position": "7",
                    "name": "NRST (NRST)",
                    "name_base": "NRST (NRST)",
                    "type": "Reset",
                    "signals": [{"name": "GPIO", "af": None}],
                },
                {
                    "position": "1",
                    "name": "PA0",
                    "name_base": "PA0",
                    "type": "I/O",
                    "signals": [{"name": "TIM2_CH1", "af": 1}, {"name": "GPIO", "af": None}],
                },
                {"position": "2", "name": "NC", "name_base": "NC", "type": "NC", "signals": []},
                {
                    "position": "43",
                    "name": "PA11 [PA9]",
                    "name_base": "PA11 [PA9]",
                    "type": "I/O",
                    "signals": [{"name": "SPI1_MISO", "af": 0}],
                },
                {
                    "position": "43",
                    "name": "PA9 [PA11]",
                    "name_base": "PA9 [PA11]",
                    "type": "I/O",
                    "signals": [{"name": "I2C1_SCL", "af": 0}],
                },
            ]
        }
        pins = mcu_pins(doc)
        self.assertEqual([pin["number"] for pin in pins], ["1", "2", "7", "43"])
        by_number = {pin["number"]: pin for pin in pins}
        self.assertEqual(by_number["1"]["name"], "PA0")
        self.assertEqual(by_number["1"]["type"], "bidirectional")
        self.assertIn("TIM2_CH1", by_number["1"]["alternates"])
        self.assertEqual(by_number["2"]["type"], "no_connect")
        self.assertEqual(by_number["7"]["name"], "NRST")
        self.assertEqual(by_number["7"]["type"], "input")
        self.assertEqual(by_number["43"]["name"], "PA11/PA9")
        self.assertEqual(by_number["43"]["type"], "bidirectional")


class BoardFootprintTests(unittest.TestCase):
    def test_emit_footprint_metadata_and_readback(self):
        doc = {
            "identity": {
                "slug": "demo-board",
                "name": "Demo Board",
                "vendor": "Acme",
                "url": "https://example.test/board",
            },
            "physical": {
                "outline_mm": {"width": 20.0, "height": 10.0},
                "pads": [{"number": "1", "x": 1.0, "y": 2.0, "drill_mm": 1.0}],
                "mounting_holes": [{"x": 0.0, "y": 0.0, "diameter_mm": 3.0}],
            },
        }
        text = mod_gen.emit_footprint(doc)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo-board.kicad_mod"
            path.write_text(text, encoding="utf-8")
            data = verify_outputs.parse_footprint(path)
        self.assertIn("1", data["pads"])
        self.assertEqual(data["edge_lines"], 4)
        self.assertEqual(data["fab_lines"], 4)
        self.assertEqual(data["courtyard_lines"], 4)
        self.assertEqual(data["models"], 1)
        self.assertTrue(data["through_hole"])
        self.assertTrue({"Reference", "Value", "Datasheet", "Description"} <= data["properties"])

    def test_pads_only_footprint_omits_board_outlines(self):
        doc = {
            "identity": {"slug": "pads-only", "name": "Pads Only", "vendor": "", "url": ""},
            "physical": {
                "outline_mm": None,
                "pads": [{"number": "1", "x": 0.0, "y": 0.0, "drill_mm": 1.0}],
                "mounting_holes": [],
            },
        }
        text = mod_gen.emit_footprint(doc)
        self.assertNotIn("Edge.Cuts", text)
        self.assertNotIn("F.CrtYd", text)
        self.assertIn("(model ", text)


class SymbolReadbackTests(unittest.TestCase):
    def test_generated_symbol_roundtrips_through_verification_parser(self):
        pins = [
            {"number": "1", "name": "PA0", "type": "bidirectional", "alternates": ["TIM2_CH1"]},
            {"number": "2", "name": "VDD", "type": "power_in", "alternates": []},
        ]
        parent_block, layout = base_symbol(
            "TEST_PARENT",
            "TEST_PARENT",
            pins,
            "Package_QFP:LQFP-64_10x10mm",
            "https://example.test/ds.pdf",
            "desc",
            "kw",
            "LQFP*64*",
            "STMicroelectronics",
            "TEST_PARENT",
        )
        leaf_block = derived_symbol(
            "TEST1Tx",
            "TEST_PARENT",
            "Package_QFP:LQFP-64_10x10mm",
            "https://example.test/ds.pdf",
            "desc",
            "kw",
            layout,
            "LQFP*64*",
            "STMicroelectronics",
            "TEST1Tx",
        )
        text = symbol_library("TEST", [parent_block, leaf_block])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "TEST.kicad_sym"
            path.write_text(text, encoding="utf-8")
            symbols = verify_outputs.parse_symbol_lib(path)
        self.assertEqual(symbols["TEST1Tx"]["extends"], "TEST_PARENT")
        self.assertEqual(symbols["TEST1Tx"]["manufacturer"], "STMicroelectronics")
        self.assertEqual(symbols["TEST1Tx"]["mpn"], "TEST1Tx")
        self.assertEqual(symbols["TEST1Tx"]["pins"], [])
        parent_pins = symbols["TEST_PARENT"]["pin_details"]
        self.assertEqual(len(parent_pins), 2)
        first = {pin["number"]: pin for pin in parent_pins}["1"]
        self.assertEqual(first["name"], "PA0")
        self.assertEqual(first["type"], "bidirectional")
        self.assertEqual(first["alternates"], ["TIM2_CH1"])


if __name__ == "__main__":
    unittest.main()
