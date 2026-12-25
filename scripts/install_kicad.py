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
        children: list[str] = ["(version 7)"]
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
    return [
        LibEntry(
            "STM32_Boards",
            posix_uri(dest / "footprints" / "STM32_Boards.pretty"),
            "Measured STM32 board footprints",
        )
    ]


def sync_libraries(sym_source: Path, fp_source: Path, dest: Path, dry_run: bool) -> tuple[int, int]:
    sym_dest = dest / "symbols"
    fp_dest = dest / "footprints" / "STM32_Boards.pretty"
    sym_files = sorted(sym_source.glob("*.kicad_sym"))
    fp_files = sorted(fp_source.glob("*.kicad_mod"))
    sym_names = {path.name for path in sym_files}
    fp_names = {path.name for path in fp_files}
    stale = [p for p in sorted(sym_dest.glob("*.kicad_sym")) if p.name not in sym_names]
    stale += [p for p in sorted(fp_dest.glob("*.kicad_mod")) if p.name not in fp_names]
    if dry_run:
        print(f"would copy {len(sym_files)} symbol libraries and {len(fp_files)} footprints to {dest}")
        for path in stale:
            print(f"would remove stale {path}")
    else:
        sym_dest.mkdir(parents=True, exist_ok=True)
        fp_dest.mkdir(parents=True, exist_ok=True)
        for path in sym_files:
            shutil.copy2(path, sym_dest / path.name)
        for path in fp_files:
            shutil.copy2(path, fp_dest / path.name)
        for path in stale:
            path.unlink()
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
            "pass --config-dir <path>"
        )
    return dirs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Install the STM32 KiCad symbol and footprint libraries into KiCad 10."
    )
    parser.add_argument("--dest", help="library destination folder (default: ~/kicad-libs/stm32-kicad-library)")
    parser.add_argument(
        "--config-dir",
        action="append",
        help="KiCad version config directory (e.g. ~/.config/kicad/10.0); repeatable",
    )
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
        # Validate and compute every table edit before touching the filesystem.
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
