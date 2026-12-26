#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Internal helper functions for command modules.
"""

from __future__ import annotations
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from linuxmole.constants import RICH, console
from linuxmole.output import table, p, line_do, line_ok
from linuxmole.helpers import format_size
from linuxmole.system.metrics import disk_usage_bytes

if RICH:
    from rich.text import Text


def add_summary(
    items: List[Dict],
    label: str,
    count: int,
    size_bytes: Optional[int],
    size_note: Optional[str] = None,
    count_display: Optional[str] = None,
    size_unknown: bool = False,
    risk: str = "low",
) -> None:
    """Add an item to the summary list."""
    items.append({
        "label": label,
        "count": count,
        "count_display": count_display,
        "bytes": size_bytes,
        "note": size_note,
        "unknown": size_unknown,
        "risk": risk,
    })


def render_summary(items: List[Dict]) -> None:
    """Render the cleanup summary: what goes, how much it takes and how risky it is."""
    rows = []
    for it in items:
        if not it["count"] and it["count_display"] is None:
            continue  # nothing to clean there
        count = it["count_display"] if it["count_display"] is not None else str(it["count"])
        size_str = "-" if it["bytes"] is None else format_size(it["bytes"], it.get("unknown", False))
        risk = it.get("risk", "low")
        name = {"low": "low", "med": "medium", "high": "high"}.get(risk, risk)
        if RICH and console is not None:
            style = {"low": "green", "med": "yellow", "high": "bold red"}.get(risk, "white")
            rows.append([it["label"], count, Text(size_str, style="dim" if it["bytes"] is None else "bold"), Text("● " + name, style=style)])
        else:
            rows.append([it["label"], count, size_str, name])
    if not rows:
        line_ok("Nothing to clean")
        return
    table("", ["Item", "Count", "Size", "Risk"], rows)


def summary_totals(items: List[Dict]) -> Tuple[int, bool, int, int]:
    """Calculate total bytes, unknown flag, total items, and categories."""
    total_bytes = 0
    unknown = False
    total_items = 0
    categories = len(items)
    for it in items:
        count = it["count"]
        if count > 0:
            total_items += count
        if it.get("unknown"):
            unknown = True
        if it["bytes"] is None:
            if count > 0:
                unknown = True
        else:
            total_bytes += it["bytes"]
    return total_bytes, unknown, total_items, categories


def write_detail_list(lines: List[str], filename: str = "clean-list.txt") -> Optional[Path]:
    """Write detailed file list to config directory."""
    if not lines:
        return None
    cfg = Path("~/.config/linuxmole").expanduser()
    cfg.mkdir(parents=True, exist_ok=True)
    path = cfg / filename
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def print_final_summary(
    dry_run: bool,
    total_bytes: int,
    unknown: bool,
    items: int,
    categories: int,
    log_path: Optional[Path],
    space_before: Optional[int] = None,
) -> None:
    """Print final summary after cleanup operation."""
    p("")
    disk_b = disk_usage_bytes("/")
    freed = None
    if not dry_run and space_before is not None and disk_b:
        freed = disk_b[2] - space_before

    if dry_run:
        line_ok("Dry run complete: nothing was changed")
        line_do(f"Could free up to {format_size(total_bytes, unknown)}")
    elif freed is not None and freed > 0:
        line_ok(f"Done: {format_size(freed)} freed")
    else:
        line_ok(f"Done")
    if disk_b:
        line_do(f"Free space now: {format_size(disk_b[2])}")
    if log_path:
        line_do(f"Detailed list: {log_path}")
    if dry_run:
        line_do("Run it without --dry-run to apply the changes")
