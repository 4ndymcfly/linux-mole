# -*- coding: utf-8 -*-
"""A preview must never change anything, and a command must do only what was asked."""

import argparse
import sys

import pytest

import linuxmole.cli as cli
import linuxmole.interactive as menu

DESTRUCTIVE = ("rm", "prune", "purge", "remove", "autoremove", "autoclean", "clean", "--clean", "vacuum", "restart", "uninstall", "flush", "reset-failed")


@pytest.fixture
def system(fake_home, tmp_path, monkeypatch):
    """Fake commands that only write down how they were called, plus files that could be deleted."""
    log = tmp_path / "calls"
    log.write_text("")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    names = ("docker", "apt", "apt-get", "journalctl", "systemd-tmpfiles", "systemctl", "snap", "flatpak", "logrotate",
             "ip", "resolvectl", "ldconfig", "mandb", "updatedb", "dpkg", "dpkg-query", "sudo", "rm", "uname")
    for name in names:
        extra = {
            "docker": 'case "$1" in version) echo 28.0;; esac',
            "dpkg": '[ "$1" = -l ] && echo "ii  vim 1.0"; [ "$1" != --compare-versions ] || [ "$2" \\> "$4" ]',
            "dpkg-query": 'case "$*" in *Installed-Size*) echo 10;; *) printf "linux-image-6.1 1\\nlinux-image-6.2 1\\nlinux-image-6.3 1\\n";; esac',
            "uname": "echo 6.3",
            "rm": '/bin/rm "$@"',
        }.get(name, "")
        script = bin_dir / name
        script.write_text(f'#!/bin/sh\necho "{name} $*" >> "{log}"\n{extra}\n')
        script.chmod(0o755)
    du = bin_dir / "du"
    du.write_text('#!/bin/sh\nfor last; do :; done\nprintf "2048\\t%s\\n" "$last"\n')
    du.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:/usr/bin:/bin")
    for mod in ("cli", "interactive", "plans", "commands.clean", "commands.uninstall", "commands.optimize"):
        monkeypatch.setattr(f"linuxmole.{mod}.is_root", lambda: True)
    monkeypatch.setattr("linuxmole.commands.clean.find_log_candidates", lambda days: [])

    (fake_home / "Projects/web/node_modules/pkg/node_modules").mkdir(parents=True)
    (fake_home / "Projects/web [old]/target").mkdir(parents=True)
    (fake_home / "Downloads").mkdir()
    (fake_home / "Downloads/app.deb").write_text("x")
    (fake_home / ".cache/pip").mkdir(parents=True)

    class System:
        home = fake_home

        def calls(self):
            return log.read_text().splitlines()

        def changes(self):
            safe = ("-s ", "--simulate", "--disk-usage", "is-active", "--failed", "dpkg -l")
            return [c for c in self.calls() if not any(s in c + " " for s in safe) and
                    any(w.split("=")[0] in DESTRUCTIVE or w.startswith("--vacuum") for w in c.split())]

        def files(self):
            return sorted(str(f.relative_to(fake_home)) for f in fake_home.rglob("*") if ".config" not in f.parts)
    return System()


def lm(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["lm", *args])
    cli.main()


def use_menu(monkeypatch, *keys, dry_run=True):
    answers = iter(keys)
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))
    monkeypatch.setattr(sys, "argv", ["lm"] + (["--interactive-dry-run"] if dry_run else []))
    menu.interactive_simple()


@pytest.mark.parametrize("args", [
    "--dry-run clean --yes", "clean --dry-run --yes", "clean --dry-run --yes system", "clean --dry-run --yes docker",
    "clean system --dry-run --yes", "clean docker --volumes --system-prune --dry-run --yes", "clean system --kernels --dry-run --yes",
    "--dry-run purge --yes", "purge --dry-run", "--dry-run installer --yes", "installer --dry-run",
    "--dry-run uninstall vim --purge --yes", "uninstall --autoremove --dry-run", "--dry-run uninstall --broken",
    "--dry-run optimize --yes", "optimize --all --dry-run", "--dry-run self-uninstall --yes",
])
def test_dry_run_changes_nothing(system, monkeypatch, args):
    before = system.files()
    lm(monkeypatch, *args.split())
    assert system.changes() == []
    assert system.files() == before


