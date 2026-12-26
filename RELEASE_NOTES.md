# LinuxMole 1.4.0

**Update if you use dry run: in 1.3.1 it could delete files.**

## Fixed

- Dry-Run mode in the menu really deleted files in Purge and Installers.
- `--dry-run` was ignored when written before the command (`lm --dry-run clean`) or before `system` / `docker` (`lm clean --dry-run system`).
- `lm purge` and `lm installer` ended with an error after deleting.
- Asking for one item also cleaned others: `lm clean --containers` cleaned the system too, and `lm clean system --kernels` cleaned everything except the kernels.
- The Docker wizard suggested deleting volumes by default.
- File names with brackets, and the `[run]` / `[dry-run]` labels, were not shown.
- `install-linuxmole.sh` refused Python 3.10 and later.

## New

- A cleaner look: compact status, a grouped menu and one summary with the risk of each item.
- `lm analyze PATH`, and `--dry-run` for `lm purge` and `lm installer`.
- Works when Docker is installed but not running.
- 180 tests of the code that is actually shipped, with fake commands. Also run by hand on Ubuntu 24.04 with Docker 29.
