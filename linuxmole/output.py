#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Output formatting functions for LinuxMole.
"""

from __future__ import annotations
import sys
import threading
import time
from typing import List, Tuple, Optional
from contextlib import contextmanager

from linuxmole.constants import RICH, console, BANNER, PROJECT_URL, TAGLINE, VERSION, ACCENT, SOFT

# Conditional imports for rich
if RICH:
    from rich.panel import Panel
    from rich.text import Text
    from rich.table import Table
    from rich import box
    from rich.columns import Columns
    from rich.markup import escape


def p(text: str = "") -> None:
    """Print plain text. Brackets are kept as they are, never read as markup."""
    if RICH:
        console.print(text, highlight=False, markup=False, soft_wrap=True)
    else:
        print(text)


def _styled(markup: str, plain: str) -> None:
    if RICH and console is not None:
        console.print(markup, highlight=False)
    else:
        print(plain)


def _esc(s: str) -> str:
    return escape(s) if RICH else s


def title(s: str) -> None:
    """Print a title with formatting."""
    if RICH:
        console.print(Panel(Text(s, style="bold"), expand=False))
    else:
        print(f"\n=== {s} ===")


def print_banner() -> None:
    """Print the LinuxMole banner."""
    p("")
    if RICH and console is not None:
        console.print(BANNER, style=ACCENT, highlight=False)
    else:
        print(BANNER)
    _styled(f"[dim]{TAGLINE}  {VERSION}[/dim]", f"{TAGLINE}  {VERSION}")
    _styled(f"[dim]{PROJECT_URL}[/dim]", PROJECT_URL)


def print_header() -> None:
    """Print the LinuxMole header."""
    _styled(f"[bold {ACCENT}]LinuxMole[/bold {ACCENT}] [dim]{VERSION}[/dim]", f"LinuxMole {VERSION}")


def section(s: str) -> None:
    """Print a section header."""
    if RICH and console is not None:
        console.print()
        console.rule(f"[bold {SOFT}]{_esc(s)}[/bold {SOFT}]", align="left", style="dim")
    else:
        print(f"\n── {s} ──")


def line_ok(s: str) -> None:
    """Print a success line."""
    _styled(f"[bold green]✓[/bold green] {_esc(s)}", f"✓ {s}")


def line_do(s: str) -> None:
    """Print an action line."""
    _styled(f"[{SOFT}]•[/{SOFT}] {_esc(s)}", f"• {s}")


def line_skip(s: str) -> None:
    """Print a skip line."""
    _styled(f"[dim]○ {_esc(s)}[/dim]", f"○ {s}")


def line_warn(s: str) -> None:
    """Print a warning line."""
    _styled(f"[bold yellow]![/bold yellow] [yellow]{_esc(s)}[/yellow]", f"! {s}")


def level_color(value: float, warn: float, bad: float) -> str:
    """Green, yellow or red, depending on two limits."""
    return "red" if value > bad else "yellow" if value > warn else "green"


def meter(label: str, pct: float, detail: str = "", width: int = 30, reverse: bool = False) -> None:
    """Print a labelled bar. Full is bad (disk) unless reverse is set (health)."""
    pct = max(0.0, min(100.0, pct))
    filled = round(width * pct / 100)
    full, rest = "█" * filled, "░" * (width - filled)
    color = level_color(100 - pct, 20, 50) if reverse else level_color(pct, 75, 90)
    _styled(
        f"  [bold]{_esc(label):<8}[/bold] [{color}]{full}[/{color}][dim]{rest}[/dim] {pct:5.1f}%  [dim]{_esc(detail)}[/dim]",
        f"  {label:<8} {full}{rest} {pct:5.1f}%  {detail}",
    )


def _rich_table(title_str: str, headers: List[str], rows: List[List]) -> "Table":
    t = Table(title=title_str or None, box=box.SIMPLE, header_style="dim", title_style="bold",
              title_justify="left", border_style="dim", pad_edge=False, padding=(0, 1))
    for h in headers:
        t.add_column(h, overflow="fold", justify="right" if h.endswith("%") or h == "Size" else "left")
    for r in rows:
        # Plain strings are shown as they are: file names may contain brackets
        t.add_row(*(Text(c) if isinstance(c, str) else c for c in r))
    return t


def table(title_str: str, headers: List[str], rows: List[List]) -> None:
    """Print a formatted table."""
    if RICH:
        console.print(_rich_table(title_str, headers, rows))
    else:
        print(f"\n-- {title_str} --")
        print(" | ".join(headers))
        print("-" * 80)
        for r in rows:
            print(" | ".join(str(c) for c in r))


def tables(items: List[Tuple[str, List[str], List[List]]]) -> None:
    """Print several tables side by side when they fit."""
    if RICH:
        console.print(Columns([_rich_table(*it) for it in items], padding=(0, 4)))
    else:
        for it in items:
            table(*it)


def kv_table(title_str: str, rows: List[Tuple[str, str]]) -> None:
    """Print a key-value table."""
    table(title_str, ["", ""], [[k, v] for k, v in rows])


@contextmanager
def scan_status(msg: str):
    """Context manager for showing status with spinner."""
    if RICH and console is not None:
        with console.status(msg, spinner="dots"):
            yield
        return
    stop = threading.Event()
    spinner = ["|", "/", "-", "\\"]

    def _spin() -> None:
        i = 0
        while not stop.is_set():
            sys.stdout.write(f"\r{spinner[i % len(spinner)]} {msg}")
            sys.stdout.flush()
            i += 1
            time.sleep(0.1)

    t = threading.Thread(target=_spin, daemon=True)
    t.start()
    try:
        yield
    finally:
        stop.set()
        t.join()
        sys.stdout.write("\r")
        sys.stdout.flush()
        line_ok(msg)
