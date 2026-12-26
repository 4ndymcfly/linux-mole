#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Purge command implementation for LinuxMole.
"""

from __future__ import annotations
import argparse
import os
from pathlib import Path
from typing import List, Tuple

from linuxmole.output import section, p, line_do, line_ok, table, scan_status
from linuxmole.helpers import confirm, run, format_size
from linuxmole.config import ensure_config_files, purge_paths_file, load_purge_paths, load_whitelist, is_whitelisted
from linuxmole.system.paths import size_path_bytes


def cmd_purge(args: argparse.Namespace) -> None:
    """Purge build artifacts and cache directories from development projects."""
    section("Purge")
    dry_run = getattr(args, "dry_run", False)
    ensure_config_files()
    if args.paths:
        p(f"Purge paths file: {purge_paths_file()}")
        return
    targets = load_purge_paths()
    patterns = ["node_modules", "target", "build", "dist", ".venv", "venv", "__pycache__"]
    whitelist = load_whitelist()
    candidates: List[Tuple[str, int, str]] = []
    with scan_status("Scanning projects..."):
        for base in targets:
            bpath = Path(base)
            if not bpath.exists():
                continue
            for root, dirs, _ in os.walk(base):
                for name in [d for d in dirs if d in patterns]:
                    dirs.remove(name)  # it goes as a whole: no need to look inside
                    path = os.path.join(root, name)
                    if os.path.islink(path) or is_whitelisted(path, whitelist):
                        continue
                    sz = size_path_bytes(Path(path))
                    if sz is not None:
                        candidates.append((path, sz, name))
    candidates.sort(key=lambda x: x[1], reverse=True)
    if not candidates:
        line_ok("Nothing to purge")
        return
    rows = [[c[2], format_size(c[1]), c[0]] for c in candidates[:20]]
    table("Purge candidates (top 20)", ["Type", "Size", "Path"], rows)
    total = sum(c[1] for c in candidates)
    line_do(f"{len(candidates)} folders, {format_size(total)}")
    if not dry_run and not confirm(f"Purge {len(candidates)} items?", args.yes):
        p("Cancelled.")
        return
    for path, _, _ in candidates:
        run(["rm", "-rf", path], dry_run=dry_run, check=False)
    if dry_run:
        line_ok("Dry run: nothing was deleted")
    else:
        line_ok(f"Purge completed, {format_size(total)} freed")