def test_the_detector_works(system, monkeypatch):
    """Without --dry-run the same checks do notice the changes."""
    lm(monkeypatch, "clean", "--yes")
    assert any("prune" in c for c in system.changes())
    assert any("vacuum" in c for c in system.changes())
    assert not (system.home / ".cache/pip").exists()


@pytest.mark.parametrize("keys", [
    ["5"] + [""] * 9, ["5"] + ["y"] * 5 + ["all"] + ["y"] * 3 + ["1", ""],
    ["6"] + [""] * 6, ["7", ""], ["8", ""],
    ["9", "1", "vim", "", ""], ["9", "3", "y", ""], ["9", "4", "y", ""], ["10", "", "", "", "", ""],
])
def test_menu_dry_run_changes_nothing(system, monkeypatch, keys):
    before = system.files()
    use_menu(monkeypatch, *keys, "0")
    assert system.changes() == []
    assert system.files() == before


def test_menu_hides_update_and_removal_in_dry_run(system, monkeypatch, capsys):
    use_menu(monkeypatch, "0")
    assert "Remove LinuxMole" not in capsys.readouterr().out
    use_menu(monkeypatch, "0", dry_run=False)
    assert "Remove LinuxMole" in capsys.readouterr().out


def test_purge_deletes_and_finishes(system, monkeypatch, capsys):
    lm(monkeypatch, "purge", "--yes")
    assert not (system.home / "Projects/web/node_modules").exists()
    assert not (system.home / "Projects/web [old]/target").exists()
    out = capsys.readouterr().out
    assert "2 folders" in out  # nested node_modules is not counted twice
    assert "web [old]" in out  # brackets are not eaten
    assert "4.0KB freed" in out


def test_purge_cancel(system, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *_: "n")
    lm(monkeypatch, "purge")
    lm(monkeypatch, "installer")
    lm(monkeypatch, "purge", "--paths")
    assert system.changes() == []


def test_purge_respects_whitelist(system, monkeypatch):
    lm(monkeypatch, "whitelist", "--add", "*/web/node_modules")
    lm(monkeypatch, "purge", "--yes")
    assert (system.home / "Projects/web/node_modules").exists()


def test_installer_deletes(system, monkeypatch):
    lm(monkeypatch, "installer", "--yes")
    assert not (system.home / "Downloads/app.deb").exists()


def test_only_what_was_asked(system, monkeypatch):
    lm(monkeypatch, "clean", "--containers", "--yes")
    assert system.changes() == ["docker container prune -f"]


def test_only_what_was_asked_before_the_target(system, monkeypatch):
    lm(monkeypatch, "clean", "--yes", "--journal", "system")
    assert all(c.startswith("journalctl") for c in system.changes())


def test_only_kernels(system, monkeypatch):
    lm(monkeypatch, "clean", "system", "--kernels", "--yes")
    assert system.changes() == ["apt-get -y purge linux-image-6.1"]


def test_docker_wizard_keeps_volumes_by_default(system, monkeypatch):
    use_menu(monkeypatch, "5", "", "", "", "", "", "", "", "", "n", "y", "", "0", dry_run=False)
    assert any("container prune" in c for c in system.changes())
    assert not any("volume" in c or "system prune" in c for c in system.changes())


def test_preview_shows_that_it_is_a_preview(system, monkeypatch, capsys):
    lm(monkeypatch, "purge", "--dry-run")
    out = capsys.readouterr().out
    assert "[dry-run] rm -rf" in out
    assert "nothing was deleted" in out


def test_docker_not_answering(system, monkeypatch, capsys, tmp_path):
    (tmp_path / "bin/docker").write_text("#!/bin/sh\nexit 1\n")
    lm(monkeypatch, "status", "docker")
    assert "does not answer" in capsys.readouterr().out


def test_analyze_accepts_a_path(system, monkeypatch):
    seen = []
    monkeypatch.setattr(cli, "cmd_analyze", seen.append)
    lm(monkeypatch, "analyze", "/var", "--tui")
    lm(monkeypatch, "analyze", "--path", "/etc")
    assert [(a.path, a.tui) for a in seen] == [("/var", True), ("/etc", False)]
