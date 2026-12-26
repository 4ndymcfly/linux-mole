<div align="center">

**English** · [Español](https://github.com/4ndymcfly/linux-mole/blob/main/README.es.md)

<img src="https://raw.githubusercontent.com/4ndymcfly/linux-mole/main/assets/logo.svg" width="112" alt="LinuxMole logo: a mole under a terminal prompt">

# LinuxMole

**Safe maintenance for Linux servers with Docker.**<br>
See what takes up space, preview what would go, and clean it. One command: `lm`.

[![PyPI](https://img.shields.io/pypi/v/linuxmole?color=b45309)](https://pypi.org/project/linuxmole/) [![Python](https://img.shields.io/pypi/pyversions/linuxmole?color=0f766e)](https://pypi.org/project/linuxmole/) [![Tests](https://img.shields.io/github/actions/workflow/status/4ndymcfly/linux-mole/ci.yml?branch=main&label=tests)](https://github.com/4ndymcfly/linux-mole/actions/workflows/ci.yml) [![License](https://img.shields.io/badge/license-MIT-15803d)](https://github.com/4ndymcfly/linux-mole/blob/main/LICENSE)

<img src="https://raw.githubusercontent.com/4ndymcfly/linux-mole/main/assets/clean.png" width="760" alt="Preview of a Docker cleanup: plan, candidates and a summary with the risk of each item">

<sub>Screenshots come from a throwaway Ubuntu 24.04 full of sample data.</sub>

</div>

## What it does

- **Status at a glance**: CPU, memory, disks, processes, failed services, pending restarts and Docker.
- **Cleans the system**: old logs, temporary files, APT, pip, npm, Cargo and Go caches, old kernels, snap and flatpak leftovers.
- **Cleans Docker**: stopped containers, unused images, networks, volumes, build cache and huge container logs.
- **Finds the big stuff**: a disk browser, forgotten `node_modules` or `target` folders, and old installers in Downloads.
- **Uninstalls and optimizes**: APT, Snap and Flatpak apps; system databases, DNS and failed units.
- **Preview first**: `--dry-run` shows every command and changes nothing. Without it, LinuxMole asks before deleting, and each item says how risky it is.

## Install

```sh
pipx install linuxmole
lm
```

No pipx? `sudo apt install pipx && pipx ensurepath`, then open a new terminal. On systems without it, [`install-linuxmole.sh`](https://github.com/4ndymcfly/linux-mole/blob/main/install-linuxmole.sh) installs into `/opt/linuxmole`.

Made for Debian and Ubuntu, with Python 3.8 or later. Tested on Ubuntu 24.04. Docker is optional.

## Use

`lm` alone opens a menu that starts by asking how to run: normal, root or dry run. Or go straight to it:

```sh
lm status                              # system and Docker
lm clean --dry-run                     # preview a full cleanup
lm clean docker --images unused        # only images no container uses
lm clean system --kernels --dry-run    # only old kernels
lm analyze /var --tui                  # browse /var by size
lm purge --dry-run                     # node_modules, target, venv...
```

<table>
<tr>
<td width="50%" valign="top"><img src="https://raw.githubusercontent.com/4ndymcfly/linux-mole/main/assets/menu.png" alt="Interactive menu"><br><b>Menu</b></td>
<td width="50%" valign="top"><img src="https://raw.githubusercontent.com/4ndymcfly/linux-mole/main/assets/status.png" alt="System status"><br><b>System status</b></td>
</tr>
<tr>
<td valign="top"><img src="https://raw.githubusercontent.com/4ndymcfly/linux-mole/main/assets/analyze.png" alt="Disk browser"><br><b>Disk browser</b>: Enter to go in, Backspace to go back</td>
<td valign="top"><img src="https://raw.githubusercontent.com/4ndymcfly/linux-mole/main/assets/docker.png" alt="Docker status"><br><b>Docker status</b></td>
</tr>
</table>

| Command | |
|---|---|
| `lm status [system\|docker]` | health, disks, processes, pending maintenance |
| `lm analyze [PATH] [--tui]` | what takes up space |
| `lm clean [system\|docker]` | logs, caches, packages, containers, images |
| `lm purge` · `lm installer` | build folders · downloaded installers |
| `lm uninstall PACKAGE` | remove an app; `--purge` also removes its settings |
| `lm optimize` | rebuild databases, flush DNS, reset failed units |
| `lm whitelist` · `lm config` | protected paths · settings |
| `lm update` · `lm self-uninstall` | update or remove LinuxMole |

`lm COMMAND --help` shows every option.

## Good to know

- **`lm clean` picks the usual items; naming one cleans only that one.** Volumes, old kernels and container logs are never touched unless you ask for them.
- **`--yes` skips the questions.** Run the same command with `--dry-run` first.
- **Protected paths** go in `~/.config/linuxmole/whitelist.txt` (`lm whitelist --edit`). They apply to the files LinuxMole deletes itself, not to what `apt` or `docker` remove.
- **Folders for `lm purge`** go in `~/.config/linuxmole/purge_paths`.
- **Sizes are estimates.** Docker images share layers, so the space you get back can be smaller.

> [!WARNING]
> **Coming from 1.3.1 or earlier? Update before using dry run.** In 1.3.1, Dry-Run mode in the menu really deleted files in Purge and Installers, and `--dry-run` was ignored when written before `clean`, or before `system` or `docker`. [All the fixes](https://github.com/4ndymcfly/linux-mole/blob/main/RELEASE_NOTES.md).

## Tests

```sh
pip install -e '.[dev]'
pytest          # with fake commands: nothing on your system is touched
```

## Credits

Inspired by [Mole](https://github.com/tw93/mole), the macOS cleaner by tw93. Built with [Rich](https://github.com/Textualize/rich) and [Textual](https://github.com/Textualize/textual). LinuxMole is an independent project.

## License

[MIT](https://github.com/4ndymcfly/linux-mole/blob/main/LICENSE)
