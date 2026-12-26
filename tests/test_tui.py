# -*- coding: utf-8 -*-
"""Tests for TUI (analyze --tui) functionality."""

import pytest
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch
import sys

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import linuxmole.commands.analyze as lm


class TestAnalyzeTUI:
    """Tests for analyze command with TUI."""

    def test_analyze_without_tui(self, mock_subprocess, mocker):
        """Test analyze command without --tui flag (table mode)."""
        mocker.patch("linuxmole.commands.analyze.section")
        mocker.patch("linuxmole.commands.analyze.table")
        mocker.patch("linuxmole.commands.analyze.which", return_value="/usr/bin/du")
        mocker.patch("linuxmole.commands.analyze.du_entries", return_value="1024\t/tmp/file1\n2048\t/tmp/file2\n")

        args = Mock()
        args.path = "/tmp"
        args.top = 10
        args.tui = False

        lm.cmd_analyze(args)

        # Should show table
        lm.table.assert_called_once()

    def test_analyze_tui_not_available_user_declines_install(self, mocker):
        """Test analyze --tui when textual is not available and user declines installation."""
        mocker.patch("linuxmole.commands.analyze.TEXTUAL", False)
        mocker.patch("linuxmole.commands.analyze.line_warn")
        mocker.patch("linuxmole.commands.analyze.p")
        mocker.patch("linuxmole.commands.analyze.confirm", return_value=False)  # User declines
        mocker.patch("linuxmole.commands.analyze.section")
        mocker.patch("linuxmole.commands.analyze.table")
        mocker.patch("linuxmole.commands.analyze.which", return_value="/usr/bin/du")
        mocker.patch("linuxmole.commands.analyze.du_entries", return_value="1024\t/tmp/file1\n")

        args = Mock()
        args.path = "/tmp"
        args.top = 10
        args.tui = True

        lm.cmd_analyze(args)

        # Should ask for confirmation
        lm.confirm.assert_called_once()
        # Should show warning and fallback to table
        lm.line_warn.assert_called()

    def test_analyze_tui_not_available_user_accepts_install_success(self, mocker):
        """Test analyze --tui when user accepts installation and it succeeds."""
        mocker.patch("linuxmole.commands.analyze.TEXTUAL", False)
        mocker.patch("linuxmole.commands.analyze.line_warn")
        mocker.patch("linuxmole.commands.analyze.line_ok")
        mocker.patch("linuxmole.commands.analyze.p")
        mocker.patch("linuxmole.commands.analyze.confirm", return_value=True)  # User accepts

        # Mock successful subprocess.run
        mock_result = Mock()
        mock_result.returncode = 0
        mock_subprocess_run = mocker.patch("subprocess.run", return_value=mock_result)

        args = Mock()
        args.path = "/tmp"
        args.top = 10
        args.tui = True

        lm.cmd_analyze(args)

        # Should have tried to install
        mock_subprocess_run.assert_called_once()
        # Should show success message
        lm.line_ok.assert_called()

    def test_analyze_tui_not_available_user_accepts_install_fails(self, mocker):
        """Test analyze --tui when user accepts installation but it fails."""
        mocker.patch("linuxmole.commands.analyze.TEXTUAL", False)
        mocker.patch("linuxmole.commands.analyze.line_warn")
        mocker.patch("linuxmole.commands.analyze.p")
        mocker.patch("linuxmole.commands.analyze.confirm", return_value=True)  # User accepts

        # Mock failed subprocess.run
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stderr = "Installation failed"
        mocker.patch("subprocess.run", return_value=mock_result)

        mocker.patch("linuxmole.commands.analyze.section")
        mocker.patch("linuxmole.commands.analyze.table")
        mocker.patch("linuxmole.commands.analyze.which", return_value="/usr/bin/du")
        mocker.patch("linuxmole.commands.analyze.du_entries", return_value="1024\t/tmp/file1\n")

        args = Mock()
        args.path = "/tmp"
        args.top = 10
        args.tui = True

        lm.cmd_analyze(args)

        # Should show failure and fallback
        assert any("Failed to install" in str(call) for call in lm.line_warn.call_args_list)
        # Should fallback to table
        lm.table.assert_called_once()

    def test_analyze_tui_not_available_install_timeout(self, mocker):
        """Test analyze --tui when installation times out."""
        mocker.patch("linuxmole.commands.analyze.TEXTUAL", False)
        mocker.patch("linuxmole.commands.analyze.line_warn")
        mocker.patch("linuxmole.commands.analyze.p")
        mocker.patch("linuxmole.commands.analyze.confirm", return_value=True)  # User accepts

        # Mock timeout
        mocker.patch("subprocess.run", side_effect=subprocess.TimeoutExpired("pip", 60))

        mocker.patch("linuxmole.commands.analyze.section")
        mocker.patch("linuxmole.commands.analyze.table")
        mocker.patch("linuxmole.commands.analyze.which", return_value="/usr/bin/du")
        mocker.patch("linuxmole.commands.analyze.du_entries", return_value="1024\t/tmp/file1\n")

        args = Mock()
        args.path = "/tmp"
        args.top = 10
        args.tui = True

        lm.cmd_analyze(args)

        # Should show timeout warning
        assert any("timed out" in str(call).lower() for call in lm.line_warn.call_args_list)
        # Should fallback to table
        lm.table.assert_called_once()

    @pytest.mark.skipif(not lm.TEXTUAL, reason="Textual not available")
    def test_analyze_tui_available(self, mocker):
        """Test analyze --tui when textual is available."""
        mock_app = Mock()
        mocker.patch("linuxmole.commands.analyze.NcduApp", return_value=mock_app)

        args = Mock()
        args.path = "/tmp"
        args.top = 10
        args.tui = True

        lm.cmd_analyze(args)

        # Should create and run app
        lm.NcduApp.assert_called_once_with(start_path="/tmp")
        mock_app.run.assert_called_once()

    def test_analyze_table_mode_sorts_by_size(self, mock_subprocess, mocker):
        """Test that table mode sorts entries by size."""
        mocker.patch("linuxmole.commands.analyze.section")
        mocker.patch("linuxmole.commands.analyze.table")
        mocker.patch("linuxmole.commands.analyze.which", return_value="/usr/bin/du")

        # Mock du output with different sizes
        du_output = "1024\t/tmp/small\n4096\t/tmp/large\n2048\t/tmp/medium\n"
        mocker.patch("linuxmole.commands.analyze.du_entries", return_value=du_output)

        args = Mock()
        args.path = "/tmp"
        args.top = 10
        args.tui = False

        lm.cmd_analyze(args)

        # Verify table was called
        lm.table.assert_called_once()
        call_args = lm.table.call_args[0]

        # Check that rows are sorted by size (largest first)
        rows = call_args[2]  # Third argument is rows
        # First row should be 'large' (4096 bytes)
        assert "large" in rows[0][0]  # Name column

    def test_analyze_respects_top_limit(self, mock_subprocess, mocker):
        """Test that analyze respects --top limit."""
        mocker.patch("linuxmole.commands.analyze.section")
        mocker.patch("linuxmole.commands.analyze.table")
        mocker.patch("linuxmole.commands.analyze.which", return_value="/usr/bin/du")

        # Mock du output with 5 entries
        du_output = "\n".join([f"{i*1024}\t/tmp/file{i}" for i in range(1, 6)])
        mocker.patch("linuxmole.commands.analyze.du_entries", return_value=du_output)

        args = Mock()
        args.path = "/tmp"
        args.top = 3
        args.tui = False

        lm.cmd_analyze(args)

        # Verify table was called with max 3 rows
        lm.table.assert_called_once()
        call_args = lm.table.call_args[0]
        rows = call_args[2]
        assert len(rows) <= 3

    def test_analyze_handles_empty_directory(self, mock_subprocess, mocker):
        """Test analyze with empty directory."""
        mocker.patch("linuxmole.commands.analyze.section")
        mocker.patch("linuxmole.commands.analyze.line_warn")
        mocker.patch("linuxmole.commands.analyze.which", return_value="/usr/bin/du")
        mocker.patch("linuxmole.commands.analyze.du_entries", return_value="")

        args = Mock()
        args.path = "/tmp"
        args.top = 10
        args.tui = False

        lm.cmd_analyze(args)

        # Should show warning
        lm.line_warn.assert_called_once_with("Unable to analyze path")

    def test_analyze_handles_du_not_found(self, mocker):
        """Test analyze when du command is not available."""
        mocker.patch("linuxmole.commands.analyze.section")
        mocker.patch("linuxmole.commands.analyze.line_warn")
        mocker.patch("linuxmole.commands.analyze.which", return_value=None)

        args = Mock()
        args.path = "/tmp"
        args.top = 10
        args.tui = False

        lm.cmd_analyze(args)

        # Should show warning
        lm.line_warn.assert_called_once_with("Unable to analyze path")

    def test_analyze_expands_tilde_path(self, mock_subprocess, mocker):
        """Test that analyze expands ~ in path."""
        mocker.patch("linuxmole.commands.analyze.section")
        mocker.patch("linuxmole.commands.analyze.table")
        mocker.patch("linuxmole.commands.analyze.which", return_value="/usr/bin/du")
        mocker.patch("linuxmole.commands.analyze.du_entries", return_value="1024\t/home/user/file\n")
        mock_expanduser = mocker.patch("os.path.expanduser", return_value="/home/user")

        args = Mock()
        args.path = "~"
        args.top = 10
        args.tui = False

        lm.cmd_analyze(args)

        # Should have expanded ~
        mock_expanduser.assert_any_call("~")


