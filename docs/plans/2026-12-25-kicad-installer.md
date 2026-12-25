# KiCad User Installer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use subagent-driven-development (recommended) or executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Add a stdlib-only, cross-platform installer that copies the STM32 KiCad libraries into a stable user folder and registers them in all detected KiCad 10 configurations.

**Architecture:** One self-contained script `scripts/install_kicad.py` (shipped as `install.py` in the release zip) with pure helper functions for config discovery and S-expression table merging, plus a small CLI `main()`. Tests use stdlib `unittest`, temporary directories and injected `env`/`platform`/`home`/`script_dir`.

**Tech Stack:** Python 3.12 standard library (`argparse`, `dataclasses`, `pathlib`, `shutil`, `datetime`), `unittest`, existing release packaging script.

**Spec:** `docs/specs/2026-12-25-kicad-installer-design.md`

---

## File Structure

- Create `scripts/install_kicad.py` — installer library and CLI.
- Create `tests/test_install_kicad.py` — unit/integration tests with temporary dirs.
- Modify `scripts/package_release.py` — include `install.py`, quick-start `INSTALL.md`, clean table descriptions.
- Modify `Makefile` — add `test` target.
- Modify `README.md` — quick install instructions and manual fallback.
- Modify `docs/tooling.md` — note installer and test command.
- Modify `docs/plans/stm32-kicad-library.md` — record installer in current state.

---

### Task 1: Pure helpers for config discovery and table editing

**Files:**
- Create: `scripts/install_kicad.py`
- Create: `tests/test_install_kicad.py`

- [x] **Step 1: Write failing tests for pure helpers**

Create `tests/test_install_kicad.py`:

