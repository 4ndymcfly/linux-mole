#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analyze command implementation with ncdu-style TUI for LinuxMole.
"""

from __future__ import annotations
import argparse
import os
import sys
import subprocess
from pathlib import Path
from typing import List, Tuple, Optional

from linuxmole.constants import TEXTUAL, TEXTUAL_ERROR, ACCENT, SOFT
from linuxmole.logging_setup import logger
from linuxmole.output import section, p, line_ok, line_warn, table, scan_status
from linuxmole.helpers import which, confirm, format_size, bar
from linuxmole.system.paths import du_bytes
from linuxmole.config import load_config

PARENT_KEY = ".."

# Import Textual classes only if available
if TEXTUAL:
    from textual.app import App, ComposeResult
    from textual.binding import Binding
    from textual.widgets import Header, Footer, Static, DataTable
    from textual.reactive import reactive
    from textual.coordinate import Coordinate
    from rich.text import Text


if TEXTUAL:
    class DiskUsageHeader(Static):
        """Header widget displaying current path and statistics."""

        current_path = reactive("")
        total_size = reactive(0)
        total_items = reactive(0)

        def render(self) -> Text:
            """Render the header with path and statistics."""
            size_str = format_size(self.total_size)

            # Truncate path if too long
            display_path = self.current_path or "/"
            max_path_len = 60
            if len(display_path) > max_path_len:
                display_path = "..." + display_path[-(max_path_len-3):]

            return Text.assemble(
                (display_path, f"bold {ACCENT}"), "    ",
                (size_str, "bold"), (f"  in {self.total_items} items", "dim"),
            )


    class NcduApp(App):
        """ncdu-style TUI for disk usage analysis."""

        CSS = """
        DataTable > .datatable--cursor {
            background: #334155;
        }
        DiskUsageHeader {
            dock: top;
            height: 3;
            padding: 1 2;
        }

        DataTable {
            height: 1fr;
            padding: 0 1;
        }
        """

        BINDINGS = [
            Binding("q", "quit", "Quit", key_display="Q"),
            Binding("r", "refresh", "Refresh", key_display="R"),
            Binding("enter,right", "enter_directory", "Open", key_display="↵"),
            Binding("backspace,left,escape", "parent_directory", "Back", key_display="←"),
        ]

        TITLE = "LinuxMole"
        SUB_TITLE = "disk usage"

        def __init__(self, start_path: str = "/"):
            super().__init__()
            self.start_path = os.path.abspath(start_path)
            self.current_path = self.start_path
            self.history: List[str] = []  # Navigation history

        def compose(self) -> ComposeResult:
            """Compose the UI layout."""
            yield Header()
            yield DiskUsageHeader(id="header")
            yield DataTable(id="items_table", cursor_type="row")
            yield Footer()

        def on_mount(self) -> None:
            """Initialize the table and load data."""
            # Log terminal info for debugging
            import os as os_module
            term = os_module.environ.get('TERM', 'unknown')
            term_program = os_module.environ.get('TERM_PROGRAM', 'unknown')
            logger.debug(f"Terminal: TERM={term}, TERM_PROGRAM={term_program}")

            table = self.query_one("#items_table", DataTable)
            table.cursor_type = "row"
            table.zebra_stripes = False

            # Add columns
            table.add_columns("      Size", "", "Name")

            # Load initial data
            self.load_directory(self.current_path)
            table.focus()

        def load_directory(self, path: str) -> None:
            """Load directory contents into the table."""
            table = self.query_one("#items_table", DataTable)
            header = self.query_one("#header", DiskUsageHeader)

            # Clear existing rows
            table.clear()

            # Update header
            header.current_path = path
            self.current_path = path

            try:
                # Get directory entries with sizes
                items = self._scan_directory(path)

                if not items:
                    header.total_size = 0
                    header.total_items = 0
                    table.add_row("", "", Text("(empty folder)", style="dim"))
                    return

                # Calculate total and find max for bar sizing
                total_size = sum(size for _, size, _ in items)
                max_size = max((size for _, size, _ in items), default=1)

                # Update header
                header.total_size = total_size
                header.total_items = len(items)

                # Add parent directory option if not at root
                if path != "/":
                    table.add_row("", "", Text("..", style="dim"), key=PARENT_KEY)

                # Add rows to table
                for item_path, size, is_dir in items:
                    size_str = format_size(size)

                    # Relative to the largest item in this folder
                    filled = round(size / max_size * 20) if max_size > 0 else 0
                    usage = Text("█" * filled, style=SOFT) + Text("░" * (20 - filled), style="dim")

                    # Text objects: a file name may contain [brackets]
                    name = os.path.basename(item_path)
                    table.add_row(
                        Text(f"{size_str:>10}", style="bold"),
                        usage,
                        Text(f"{name}/", style=f"bold {ACCENT}") if is_dir else Text(name),
                        key=item_path,
                    )

            except PermissionError:
                header.total_size = 0
                header.total_items = 0
                table.add_row("", "", Text("Permission denied", style="red"))
            except Exception as e:
                logger.error(f"Error loading directory {path}: {e}")
                header.total_size = 0
                header.total_items = 0
                table.add_row("", "", Text(f"Error: {e}", style="red"))

        def _scan_directory(self, path: str) -> List[Tuple[str, int, bool]]:
            """
            Scan directory and return list of (path, size, is_dir) tuples.
            Returns sorted by size descending.
            """
            items: List[Tuple[str, int, bool]] = []

            try:
                with os.scandir(path) as entries:
                    for entry in entries:
                        try:
                            full_path = entry.path
                            is_dir = entry.is_dir(follow_symlinks=False)

                            if is_dir:
                                # Get directory size
                                size = du_bytes(full_path) or 0
                            else:
                                # Get file size
                                size = entry.stat(follow_symlinks=False).st_size

                            items.append((full_path, size, is_dir))
                        except (PermissionError, OSError):
                            # Skip items we can't access
                            continue

                # Sort by size descending
                items.sort(key=lambda x: x[1], reverse=True)

            except PermissionError:
                raise
            except Exception as e:
                logger.error(f"Error scanning {path}: {e}")
                raise

            return items

        def on_data_table_row_selected(self, event) -> None:
            """Handle row selection (double-click or enter on some terminals)."""
            self.action_enter_directory()

        def action_enter_directory(self) -> None:
            """Enter the selected directory."""
            table = self.query_one("#items_table", DataTable)
            if table.row_count == 0:
                return
            path = table.coordinate_to_cell_key(Coordinate(table.cursor_row, 0)).row_key.value
            if path == PARENT_KEY:
                self.action_parent_directory()
            elif path and os.path.isdir(path) and not os.path.islink(path):
                self.history.append(self.current_path)
                self.load_directory(path)
            elif path:
                self.notify(f"Not a folder: {os.path.basename(path)}", markup=False)

        def action_parent_directory(self) -> None:
            """Go to parent directory."""
            if self.current_path == "/":
                self.notify("Already at root directory")
                return

            # Use history if available
            if self.history:
                parent_path = self.history.pop()
            else:
                parent_path = os.path.dirname(self.current_path)

            self.load_directory(parent_path)

        def action_refresh(self) -> None:
            """Refresh the current directory view."""
            self.load_directory(self.current_path)
            self.notify("Directory refreshed")


def du_entries(target: str) -> str:
    """Size of everything directly inside a folder. Unreadable parts are left out."""
    return subprocess.run(["du", "-ab", "--max-depth=1", target], stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, universal_newlines=True).stdout


def cmd_analyze(args: argparse.Namespace) -> None:
    """Analyze disk usage of a directory."""
    # Load config and apply defaults
    config = load_config()
    paths_config = config.get("paths", {})
    tui_config = config.get("tui", {})

    # Use default path from config if path is "."
    if args.path == ".":
        args.path = paths_config.get("analyze_default", ".")

    target = os.path.expanduser(args.path)

    # Validate path exists
    if not os.path.exists(target):
        line_warn(f"Path does not exist: {target}")
        return

    # Launch TUI if requested
    if hasattr(args, 'tui') and args.tui:
        if not TEXTUAL:
            # Show detailed error
            p("")
            line_warn("Textual library is not available.")

            if TEXTUAL_ERROR:
                p(f"Error: {TEXTUAL_ERROR}")
                logger.debug(f"Textual import error: {TEXTUAL_ERROR}")

            p("")
            p("The TUI interface requires the 'textual' library.")
            p("This should have been installed automatically with linuxmole.")
            p("")

            # Offer to install
            auto_install = tui_config.get("auto_install", True)
            if confirm("Would you like to try installing/upgrading textual?", auto_install):
                p("Installing textual...")
                try:
                    result = subprocess.run(
                        [sys.executable, "-m", "pip", "install", "--upgrade", "textual>=0.47.0"],
                        capture_output=True,
                        text=True,
                        timeout=120
                    )

                    if result.returncode == 0:
                        line_ok("Textual installed/upgraded successfully!")
                        p("")
                        p("⚠️  IMPORTANT: Please restart your terminal session or run:")
                        p("    source ~/.bashrc  (or ~/.zshrc)")
                        p("")
                        p("Then try again: lm analyze --tui")
                        return
                    else:
                        line_warn("Failed to install textual.")
                        if result.stderr:
                            logger.error(f"pip error: {result.stderr}")
                        p("Falling back to table view...")
                except subprocess.TimeoutExpired:
                    line_warn("Installation timed out.")
                    p("Falling back to table view...")
                except Exception as e:
                    line_warn(f"Error installing textual: {e}")
                    logger.error(f"Installation exception: {e}")
                    p("Falling back to table view...")
            else:
                p("Falling back to table view...")
        else:
            # Launch ncdu-style TUI
            try:
                app = NcduApp(start_path=target)
                app.run()
                return
            except Exception as e:
                line_warn(f"TUI failed to start: {e}")
                logger.error(f"TUI exception: {e}", exc_info=True)
                p("")
                p("Falling back to table view...")

    # Fallback: Table view
    section(f"Disk usage of {target}")
    with scan_status(f"Scanning {target}..."):
        if which("du"):
            out = du_entries(target)
        else:
            out = ""

    if not out:
        line_warn("Unable to analyze path")
        return

    items = []
    for line in out.splitlines():
        parts = line.split("\t", 1)
        if len(parts) != 2:
            continue
        size = int(parts[0])
        path = parts[1]
        if os.path.abspath(path) == os.path.abspath(target):
            continue
        items.append((path, size))

    items.sort(key=lambda x: x[1], reverse=True)
    total = sum(sz for _, sz in items) or 1

    rows = []
    for path, size in items[:args.top]:
        pct = (size / total) * 100.0
        rows.append([os.path.basename(path), bar(pct, 20).strip("[]"), f"{pct:.1f}", format_size(size)])

    table("", ["Name", "", "%", "Size"], rows)
