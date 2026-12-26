<div align="center">

[English](README.md) · **Español**

<img src="assets/logo.svg" width="112" alt="Logo de LinuxMole: un topo bajo un prompt de terminal">

# LinuxMole

**Mantenimiento seguro para servidores Linux con Docker.**<br>
Mira qué ocupa espacio, comprueba qué se borraría y límpialo. Un solo comando: `lm`.

[![PyPI](https://img.shields.io/pypi/v/linuxmole?color=b45309)](https://pypi.org/project/linuxmole/) [![Python](https://img.shields.io/pypi/pyversions/linuxmole?color=0f766e)](https://pypi.org/project/linuxmole/) [![Pruebas](https://img.shields.io/github/actions/workflow/status/4ndymcfly/linux-mole/ci.yml?branch=main&label=pruebas)](https://github.com/4ndymcfly/linux-mole/actions/workflows/ci.yml) [![Licencia](https://img.shields.io/badge/licencia-MIT-15803d)](LICENSE)

<img src="assets/clean.png" width="760" alt="Vista previa de una limpieza de Docker: plan, candidatos y resumen con el riesgo de cada elemento">

<sub>Las capturas son de un Ubuntu 24.04 desechable lleno de datos de ejemplo. La interfaz está solo en inglés.</sub>

</div>

## Qué hace

- **El estado de un vistazo**: CPU, memoria, discos, procesos, servicios caídos, reinicios pendientes y Docker.
- **Limpia el sistema**: logs antiguos, temporales, cachés de APT, pip, npm, Cargo y Go, kernels viejos y restos de snap y flatpak.
- **Limpia Docker**: contenedores parados, imágenes sin uso, redes, volúmenes, caché de compilación y logs de contenedores enormes.
- **Encuentra lo que más ocupa**: un explorador de disco, carpetas `node_modules` o `target` olvidadas e instaladores viejos en Descargas.
- **Desinstala y optimiza**: apps de APT, Snap y Flatpak; bases de datos del sistema, DNS y unidades con errores.
- **Primero, vista previa**: `--dry-run` enseña cada comando y no cambia nada. Sin esa opción, LinuxMole pregunta antes de borrar, y cada elemento indica su riesgo.

## Instalación

```sh
pipx install linuxmole
lm
```

¿No tienes pipx? `sudo apt install pipx && pipx ensurepath` y abre un terminal nuevo. En sistemas donde no exista, [`install-linuxmole.sh`](install-linuxmole.sh) lo instala en `/opt/linuxmole`.

Hecho para Debian y Ubuntu, con Python 3.8 o posterior. Probado en Ubuntu 24.04. Docker es opcional.

## Uso

`lm` a secas abre un menú que primero pregunta cómo trabajar: normal, root o vista previa. O ve directo:

```sh
lm status                              # sistema y Docker
lm clean --dry-run                     # vista previa de una limpieza completa
lm clean docker --images unused        # solo imágenes que no usa ningún contenedor
lm clean system --kernels --dry-run    # solo kernels viejos
lm analyze /var --tui                  # recorre /var por tamaño
lm purge --dry-run                     # node_modules, target, venv...
```

<table>
<tr>
<td width="50%" valign="top"><img src="assets/menu.png" alt="Menú interactivo"><br><b>Menú</b></td>
<td width="50%" valign="top"><img src="assets/status.png" alt="Estado del sistema"><br><b>Estado del sistema</b></td>
</tr>
<tr>
<td valign="top"><img src="assets/analyze.png" alt="Explorador de disco"><br><b>Explorador de disco</b>: Intro para entrar, Retroceso para volver</td>
<td valign="top"><img src="assets/docker.png" alt="Estado de Docker"><br><b>Estado de Docker</b></td>
</tr>
</table>

| Comando | |
|---|---|
| `lm status [system\|docker]` | salud, discos, procesos, mantenimiento pendiente |
| `lm analyze [RUTA] [--tui]` | qué ocupa espacio |
| `lm clean [system\|docker]` | logs, cachés, paquetes, contenedores, imágenes |
| `lm purge` · `lm installer` | carpetas de compilación · instaladores descargados |
| `lm uninstall PAQUETE` | quita una app; `--purge` borra también sus ajustes |
| `lm optimize` | regenera bases de datos, vacía la caché DNS, limpia unidades con errores |
| `lm whitelist` · `lm config` | rutas protegidas · ajustes |
| `lm update` · `lm self-uninstall` | actualiza o quita LinuxMole |

`lm COMANDO --help` enseña todas las opciones.

## Conviene saber

- **`lm clean` elige los elementos habituales; si nombras uno, limpia solo ese.** Los volúmenes, los kernels viejos y los logs de los contenedores no se tocan nunca si no lo pides.
- **`--yes` se salta las preguntas.** Lanza antes el mismo comando con `--dry-run`.
- **Las rutas protegidas** van en `~/.config/linuxmole/whitelist.txt` (`lm whitelist --edit`). Valen para los archivos que borra LinuxMole, no para lo que quiten `apt` o `docker`.
- **Las carpetas de `lm purge`** van en `~/.config/linuxmole/purge_paths`.
- **Los tamaños son estimados.** Las imágenes de Docker comparten capas, así que puede que recuperes menos espacio.

> [!WARNING]
> **¿Vienes de la 1.3.1 o anterior? Actualiza antes de usar la vista previa.** En la 1.3.1, el modo Dry-Run del menú borraba de verdad en Purge e Installers, y `--dry-run` se ignoraba si lo escribías antes de `clean`, o antes de `system` o `docker`. [Todos los arreglos, en inglés](RELEASE_NOTES.md).

## Pruebas

```sh
pip install -e '.[dev]'
pytest          # con comandos simulados: no toca nada de tu sistema
```

## Créditos

Inspirado en [Mole](https://github.com/tw93/mole), el limpiador para macOS de tw93. Hecho con [Rich](https://github.com/Textualize/rich) y [Textual](https://github.com/Textualize/textual). LinuxMole es un proyecto independiente.

## Licencia

[MIT](LICENSE)