```python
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


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: FAIL/ERROR importing `install_kicad` (file does not exist).

- [x] **Step 3: Write installer pure helpers**

Create `scripts/install_kicad.py` with the following content (append filesystem logic in Task 2):

```python
#!/usr/bin/env python3
"""Install the STM32 KiCad symbols and footprints into KiCad 10.

Copies the generated libraries to a stable user library folder and registers
them in every detected KiCad 10 user configuration. Works from a repository
checkout (``scripts/install_kicad.py``) or from an extracted release package
(``install.py``). Standard library only.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Mapping

ROOT_SYM = "sym_lib_table"
ROOT_FP = "fp_lib_table"
VERSION_LINE = "\t(version 7)"
BACKUP_STAMP = "%Y%m%d-%H%M%S"


class InstallerError(Exception):
    """User-facing installer failure."""


@dataclass(frozen=True)
class LibEntry:
    nickname: str
    uri: str
    descr: str


def quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def unquote(value: str) -> str:
    return value.replace('\\"', '"').replace("\\\\", "\\")


def format_lib_entry(entry: LibEntry) -> str:
    return (
        f"(lib (name {quote(entry.nickname)}) (type \"KiCad\") "
        f"(uri {quote(entry.uri)}) (options \"\") (descr {quote(entry.descr)}))"
    )


def symbol_description(nickname: str) -> str:
    if nickname == "STM32_Boards":
        return "STM32 board symbols"
    if nickname.startswith("STM32_MCU_"):
        return f"STM32 MCU symbols ({nickname[len('STM32_MCU_'):]})"
    return "STM32 symbols"


def posix_uri(path: Path) -> str:
    return path.expanduser().absolute().as_posix()


def extract_table_children(text: str) -> tuple[str, list[str]]:
    """Return (root name, direct child blocks) for a KiCad lib table string."""
    start = len(text) - len(text.lstrip())
    if start >= len(text) or text[start] != "(":
        raise InstallerError("malformed KiCad library table: expected '('")
    match = re.match(r"\(([A-Za-z_][A-Za-z0-9_-]*)", text[start:])
    if not match:
        raise InstallerError("malformed KiCad library table: missing table name")
    root = match.group(1)
    children: list[str] = []
    depth = 0
    in_string = False
    escape = False
    child_start: int | None = None
    for index in range(start, len(text)):
        ch = text[index]
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue
        if ch == '"':
            in_string = True
        elif ch == "(":
            depth += 1
            if depth == 2:
                child_start = index
        elif ch == ")":
            depth -= 1
            if depth == 1 and child_start is not None:
                children.append(text[child_start : index + 1])
                child_start = None
            elif depth == 0:
                if text[index + 1 :].strip():
                    raise InstallerError("malformed KiCad library table: text after final ')'")
                break
    if depth != 0 or in_string:
        raise InstallerError("malformed KiCad library table: unbalanced parentheses or quotes")
    return root, children


def lib_nickname(block: str) -> str | None:
    if not re.match(r"^\(\s*lib(?:\s|\()", block):
        return None
    match = re.search(r"\(\s*name\s+\"((?:\\.|[^\"\\])*)\"\s*\)", block)
    if not match:
        return None
    return unquote(match.group(1))


def render_table(root: str, children: list[str], entries: list[LibEntry]) -> str:
    lines = [f"({root}"]
    lines.extend("\t" + child for child in children)
    lines.extend("\t" + format_lib_entry(entry) for entry in entries)
    return "\n".join(lines) + "\n)\n"


def update_table_text(
    text: str | None,
    root: str,
    entries: list[LibEntry],
    managed: set[str],
    uninstall: bool,
) -> str:
    if text is None:
        if uninstall:
            return ""
        children: list[str] = [f"(version 7)"]
    else:
        existing_root, children = extract_table_children(text)
        if existing_root != root:
            raise InstallerError(f"unexpected table root '{existing_root}', expected '{root}'")
        kept = [c for c in children if lib_nickname(c) not in managed]
        removed = len(kept) != len(children)
        if uninstall and not removed:
            return text
        children = kept
    new_entries = [] if uninstall else sorted(entries, key=lambda e: e.nickname)
    return render_table(root, children, new_entries)


def config_roots(env: Mapping[str, str], platform: str, home: Path) -> list[Path]:
    roots: list[Path] = []
    if env.get("KICAD_CONFIG_HOME"):
        roots.append(Path(env["KICAD_CONFIG_HOME"]).expanduser())
    if platform.startswith("win"):
        appdata = env.get("APPDATA") or str(home / "AppData" / "Roaming")
        local = env.get("LOCALAPPDATA") or str(home / "AppData" / "Local")
        roots.extend([Path(appdata) / "kicad", Path(local) / "kicad"])
    elif platform == "darwin":
        roots.extend([home / "Library" / "Preferences" / "kicad", home / "Library" / "Application Support" / "kicad"])
    else:
        xdg = env.get("XDG_CONFIG_HOME")
        roots.append((Path(xdg).expanduser() if xdg else home / ".config") / "kicad")
        roots.append(home / ".var" / "app" / "org.kicad.KiCad" / "config" / "kicad")
    return roots


def discover_config_dirs(roots: list[Path]) -> list[Path]:
    found: list[Path] = []
    seen: set[Path] = set()
    for root in roots:
        if not root.is_dir():
            continue
        for child in sorted(root.iterdir()):
            if not child.is_dir() or not re.fullmatch(r"10(?:\.\d+)*", child.name):
                continue
            key = child.resolve()
            if key not in seen:
                seen.add(key)
                found.append(child)
    return found
```

- [x] **Step 4: Run tests to verify they pass**

Run: `python3 -m unittest discover -s tests -v`
Expected: all Task 1 tests PASS.

---

### Task 2: Install/uninstall filesystem logic and CLI

**Files:**
- Modify: `scripts/install_kicad.py`
- Modify: `tests/test_install_kicad.py`

- [x] **Step 1: Add failing CLI/integration tests**

Append to `tests/test_install_kicad.py` before `if __name__ == "__main__":`:

```python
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
```

- [x] **Step 2: Run tests to verify they fail**

Run: `python3 -m unittest discover -s tests -v`
Expected: CLI tests FAIL because `main`/`find_source` etc. are missing.

- [x] **Step 3: Implement filesystem logic and CLI**

Append to `scripts/install_kicad.py` before `if __name__ == "__main__":`:

```python
def find_source(script_dir: Path) -> tuple[Path, Path]:
    candidates = [
        (script_dir / "symbols", script_dir / "footprints" / "STM32_Boards.pretty"),
        (script_dir.parent / "kicad" / "symbols", script_dir.parent / "kicad" / "footprints" / "STM32_Boards.pretty"),
    ]
    for sym_dir, fp_dir in candidates:
        if (sym_dir / "STM32_Boards.kicad_sym").is_file() and fp_dir.is_dir():
            return sym_dir, fp_dir
    raise InstallerError(
        "cannot locate symbols/ and footprints/STM32_Boards.pretty beside the script "
        "or kicad/symbols and kicad/footprints/STM32_Boards.pretty in the repository root"
    )


def build_symbol_entries(sym_files: list[Path], dest: Path) -> list[LibEntry]:
    return [
        LibEntry(
            nickname=path.stem,
            uri=posix_uri(dest / "symbols" / path.name),
            descr=symbol_description(path.stem),
        )
        for path in sym_files
    ]


def build_footprint_entries(dest: Path) -> list[LibEntry]:
    return [LibEntry("STM32_Boards", posix_uri(dest / "footprints" / "STM32_Boards.pretty"), "Measured STM32 board footprints")]


def sync_libraries(sym_source: Path, fp_source: Path, dest: Path, dry_run: bool) -> tuple[int, int]:
    sym_dest = dest / "symbols"
    fp_dest = dest / "footprints" / "STM32_Boards.pretty"
    sym_files = sorted(sym_source.glob("*.kicad_sym"))
    fp_files = sorted(fp_source.glob("*.kicad_mod"))
    sym_names = {path.name for path in sym_files}
    fp_names = {path.name for path in fp_files}
    stale = [p for p in sorted(sym_dest.glob("*.kicad_sym")) if p.name not in sym_names]
    stale += [p for p in sorted(fp_dest.glob("*.kicad_mod")) if p.name not in fp_names]
    if not dry_run:
        sym_dest.mkdir(parents=True, exist_ok=True)
        fp_dest.mkdir(parents=True, exist_ok=True)
        for path in sym_files:
            shutil.copy2(path, sym_dest / path.name)
        for path in fp_files:
            shutil.copy2(path, fp_dest / path.name)
        for path in stale:
            path.unlink()
    else:
        print(f"would copy {len(sym_files)} symbol libraries and {len(fp_files)} footprints to {dest}")
        for path in stale:
            print(f"would remove stale {path}")
    return len(sym_files) + len(fp_files), len(stale)


def backup_path(path: Path, stamp: str) -> Path:
    candidate = path.with_name(f"{path.name}.bak-{stamp}")
    counter = 1
    while candidate.exists():
        candidate = path.with_name(f"{path.name}.bak-{stamp}-{counter}")
        counter += 1
    return candidate


def resolve_config_dirs(explicit: list[str] | None, env: Mapping[str, str], platform: str, home: Path) -> list[Path]:
    if explicit:
        dirs: list[Path] = []
        seen: set[Path] = set()
        for value in explicit:
            path = Path(value).expanduser()
            if not path.is_dir():
                raise InstallerError(f"config directory not found: {path}")
            key = path.resolve()
            if key not in seen:
                seen.add(key)
                dirs.append(path)
        return dirs
    roots = config_roots(env, platform, home)
    dirs = discover_config_dirs(roots)
    if not dirs:
        shown = ", ".join(str(root) for root in roots)
        raise InstallerError(
            f"no KiCad 10 configuration found (looked in: {shown}); "
            "pass --config-dir <path> or --dest with --config-dir"
        )
    return dirs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Install the STM32 KiCad symbol and footprint libraries into KiCad 10."
    )
    parser.add_argument("--dest", help="library destination folder (default: ~/kicad-libs/stm32-kicad-library)")
    parser.add_argument("--config-dir", action="append", help="KiCad version config directory (e.g. ~/.config/kicad/10.0); repeatable")
    parser.add_argument("--dry-run", action="store_true", help="show planned changes without writing")
    parser.add_argument("--uninstall", action="store_true", help="remove managed table entries and the destination folder")
    return parser


def main(
    argv: list[str] | None = None,
    *,
    env: Mapping[str, str] | None = None,
    platform: str | None = None,
    home: Path | None = None,
    script_dir: Path | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    env = os.environ if env is None else env
    platform = sys.platform if platform is None else platform
    home = Path.home() if home is None else home
    script_dir = Path(__file__).resolve().parent if script_dir is None else script_dir
    try:
        sym_source, fp_source = find_source(script_dir)
        sym_files = sorted(sym_source.glob("*.kicad_sym"))
        fp_files = sorted(fp_source.glob("*.kicad_mod"))
        if not sym_files or not fp_files:
            raise InstallerError("no .kicad_sym or .kicad_mod files found in source")
        dest = Path(args.dest).expanduser() if args.dest else home / "kicad-libs" / "stm32-kicad-library"
        config_dirs = resolve_config_dirs(args.config_dir, env, platform, home)
        sym_entries = build_symbol_entries(sym_files, dest)
        fp_entries = build_footprint_entries(dest)
        managed_sym = {entry.nickname for entry in sym_entries}
        managed_fp = {entry.nickname for entry in fp_entries}
        pending: list[tuple[Path, str | None, str]] = []
        for config_dir in config_dirs:
            for filename, root, entries, managed in (
                ("sym-lib-table", ROOT_SYM, sym_entries, managed_sym),
                ("fp-lib-table", ROOT_FP, fp_entries, managed_fp),
            ):
                path = config_dir / filename
                if args.uninstall and not path.exists():
                    continue
                old = path.read_text(encoding="utf-8") if path.exists() else None
                new = update_table_text(old, root, entries, managed, args.uninstall)
                if new != old:
                    pending.append((path, old, new))
        if args.uninstall:
            if dest.exists():
                if args.dry_run:
                    print(f"would remove {dest}")
                else:
                    shutil.rmtree(dest)
            else:
                print(f"nothing to remove at {dest}")
        elif args.dry_run:
            sync_libraries(sym_source, fp_source, dest, True)
        else:
            copied, removed = sync_libraries(sym_source, fp_source, dest, False)
            print(f"installed {copied} library files to {dest}" + (f" (removed {removed} stale)" if removed else ""))
        stamp = datetime.now().strftime(BACKUP_STAMP)
        for path, old, new in pending:
            if args.dry_run:
                print(f"would {'create' if old is None else 'update'} {path}")
                continue
            if old is not None:
                backup = backup_path(path, stamp)
                shutil.copy2(path, backup)
                print(f"backed up {path} -> {backup.name}")
            path.write_text(new, encoding="utf-8")
            print(f"{'created' if old is None else 'updated'} {path}")
        if args.dry_run:
            print("dry run: no changes written")
        return 0
    except (InstallerError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
```

- [x] **Step 4: Fix test expectations if needed and run tests**

Run: `python3 -m unittest discover -s tests -v`
Expected: all tests PASS.

---

### Task 3: Package and documentation integration

**Files:**
- Modify: `scripts/package_release.py` (INSTALL, NOTICE? no; table descriptions, include `install.py`)
- Modify: `Makefile`
- Modify: `README.md`
- Modify: `docs/tooling.md`
- Modify: `docs/plans/stm32-kicad-library.md`

- [x] **Step 1: Update `scripts/package_release.py`**

1. In `symbol_table`, replace the `descr` line with:

```python
        if path.stem == "STM32_Boards":
            descr = "STM32 board symbols"
        else:
            family = path.stem.removeprefix("STM32_MCU_")
            descr = f"STM32 MCU symbols ({family})"
```

2. In `INSTALL`, add before `## Symbol libraries`:

```
## Quick install

```bash
unzip stm32-kicad-library-v1.0.0.zip
cd stm32-kicad-library
python3 install.py
```

`install.py` copies the libraries to `~/kicad-libs/stm32-kicad-library` and
registers them in every detected KiCad 10 configuration (Linux native and
Flatpak, macOS, Windows). Options: `--dry-run`, `--uninstall`, `--dest PATH`,
`--config-dir PATH` (repeatable). Run `python3 install.py --help` for details.

## Manual installation
```

3. In the layout section of `INSTALL`, add `install.py` above `symbols/`.

4. In `main()`, copy the installer into the archive:

```python
        installer = ROOT / "scripts" / "install_kicad.py"
        if not installer.is_file():
            raise SystemExit("error: scripts/install_kicad.py missing")
        shutil.copy2(installer, top / "install.py")
        files.append(("stm32-kicad-library/install.py", top / "install.py"))
```

- [x] **Step 2: Add Makefile test target**

Update `.PHONY` line to include `test` and append:

```make
test:
	python3 -m unittest discover -s tests -v
```

- [x] **Step 3: Update `README.md` Install section**

Add a quick install subsection before the manual steps:

````markdown
### Quick install (release package)

```bash
unzip stm32-kicad-library-v1.0.0.zip
cd stm32-kicad-library
python3 install.py
```

`install.py` copies the libraries to `~/kicad-libs/stm32-kicad-library` and
registers all 31 symbol libraries and the `STM32_Boards` footprint library in
every detected KiCad 10 configuration (Linux native and Flatpak, macOS,
Windows). It is idempotent, backs up modified library tables, and supports
`--dry-run`, `--uninstall`, `--dest PATH` and `--config-dir PATH`. From a
checkout, run `python3 scripts/install_kicad.py`.

### Manual installation
````

Keep the existing numbered manual steps under that heading.

- [x] **Step 4: Update docs**

Add to `docs/tooling.md`:

```markdown
## Installer and tests

`python3 scripts/install_kicad.py` (shipped as `install.py` in release zips)
copies the generated libraries to `~/kicad-libs/stm32-kicad-library` and
registers them in detected KiCad 10 user configs. Its stdlib tests run with
`make test` (`python3 -m unittest discover -s tests -v`).
```

Update `docs/plans/stm32-kicad-library.md` current state with a bullet:

```markdown
- **Installer:** `scripts/install_kicad.py` (also `install.py` in release zips)
  copies libraries to `~/kicad-libs/stm32-kicad-library` and updates KiCad 10
  `sym-lib-table`/`fp-lib-table` entries; tests in `tests/`.
```

- [x] **Step 5: Run tests, package, and verify zip contents**

Run:
- `make test`
- `make package`
- `unzip -l dist/stm32-kicad-library-v1.0.0.zip | grep -E 'install.py|VERSION'`
- `python3 scripts/verify_outputs.py`

Expected: tests pass; package succeeds with 111 files (110 + `install.py`); zip contains `stm32-kicad-library/install.py`; verify outputs 17/17 pass.

- [x] **Step 6: Check final status**

Run: `git status --short`
Ensure only intended files changed/added (installer, tests, package/docs edits, rebuilt gen outputs if package updated reports? package goes to ignored dist).

---

## Self-Review Notes

- Spec coverage: all sections (entry points, flags, destination, config detection, table registration, uninstall, package/docs integration, testing) map to Tasks 1–3.
- No placeholders; all test and implementation code included.
- Names consistent across tasks: `LibEntry`, `update_table_text`, `config_roots`, `discover_config_dirs`, `find_source`, `build_symbol_entries`, `build_footprint_entries`, `sync_libraries`, `backup_path`, `resolve_config_dirs`, `build_parser`, `main`.
- Repo rule: do not commit unless the user explicitly requests it; no AI attribution in any commit message.
