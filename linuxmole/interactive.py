#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Interactive menu functions for LinuxMole.
Enhanced with complete command coverage and improved UX.
"""

from __future__ import annotations
import argparse
import sys
from typing import List, Optional

from linuxmole.output import p, print_header, print_banner, section, line_ok, line_warn
from linuxmole.helpers import (
    clear_screen, pause, is_root, maybe_reexec_with_sudo, which, run
)
from linuxmole.constants import VERSION, RICH, SOFT, console
from linuxmole.commands import (
    cmd_status_all, cmd_status_system, cmd_docker_status,
    cmd_docker_clean, cmd_clean_system,
    cmd_analyze, cmd_purge, cmd_installer,
    cmd_uninstall_app, cmd_optimize,
    cmd_whitelist, cmd_config
)


def prompt_bool(msg: str, default: bool = False) -> bool:
    """Prompt user for a boolean choice."""
    suffix = "Y/n" if default else "y/N"
    ans = input(f"{msg} [{suffix}]: ").strip().lower()
    if not ans:
        return default
    return ans in ("y", "yes")


def prompt_choice(msg: str, choices: List[str], default: str) -> str:
    """Prompt user to choose from a list of options."""
    raw = input(f"{msg} ({'/'.join(choices)}) [{default}]: ").strip().lower()
    if not raw:
        return default
    return raw if raw in choices else default


def prompt_int(msg: str) -> Optional[int]:
    """Prompt user for an integer value."""
    raw = input(f"{msg} (leave empty to skip): ").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None



def print_category_header(icon: str, title: str) -> None:
    """Print a menu category."""
    _line(f"\n  [{SOFT}]{icon}[/{SOFT}] [bold]{title}[/bold]", f"\n  {icon} {title}")


def _line(markup: str, plain: str) -> None:
    if RICH and console:
        console.print(markup, highlight=False)
    else:
        p(plain)


def print_option(key: str, text: str, note: str = "", color: str = SOFT) -> None:
    """Print one numbered option."""
    _line(f"   [bold {color}]{key:>2}[/bold {color}]  {text:<22} [dim]{note}[/dim]", f"   {key:>2}  {text:<22} {note}")


def ask_option() -> str:
    """Read the chosen option."""
    p("")
    return input("  → ").strip().lower()


def print_submenu_header(title: str) -> None:
    """Clear the screen and print the title of a submenu."""
    clear_screen()
    print_header()
    section(title)


def print_mode_banner(dry_run_mode: bool) -> None:
    """Print which mode is active and what it means."""
    # Dry-run comes first: it usually runs as root too
    if dry_run_mode:
        color, name, note = "yellow", "DRY-RUN MODE", "nothing is changed, only shown"
    elif is_root():
        color, name, note = "red", "ROOT MODE", "changes are applied to the whole system"
    else:
        color, name, note = "green", "NORMAL MODE", "no administrator rights: some options need more"
    _line(f"\n  [bold {color}]● {name}[/bold {color}]  [dim]{note}[/dim]", f"\n  ● {name}  {note}")


def simple_docker_clean(dry_run_mode: bool = False) -> None:
    """Interactive Docker cleanup wizard."""
    print_submenu_header("DOCKER CLEANUP")

    p("Select cleanup operations:")
    p("")

    containers = prompt_bool("Remove stopped containers", True)
    networks = prompt_bool("Remove dangling networks", True)
    volumes = prompt_bool("Remove dangling volumes (DELETES THEIR DATA)", False)
    builder = prompt_bool("Clean builder cache", True)
    builder_all = prompt_bool("Remove the whole build cache, not only the unused part", False) if builder else False
    images = prompt_choice("Image cleanup", ["off", "dangling", "unused", "all"], "dangling")
    system_prune = prompt_bool("Run docker system prune", False)
    system_prune_all = prompt_bool("...including every unused image (-a)", False) if system_prune else False
    system_prune_volumes = prompt_bool("...including volumes (DELETES THEIR DATA)", False) if system_prune else False
    truncate_logs_mb = prompt_int("Empty container logs larger than N MB")

    # Don't ask for dry-run if already in dry-run mode
    dry_run = dry_run_mode if dry_run_mode else prompt_bool("Dry-run", True)
    assume_yes = False

    args = argparse.Namespace(
        containers=containers,
        networks=networks,
        volumes=volumes,
        builder=builder,
        builder_all=builder_all,
        images=images,
        system_prune=system_prune,
        system_prune_all=system_prune_all,
        system_prune_volumes=system_prune_volumes,
        truncate_logs_mb=truncate_logs_mb,
        dry_run=dry_run,
        yes=assume_yes,
    )
    cmd_docker_clean(args)


def simple_clean_system(dry_run_mode: bool = False) -> None:
    """Interactive system cleanup wizard."""
    print_submenu_header("SYSTEM CLEANUP")

    p("Select cleanup operations:")
    p("")

    journal = prompt_bool("Clean journald", True)
    journal_time = "14d"
    journal_size = "500M"
    if journal:
        p("")
        jt = input("  Retention by time (e.g. 7d, 14d, 1month) [14d]: ").strip()
        js = input("  Size cap (e.g. 200M, 1G) [500M]: ").strip()
        journal_time = jt or journal_time
        journal_size = js or journal_size
        p("")
    tmpfiles = prompt_bool("systemd-tmpfiles --clean", True)
    apt = prompt_bool("apt autoremove/autoclean/clean", True)

    # Don't ask for dry-run if already in dry-run mode
    dry_run = dry_run_mode if dry_run_mode else prompt_bool("Dry-run", True)
    assume_yes = False

    # Root check is now done before calling this function

    args = argparse.Namespace(
        journal=journal,
        journal_time=journal_time,
        journal_size=journal_size,
        tmpfiles=tmpfiles,
        apt=apt,
        logs=False,
        logs_days=7,
        kernels=False,
        kernels_keep=2,
        pip_cache=False,
        npm_cache=False,
        cargo_cache=False,
        go_cache=False,
        snap=False,
        flatpak=False,
        logrotate=False,
        dry_run=dry_run,
        yes=assume_yes,
    )
    cmd_clean_system(args)



def simple_analyze() -> None:
    """Interactive disk analysis wizard."""
    print_submenu_header("DISK USAGE ANALYZER")

    # Path selection
    path = input("Path to analyze [/]: ").strip() or "/"

    # Top N
    top_input = input("Number of top directories [10]: ").strip()
    top = int(top_input) if top_input.isdigit() else 10

    p("")
    # TUI mode
    use_tui = prompt_bool("Use interactive TUI (recommended)", True)

    args = argparse.Namespace(
        path=path,
        top=top,
        tui=use_tui
    )
    cmd_analyze(args)


def simple_purge(dry_run_mode: bool = False) -> None:
    """Interactive purge build artifacts wizard."""
    print_submenu_header("PURGE BUILD ARTIFACTS")

    p("This will search and remove common build artifacts:")
    p("  • node_modules/")
    p("  • target/ (Rust)")
    p("  • build/, dist/")
    p("  • __pycache__/")
    p("  • .venv/, venv/")
    p("")
    p("Searches in paths from: ~/.config/linuxmole/purge_paths")
    p("")

    args = argparse.Namespace(
        paths=False,
        dry_run=dry_run_mode,
        yes=False
    )
    cmd_purge(args)


def simple_installer(dry_run_mode: bool = False) -> None:
    """Interactive installer files removal wizard."""
    print_submenu_header("REMOVE INSTALLER FILES")

    p("This will find and optionally remove:")
    p("  • .deb files (Debian packages)")
    p("  • .rpm files (Red Hat packages)")
    p("  • .AppImage files")
    p("  • .run, .tar.gz, .tgz and .zip files")
    p("  • .iso files (disc images)")
    p("")
    p("Searches in: ~/Downloads, ~/Desktop")
    p("")

    args = argparse.Namespace(
        dry_run=dry_run_mode,
        yes=False
    )
    cmd_installer(args)


def simple_uninstall(dry_run_mode: bool = False) -> None:
    """Interactive application uninstaller wizard."""
    print_submenu_header("UNINSTALL APPLICATIONS")

    print_option("1", "Uninstall a specific package")
    print_option("2", "List orphaned packages")
    print_option("3", "Run autoremove")
    print_option("4", "Fix broken packages")
    print_option("0", "Back to main menu")

    choice = ask_option()

    if choice == "0":
        return
    elif choice == "1":
        package = input("Package name: ").strip()
        if not package:
            p("No package specified.")
            pause()
            return

        purge = prompt_bool("Remove configs and data (--purge)", True)

        # Dry-run: only ask if not already in dry-run mode
        if dry_run_mode:
            dry_run = True  # Already in dry-run mode from main menu
        else:
            dry_run = prompt_bool("Dry-run", True)

        # Root check
        if not is_root() and not dry_run:
            if not prompt_bool("Root permissions required. Execute with sudo?", True):
                pause()
                return
            maybe_reexec_with_sudo("Executing with root permissions...")

        args = argparse.Namespace(
            package=package,
            purge=purge,
            list_orphans=False,
            autoremove=False,
            broken=False,
            dry_run=dry_run,
            yes=False
        )
        cmd_uninstall_app(args)

    elif choice == "2":
        args = argparse.Namespace(
            package=None,
            purge=False,
            list_orphans=True,
            autoremove=False,
            broken=False,
            dry_run=False
        )
        cmd_uninstall_app(args)

    elif choice == "3":
        if prompt_bool("Run apt autoremove?", True):
            # Root check
            if not is_root() and not dry_run_mode:
                if not prompt_bool("Root permissions required. Execute with sudo?", True):
                    pause()
                    return
                maybe_reexec_with_sudo("Executing with root permissions...")

            args = argparse.Namespace(
                package=None,
                purge=False,
                list_orphans=False,
                autoremove=True,
                broken=False,
                dry_run=dry_run_mode
            )
            cmd_uninstall_app(args)

    elif choice == "4":
        if prompt_bool("Attempt to fix broken packages?", True):
            # Root check
            if not is_root() and not dry_run_mode:
                if not prompt_bool("Root permissions required. Execute with sudo?", True):
                    pause()
                    return
                maybe_reexec_with_sudo("Executing with root permissions...")

            args = argparse.Namespace(
                package=None,
                purge=False,
                list_orphans=False,
                autoremove=False,
                broken=True,
                dry_run=dry_run_mode
            )
            cmd_uninstall_app(args)
    else:
        p("Invalid option.")
        pause()


def simple_optimize(dry_run_mode: bool = False) -> None:
    """Interactive system optimization wizard."""
    print_submenu_header("SYSTEM OPTIMIZATION")

    p("Select optimizations to perform:")
    p("")

    # Optimization categories
    database = prompt_bool("Rebuild databases (locate, man, ldconfig, fonts)", True)
    network = prompt_bool("Network optimization (flush DNS, clear ARP)", True)
    services = prompt_bool("Systemd services (daemon-reload, reset failed)", True)

    p("")
    p("ADVANCED OPTION (can cause temporary slowdown):")
    clear_cache = prompt_bool("Clear page cache", False)

    if not any([database, network, services, clear_cache]):
        p("No optimizations selected.")
        pause()
        return

    # Dry-run: only ask if not already in dry-run mode
    if dry_run_mode:
        dry_run = True  # Already in dry-run mode from main menu
    else:
        dry_run = prompt_bool("Dry-run (preview only)", True)

    # Root check
    if not is_root() and not dry_run:
        if not prompt_bool("Root permissions required. Execute with sudo?", True):
            pause()
            return
        maybe_reexec_with_sudo("Executing with root permissions...")

    args = argparse.Namespace(
        all=False,
        database=database,
        network=network,
        services=services,
        clear_cache=clear_cache,
        dry_run=dry_run,
        yes=False
    )
    cmd_optimize(args)


def simple_whitelist() -> None:
    """Interactive whitelist management."""
    while True:
        print_submenu_header("WHITELIST MANAGEMENT")

        print_option("1", "Show current whitelist")
        print_option("2", "Add new pattern")
        print_option("3", "Remove pattern")
        print_option("4", "Test if path is protected")
        print_option("5", "Edit in text editor")
        print_option("0", "Back to main menu")

        choice = ask_option()

        if choice == "0":
            break
        elif choice == "1":
            args = argparse.Namespace(add=None, remove=None, test=None, edit=False)
            cmd_whitelist(args)
            pause()
        elif choice == "2":
            pattern = input("Pattern to add (e.g., /home/*/projects/*): ").strip()
            if pattern:
                args = argparse.Namespace(add=pattern, remove=None, test=None, edit=False)
                cmd_whitelist(args)
            pause()
        elif choice == "3":
            pattern = input("Pattern to remove: ").strip()
            if pattern:
                args = argparse.Namespace(add=None, remove=pattern, test=None, edit=False)
                cmd_whitelist(args)
            pause()
        elif choice == "4":
            path = input("Path to test: ").strip()
            if path:
                args = argparse.Namespace(add=None, remove=None, test=path, edit=False)
                cmd_whitelist(args)
            pause()
        elif choice == "5":
            args = argparse.Namespace(add=None, remove=None, test=None, edit=True)
            cmd_whitelist(args)
            pause()
        else:
            p("Invalid option.")
            pause()


def simple_config() -> None:
    """Interactive configuration management."""
    print_submenu_header("CONFIGURATION MANAGEMENT")

    print_option("1", "Show current configuration")
    print_option("2", "Edit in text editor")
    print_option("3", "Reset to defaults")
    print_option("0", "Back to main menu")

    choice = ask_option()

    if choice == "0":
        return
    elif choice == "1":
        args = argparse.Namespace(show=True, edit=False, reset=False)
        cmd_config(args)
        pause()
    elif choice == "2":
        args = argparse.Namespace(show=False, edit=True, reset=False)
        cmd_config(args)
        pause()
    elif choice == "3":
        p("")
        line_warn("This will reset all configuration to defaults.")
        p("")
        if prompt_bool("Proceed with reset?", False):
            args = argparse.Namespace(show=False, edit=False, reset=True)
            cmd_config(args)
        pause()
    else:
        p("Invalid option.")
        pause()


def simple_update() -> None:
    """Update LinuxMole to latest version."""
    import os

    print_submenu_header("UPDATE LINUXMOLE")

    p("This will update LinuxMole to the latest version using pipx.")
    p("")
    p(f"Current version: {VERSION}")
    p("")

    if not which("pipx"):
        p("pipx is not installed.")
        p("   Install with: sudo apt install pipx")
        pause()
        return

    if prompt_bool("Check for updates and install?", True):
        p("")
        p("Updating LinuxMole...")

        # If running as root via sudo, run pipx as the original user
        sudo_user = os.environ.get("SUDO_USER")
        if is_root() and sudo_user:
            run(["sudo", "-u", sudo_user, "pipx", "upgrade", "linuxmole"], dry_run=False)
        else:
            run(["pipx", "upgrade", "linuxmole"], dry_run=False)

        p("")
        line_ok("Update completed.")
        p("")
        p("Run 'lm --version' to verify the new version.")
        pause()


def simple_self_uninstall() -> None:
    """Uninstall LinuxMole from system."""
    print_submenu_header("SELF-UNINSTALL LINUXMOLE")

    line_warn("This will COMPLETELY REMOVE LinuxMole from your system.")
    p("")
    p("What will be removed:")
    p("  • LinuxMole executable (pipx package)")
    p("")
    p("What will be PRESERVED:")
    p("  • Configuration (~/.config/linuxmole/)")
    p("  • Whitelist patterns")
    p("")

    if not prompt_bool("Are you ABSOLUTELY SURE you want to uninstall?", False):
        p("Uninstall cancelled.")
        pause()
        return

    p("")
    p("LAST CONFIRMATION")
    if not prompt_bool("Really uninstall LinuxMole? (no going back)", False):
        p("Uninstall cancelled.")
        pause()
        return

    p("")
    p("Uninstalling LinuxMole...")

    if which("pipx"):
        # If running as root via sudo, run pipx as the original user
        import os
        sudo_user = os.environ.get("SUDO_USER")
        if is_root() and sudo_user:
            run(["sudo", "-u", sudo_user, "pipx", "uninstall", "linuxmole"], dry_run=False)
        else:
            run(["pipx", "uninstall", "linuxmole"], dry_run=False)

        p("")
        line_ok("LinuxMole has been removed.")
        line_ok("Configuration preserved in ~/.config/linuxmole/")
        p("")
        p("To reinstall: pipx install linuxmole")
    else:
        line_warn("pipx not found. Manual removal may be needed.")

    input("\nPress Enter to exit...")
    sys.exit(0)


# (category icon, title, [(action, text, note, only as root, only outside dry-run)])
MENU = [
    ("◉", "Look", [
        ("status_all", "Status", "system and Docker", False, False),
        ("status_system", "System status", "", False, False),
        ("status_docker", "Docker status", "", False, False),
        ("analyze", "Disk usage", "browse folders by size", False, False),
    ]),
    ("◌", "Clean", [
        ("clean_docker", "Docker", "containers, images, networks, cache", False, False),
        ("clean_system", "System", "logs, temporary files, packages", False, False),
        ("purge", "Build folders", "node_modules, target, venv...", False, False),
        ("installer", "Installers", ".deb, .iso, .zip in Downloads", False, False),
    ]),
    ("◇", "Change", [
        ("uninstall", "Uninstall apps", "APT, Snap, Flatpak", False, False),
        ("optimize", "Optimize", "databases, DNS, services", True, False),
    ]),
    ("○", "Settings", [
        ("whitelist", "Protected paths", "never deleted", False, False),
        ("config", "Configuration", "", False, False),
        ("update", "Update LinuxMole", "", True, True),
        ("self_uninstall", "Remove LinuxMole", "", True, True),
    ]),
]


def choose_mode() -> Optional[bool]:
    """
    Ask how to run. Returns the dry-run flag for normal mode, or None to leave.

    Root and dry-run modes start the program again with sudo.
    """
    while True:
        clear_screen()
        print_banner()
        p("")
        print_option("1", "Normal", "without administrator rights", "green")
        print_option("2", "Root", "everything available", "red")
        print_option("3", "Dry run", "see what would be done, change nothing", "yellow")
        print_option("0", "Quit")
        choice = ask_option()

        if choice in ("0", "q"):
            return None
        if choice == "1":
            return False
        if choice == "2":
            maybe_reexec_with_sudo("Root mode needs administrator rights.")
        elif choice == "3":
            p("")
            p("  Dry run asks for administrator rights only to read the whole system:")
            p("  Docker logs, protected folders and their real size. It deletes nothing.")
            p("")
            maybe_reexec_with_sudo(dry_run=True)
        else:
            line_warn("Invalid option")
            pause()


def run_action(action: str, dry_run_mode: bool) -> None:
    """Run one option of the main menu."""
    if action in ("clean_docker", "clean_system") and not is_root() and not dry_run_mode:
        line_warn("This needs root mode. Go back with 'm' and choose Root.")
        pause()
        return

    if action.startswith("status"):
        clear_screen()
        print_header()
        args = argparse.Namespace(paths=False, top_logs=20)
        {"status_all": cmd_status_all, "status_system": cmd_status_system, "status_docker": cmd_docker_status}[action](args)
    elif action == "analyze":
        simple_analyze()
    elif action == "clean_docker":
        simple_docker_clean(dry_run_mode)
    elif action == "clean_system":
        simple_clean_system(dry_run_mode)
    elif action == "purge":
        simple_purge(dry_run_mode)
    elif action == "installer":
        simple_installer(dry_run_mode)
    elif action == "uninstall":
        simple_uninstall(dry_run_mode)
    elif action == "optimize":
        simple_optimize(dry_run_mode)
    else:  # these wait for Enter themselves
        {"whitelist": simple_whitelist, "config": simple_config,
         "update": simple_update, "self_uninstall": simple_self_uninstall}[action]()
        return
    pause()


def interactive_simple() -> None:
    """Run the interactive menu."""
    root = is_root()
    dry_run_mode = "--interactive-dry-run" in sys.argv
    if not root and not dry_run_mode:
        chosen = choose_mode()
        if chosen is None:
            return

    while True:
        clear_screen()
        print_banner()
        print_mode_banner(dry_run_mode)

        actions = []
        for icon, name, items in MENU:
            visible = [it for it in items if (root or not it[3]) and not (dry_run_mode and it[4])]
            if not visible:
                continue
            print_category_header(icon, name)
            for action, text, note, _, _ in visible:
                actions.append(action)
                print_option(str(len(actions)), text, note)

        p("")
        if not root:
            print_option("m", "Change mode")
        print_option("0", "Quit")
        choice = ask_option()

        if choice in ("0", "q"):
            return
        if choice == "m" and not root:
            chosen = choose_mode()
            if chosen is None:
                return
        elif choice.isdigit() and 1 <= int(choice) <= len(actions):
            try:
                run_action(actions[int(choice) - 1], dry_run_mode)
            except KeyboardInterrupt:
                p("")  # Ctrl+C stops the action, not the menu
        else:
            line_warn("Invalid option")
            pause()
