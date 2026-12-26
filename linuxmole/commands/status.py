#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Status command implementations for LinuxMole.
"""

from __future__ import annotations
import argparse
from typing import List, Optional

from linuxmole.constants import RICH
from linuxmole.output import (
    section,
    p,
    line_do,
    line_ok,
    line_skip,
    line_warn,
    level_color,
    meter,
    table,
    tables,
    scan_status,
)
from linuxmole.helpers import capture, which, format_size
from linuxmole.system.metrics import (
    mem_usage_bytes,
    disk_usage_bytes,
    cpu_usage_percent,
    disk_io_rate,
    net_io_rate,
    top_processes,
)
from linuxmole.system.apt import (
    apt_autoremove_count,
    kernel_cleanup_candidates,
    systemctl_failed_units,
    reboot_required,
)
from linuxmole.system.paths import du_bytes, analyze_paths
from linuxmole.docker.inspect import (
    docker_available,
    docker_ps_all,
    docker_disk_usage,
    compute_unused_images,
    cap_imgs,
)
from linuxmole.docker.logs import can_read_docker_logs, stat_logs
from linuxmole.docker.formatting import parse_journal_usage_bytes

if RICH:
    from rich.text import Text


def health_score(*usages: Optional[float]) -> int:
    """From 100 down: fewer points the fuller CPU, memory and disk are."""
    score = 100
    for pct in usages:
        if pct is not None:
            score -= 30 if pct > 90 else 15 if pct > 75 else 0
    return max(0, score)


def filesystems() -> List[List]:
    """Real file systems: mount point, size, used, free, space % and inodes %."""
    base = ["df", "--output=target,size,used,avail,pcent,ipcent", "-B1"]
    skip = ["-x", "tmpfs", "-x", "devtmpfs", "-x", "squashfs", "-x", "efivarfs"]
    out = ""
    # Docker adds one overlay per container; inside a container it is the only disk
    for extra in (["-x", "overlay"], []):
        try:
            out = capture(base + skip + extra)
        except Exception:
            continue
        if len(out.splitlines()) > 1:
            break
    rows = []
    for line in out.splitlines()[1:]:
        parts = line.rsplit(None, 5)
        if len(parts) == 6 and all(x.isdigit() for x in parts[1:4]):
            rows.append([parts[0].strip(), *(format_size(int(x)) for x in parts[1:4]), *(x if x.strip("%-") else "-" for x in parts[4:])])
    return rows


def _percent_cell(value: str, warn: float, bad: float):
    number = value.strip().rstrip("%")
    if RICH and number.replace(".", "", 1).isdigit():
        return Text(value, style=level_color(float(number), warn, bad))
    return value


def cmd_status_system(_: argparse.Namespace) -> None:
    with scan_status("Reading the system..."):
        try:
            uptime = capture(["uptime", "-p"])
        except Exception:
            uptime = "n/a"
        try:
            with open("/proc/loadavg", encoding="utf-8") as f:
                load = " ".join(f.read().split()[:3])
        except OSError:
            load = "n/a"
        cpu = cpu_usage_percent()
        mem = mem_usage_bytes()
        disk = disk_usage_bytes("/")
        io = disk_io_rate()
        net = net_io_rate()

    mem_pct = mem[1] / mem[0] * 100 if mem and mem[0] else None
    disk_pct = disk[1] / disk[0] * 100 if disk and disk[0] else None

    section("System")
    line_do(f"{uptime}  ·  load {load}")
    p("")
    if cpu is not None:
        meter("CPU", cpu)
    if mem_pct is not None:
        meter("Memory", mem_pct, f"{format_size(mem[1])} of {format_size(mem[0])}")
    if disk_pct is not None:
        meter("Disk", disk_pct, f"{format_size(disk[1])} of {format_size(disk[0])}, {format_size(disk[2])} free")
    meter("Health", health_score(cpu, mem_pct, disk_pct), reverse=True)

    section("Activity")
    if io:
        line_do(f"Disk     read {format_size(int(io[0]))}/s  ·  write {format_size(int(io[1]))}/s")
    else:
        line_skip("Disk activity not available")
    for iface, rx, tx in (net or [])[:4]:
        line_do(f"{iface:<8} down {format_size(int(rx))}/s  ·  up {format_size(int(tx))}/s")
    if net is None:
        line_skip("Network activity not available")

    section("Disks")
    rows = filesystems()
    if rows:
        table("", ["Mounted at", "Size", "Used", "Free", "Space %", "Inodes %"],
              [r[:4] + [_percent_cell(r[4], 75, 90), _percent_cell(r[5], 75, 90)] for r in rows])
    else:
        line_warn("Could not read the file systems")

    section("Processes")
    headers = ["PID", "Command", "CPU %", "Mem %"]
    lists = [(name, headers, rows) for name, rows in (
        ("By CPU", top_processes("-%cpu", 5)), ("By memory", top_processes("-%mem", 5))) if rows]
    if lists:
        tables(lists)
    else:
        line_skip("Process list not available")

    section("Maintenance")
    with scan_status("Looking for pending maintenance..."):
        failed = systemctl_failed_units()
        try:
            journal = capture(["journalctl", "--disk-usage"]) if which("journalctl") else ""
        except Exception:
            journal = ""
        journal_b = parse_journal_usage_bytes(journal)
        apt_b = du_bytes("/var/cache/apt/archives")
        orphans = apt_autoremove_count()
        try:
            kernels = kernel_cleanup_candidates()
        except Exception:
            kernels = []

    if reboot_required():
        line_warn("Restart required")
    else:
        line_ok("No restart needed")
    if failed is None:
        line_skip("Services not available")
    elif failed:
        line_warn(f"{len(failed)} failed services: {', '.join(failed[:5])}{'...' if len(failed) > 5 else ''}")
    else:
        line_ok("No failed services")
    if kernels:
        line_warn(f"{len(kernels)} old kernels (lm clean system --kernels --dry-run)")
    else:
        line_ok("No old kernels")
    if orphans:
        line_warn(f"{orphans} packages no longer needed (lm uninstall --autoremove)")
    elif orphans == 0:
        line_ok("No unneeded packages")
    if journal_b is not None:
        line_do(f"System journal: {format_size(journal_b)}")
    if apt_b is not None:
        line_do(f"APT cache: {format_size(apt_b)}")


def show_path_audit() -> None:
    """Show duplicated and missing folders in PATH."""
    section("PATH")
    res = analyze_paths()
    line_do(f"{len(res['entries'])} entries, {len(res['rc_hits'])} lines in shell settings")
    for name, items in (("Duplicated", res["duplicates"]), ("Missing", res["missing"])):
        if items:
            line_warn(f"{name}: {', '.join(items[:10])}")
        else:
            line_ok(f"{name}: none")
    for line in res["rc_hits"][:10]:
        line_do(line)


def cmd_status_all(args: argparse.Namespace) -> None:
    cmd_status_system(args)
    if getattr(args, "paths", False):
        show_path_audit()
    cmd_docker_status(args)


def cmd_docker_status(args: argparse.Namespace) -> None:
    section("Docker")
    if not which("docker"):
        line_skip("Docker is not installed")
        return
    if not docker_available():
        line_warn("Docker is installed but does not answer. Is it running? Does your user have access? (try with sudo)")
        return

    with scan_status("Reading Docker..."):
        containers = docker_ps_all()
        usage = docker_disk_usage()
        dangling, unused = compute_unused_images()
    running = [c for c in containers if (c.get("State") or "").lower() == "running"]
    line_do(f"{len(running)} of {len(containers)} containers running")
    if usage:
        table("", ["Type", "Total", "Active", "Size", "Reclaimable"],
              [[str(d.get(k) or "0") for k in ("Type", "TotalCount", "Active", "Size", "Reclaimable")] for d in usage])

    if dangling or unused:
        rows = [["dangling", *r[:1], *r[3:]] for r in cap_imgs(dangling, 10)]
        rows += [["unused", f"{r[1]}:{r[2]}", *r[3:]] for r in cap_imgs(unused, 10)]
        table("Images no container uses", ["", "Image", "Size", "Created"], rows)
        hidden = len(dangling) + len(unused) - len(rows)
        if hidden > 0:
            line_do(f"and {hidden} more")
    else:
        line_ok("Every image is in use")

    if can_read_docker_logs():
        logs = stat_logs(top_n=args.top_logs)
        names = {(c.get("ID") or "")[:12]: c.get("Names") or "" for c in containers}
        if logs:
            table("Container logs", ["Container", "Size"], [[names.get(cid[:12]) or cid[:12], format_size(sz)] for cid, _, sz in logs])
        else:
            line_ok("No container logs")
    else:
        line_skip("Container logs need administrator rights")