@pytest.mark.skipif(not lm.TEXTUAL, reason="Textual not available")
class TestNcduApp:
    """The real app, driven by keyboard over real folders."""

    @pytest.fixture
    def tree(self, tmp_path, mocker):
        tmp_path = tmp_path / "tree"
        tmp_path.mkdir()
        (tmp_path / "big (old)" / "deep").mkdir(parents=True)
        (tmp_path / "[red]odd[").mkdir()
        (tmp_path / "file.txt").write_text("x")
        sizes = {"big (old)": 3000, "[red]odd[": 2000, "deep": 100}
        mocker.patch(f"{lm.__name__}.du_bytes", side_effect=lambda p: sizes.get(Path(p).name, 0))
        return tmp_path

    def drive(self, tree, *keys):
        import asyncio

        async def go():
            app = lm.NcduApp(start_path=str(tree))
            async with app.run_test() as pilot:
                await pilot.press(*keys)
                await pilot.pause()
                table = app.query_one("#items_table")
                return app.current_path, [str(table.get_row_at(i)[2]) for i in range(table.row_count)]
        return asyncio.run(go())

    def test_largest_first_and_names_as_they_are(self, tree):
        _, names = self.drive(tree)
        assert names == ["..", "big (old)/", "[red]odd[/", "file.txt"]

    def test_enter_folder(self, tree):
        path, names = self.drive(tree, "down", "enter")
        assert path == str(tree / "big (old)")
        assert names == ["..", "deep/"]

    def test_enter_folder_with_brackets(self, tree):
        assert self.drive(tree, "down", "down", "right")[0] == str(tree / "[red]odd[")

    def test_back(self, tree):
        assert self.drive(tree, "down", "enter", "backspace")[0] == str(tree)
        assert self.drive(tree, "down", "enter", "up", "enter")[0] == str(tree)
        assert self.drive(tree, "left")[0] == str(tree.parent)

    def test_file_is_not_entered(self, tree):
        assert self.drive(tree, "down", "down", "down", "enter")[0] == str(tree)
