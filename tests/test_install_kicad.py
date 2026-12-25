from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import install_kicad as inst  # noqa: E402


class TableEditingTests(unittest.TestCase):
    def test_cold_install_creates_table_with_entries(self):
        entries = [
            inst.LibEntry("STM32_Boards", "/d/symbols/STM32_Boards.kicad_sym", "STM32 board symbols"),
            inst.LibEntry("STM32_MCU_F1", "/d/symbols/STM32_MCU_F1.kicad_sym", "STM32 MCU symbols (F1)"),
        ]
        text = inst.update_table_text(None, "sym_lib_table", entries, {"STM32_Boards", "STM32_MCU_F1"}, False)
        self.assertTrue(text.startswith("(sym_lib_table\n"))
        self.assertIn("(version 7)", text)
        self.assertIn('(name "STM32_Boards")', text)
        self.assertIn('(name "STM32_MCU_F1")', text)
        self.assertTrue(text.endswith(")\n"))

    def test_replaces_managed_and_preserves_foreign_verbatim(self):
        old = (
            "(sym_lib_table\n"
            "\t(version 7)\n"
            '\t(lib (name "KiCad") (type "Table") (uri "${KICAD10_TEMPLATE_DIR}/sym-lib-table") (options "") (descr "KiCad Default Libraries"))\n'
            '\t(lib (name "STM32_MCU_F1") (type "KiCad") (uri "/old/STM32_MCU_F1.kicad_sym") (options "") (descr ""))\n'
            ")\n"
        )
        entries = [inst.LibEntry("STM32_MCU_F1", "/new/STM32_MCU_F1.kicad_sym", "STM32 MCU symbols (F1)")]
        new = inst.update_table_text(old, "sym_lib_table", entries, {"STM32_MCU_F1"}, False)
        foreign = '\t(lib (name "KiCad") (type "Table") (uri "${KICAD10_TEMPLATE_DIR}/sym-lib-table") (options "") (descr "KiCad Default Libraries"))'
        self.assertIn(foreign, new)
        self.assertNotIn("/old/STM32_MCU_F1.kicad_sym", new)
        self.assertIn('(uri "/new/STM32_MCU_F1.kicad_sym")', new)
        self.assertEqual(new.count('(name "STM32_MCU_F1")'), 1)

    def test_uninstall_removes_managed_only(self):
        old = (
            "(sym_lib_table\n"
            "\t(version 7)\n"
            '\t(lib (name "A") (type "KiCad") (uri "/a.kicad_sym") (options "") (descr ""))\n'
            '\t(lib (name "STM32_MCU_F1") (type "KiCad") (uri "/x.kicad_sym") (options "") (descr ""))\n'
            ")\n"
        )
        new = inst.update_table_text(old, "sym_lib_table", [], {"STM32_MCU_F1"}, True)
        self.assertIn('(name "A")', new)
        self.assertNotIn("STM32_MCU_F1", new)

    def test_uninstall_leaves_foreign_table_byte_identical(self):
        old = '(sym_lib_table\n\t(version 7)\n\t(lib (name "A") (type "KiCad") (uri "/a") (options "") (descr ""))\n)'
        self.assertEqual(inst.update_table_text(old, "sym_lib_table", [], {"STM32_MCU_F1"}, True), old)

    def test_malformed_table_raises(self):
        with self.assertRaises(inst.InstallerError):
            inst.update_table_text("(sym_lib_table\n\t(version 7)", "sym_lib_table", [], set(), False)


class ConfigDetectionTests(unittest.TestCase):
    def test_linux_roots_include_xdg_and_flatpak(self):
        home = Path("/home/u")
        roots = inst.config_roots({"XDG_CONFIG_HOME": "/cfg"}, "linux", home)
        self.assertEqual(roots, [Path("/cfg/kicad"), home / ".var/app/org.kicad.KiCad/config/kicad"])

        roots = inst.config_roots({}, "linux", home)
        self.assertEqual(roots[0], home / ".config/kicad")

    def test_darwin_and_windows_roots(self):
        home = Path("/Users/u")
        self.assertEqual(
            inst.config_roots({}, "darwin", home),
            [home / "Library/Preferences/kicad", home / "Library/Application Support/kicad"],
        )
        roots = inst.config_roots({"APPDATA": "/roam", "LOCALAPPDATA": "/local"}, "win32", home)
        self.assertEqual(roots, [Path("/roam/kicad"), Path("/local/kicad")])

    def test_kicad_config_home_and_discovery_filtering(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "10.0").mkdir()
            (root / "9.0").mkdir()
            (root / "10.1").mkdir()
            found = inst.discover_config_dirs([root, root])
            self.assertEqual([p.name for p in found], ["10.0", "10.1"])

    def test_kicad_config_home_env_prepended(self):
        roots = inst.config_roots({"KICAD_CONFIG_HOME": "/kc"}, "linux", Path("/home/u"))
        self.assertEqual(roots[0], Path("/kc"))


class InstallerCliTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self._td = tempfile.TemporaryDirectory()
        self.tmp = Path(self._td.name)
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.xdg = self.tmp / "config"
        self.xdg.mkdir()
        self.cfg = self.xdg / "kicad" / "10.0"
        self.cfg.mkdir(parents=True)
        self.repo = self.tmp / "repo"
        self.scripts = self.repo / "scripts"
        self.scripts.mkdir(parents=True)
        sym = self.repo / "kicad" / "symbols"
        fp = self.repo / "kicad" / "footprints" / "STM32_Boards.pretty"
        sym.mkdir(parents=True)
        fp.mkdir(parents=True)
        (sym / "STM32_Boards.kicad_sym").write_text("(kicad_symbol_lib)\n", encoding="utf-8")
        (sym / "STM32_MCU_F1.kicad_sym").write_text("(kicad_symbol_lib)\n", encoding="utf-8")
        (fp / "NUCLEO-F401RE.kicad_mod").write_text("(footprint)\n", encoding="utf-8")
        self.dest = self.home / "kicad-libs" / "stm32-kicad-library"

    def tearDown(self):
        self._td.cleanup()

    def run_installer(self, argv=None, *, env=None, platform="linux"):
        env = {"XDG_CONFIG_HOME": str(self.xdg)} if env is None else env
        return inst.main(
            argv or [],
            env=env,
            platform=platform,
            home=self.home,
            script_dir=self.scripts,
        )

    def test_install_cold_and_idempotent(self):
        self.assertEqual(self.run_installer(), 0)
        self.assertTrue((self.dest / "symbols" / "STM32_MCU_F1.kicad_sym").is_file())
        self.assertTrue((self.dest / "footprints" / "STM32_Boards.pretty" / "NUCLEO-F401RE.kicad_mod").is_file())
        sym_table = (self.cfg / "sym-lib-table").read_text(encoding="utf-8")
        fp_table = (self.cfg / "fp-lib-table").read_text(encoding="utf-8")
        self.assertIn('(name "STM32_MCU_F1")', sym_table)
        self.assertIn(f'(uri "{inst.posix_uri(self.dest / "symbols/STM32_MCU_F1.kicad_sym")}")', sym_table)
        self.assertIn('(name "STM32_Boards")', fp_table)
        self.assertEqual(list(self.cfg.glob("*.bak-*")), [])
        self.assertEqual(self.run_installer(), 0)
        self.assertEqual((self.cfg / "sym-lib-table").read_text(encoding="utf-8"), sym_table)
        self.assertEqual(list(self.cfg.glob("*.bak-*")), [])

    def test_preserves_foreign_entries_and_replaces_legacy_path(self):
        foreign = '\t(lib (name "KiCad") (type "Table") (uri "${KICAD10_TEMPLATE_DIR}/sym-lib-table") (options "") (descr "KiCad Default Libraries"))'
        (self.cfg / "sym-lib-table").write_text(
            "(sym_lib_table\n\t(version 7)\n"
            + foreign
            + '\n\t(lib (name "STM32_MCU_F1") (type "KiCad") (uri "/old/STM32_MCU_F1.kicad_sym") (options "") (descr ""))\n)\n',
            encoding="utf-8",
        )
        self.assertEqual(self.run_installer(), 0)
        text = (self.cfg / "sym-lib-table").read_text(encoding="utf-8")
        self.assertIn(foreign, text)
        self.assertNotIn("/old/STM32_MCU_F1.kicad_sym", text)
        self.assertEqual(text.count('(name "STM32_MCU_F1")'), 1)
        self.assertEqual(len(list(self.cfg.glob("sym-lib-table.bak-*"))), 1)

    def test_dry_run_makes_no_changes(self):
        self.assertEqual(self.run_installer(["--dry-run"]), 0)
        self.assertFalse(self.dest.exists())
        self.assertFalse((self.cfg / "sym-lib-table").exists())
        self.assertFalse((self.cfg / "fp-lib-table").exists())

    def test_uninstall_removes_managed_entries_and_dest(self):
        (self.cfg / "sym-lib-table").write_text(
            '(sym_lib_table\n\t(version 7)\n\t(lib (name "Mine") (type "KiCad") (uri "/mine") (options "") (descr ""))\n)\n',
            encoding="utf-8",
        )
        self.assertEqual(self.run_installer(), 0)
        self.assertEqual(self.run_installer(["--uninstall"]), 0)
        self.assertFalse(self.dest.exists())
        text = (self.cfg / "sym-lib-table").read_text(encoding="utf-8")
        self.assertIn('(name "Mine")', text)
        self.assertNotIn("STM32_MCU_F1", text)
        self.assertNotIn("STM32_Boards", text)

    def test_explicit_config_dir_overrides_detection(self):
        custom = self.tmp / "custom-cfg"
        custom.mkdir()
        self.assertEqual(self.run_installer(["--config-dir", str(custom)], env={}), 0)
        self.assertTrue((custom / "sym-lib-table").is_file())
        self.assertFalse((self.cfg / "sym-lib-table").exists())

    def test_no_config_found_errors_before_changes(self):
        empty = self.tmp / "empty-xdg"
        empty.mkdir()
        self.assertEqual(self.run_installer(env={"XDG_CONFIG_HOME": str(empty)}), 1)
        self.assertFalse(self.dest.exists())

    def test_missing_explicit_config_dir_errors(self):
        self.assertEqual(self.run_installer(["--config-dir", str(self.tmp / "nope")]), 1)
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
