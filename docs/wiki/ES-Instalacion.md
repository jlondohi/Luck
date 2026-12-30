# Instalación

[Inicio](Home) · [English](EN-Installation)

LUCK no necesita un instalador ni permisos de administrador: extraes una carpeta e inicias el programa. Instálalo solo desde sus fuentes oficiales: la [página de versiones](https://github.com/jlondohi/Luck/releases) del repositorio y Microsoft Store.

## Requisitos

| | Windows | Linux |
|---|---|---|
| Sistema | Windows 10 (versión 1809 o posterior) o Windows 11, de 64 bits. LUCK se prueba en Windows 11 | 64 bits (x86_64), con glibc 2.38 o posterior: Ubuntu 24.04, Debian 13, Fedora 39, o una versión posterior de ellos. LUCK se prueba en Ubuntu |
| Procesador | Con AVX2: la mayoría de los fabricados desde 2015 | El mismo |
| Disco | 300 MB | 410 MB |
| ODBC | Es parte de Windows | unixODBC: `sudo apt install unixodbc` o `sudo dnf install unixODBC` |
| Base de datos | Un controlador ODBC de 64 bits y un DSN: ver [Orígenes de datos ODBC](ES-Origenes-de-datos-ODBC) | Lo mismo |
| Escritorio | — | X11 o Wayland, con OpenGL (`libgl1` y `libegl1`, que un escritorio ya tiene) |

Los resultados están en memoria mientras los ves o los guardas: una consulta de muchos millones de filas necesita un equipo con memoria suficiente para todas ellas.

En un Linux con una glibc anterior, como Ubuntu 22.04, Debian 12 o RHEL 9, el paquete no inicia: ejecuta LUCK desde su código fuente, como explica la [guía de desarrollo](https://github.com/jlondohi/Luck/blob/main/docs/DEVELOPMENT.md) (en inglés).

### Qué viene dentro

Python, Qt y todas las librerías que usa LUCK están en su carpeta: no tienes que instalarlas, y no cambian las de tu equipo. Solo van aparte el controlador ODBC de tu base de datos y, en Linux, unixODBC. El archivo `licenses/README.md` de la carpeta lista las librerías, con sus versiones y licencias.

## Windows

1. Abre la [página de versiones](https://github.com/jlondohi/Luck/releases) y descarga el archivo para Windows (`.zip`) de la versión más reciente.
2. Extráelo en una carpeta tuya, por ejemplo dentro de tu carpeta de usuario. Crea una carpeta `Luck` que contiene `Luck.exe`, `Luck-cli.exe` (el mismo programa para la línea de comandos, ver [Modo silencioso](ES-Modo-silencioso)) y una carpeta `_internal`: mantenlas juntas.
3. Inicia `Luck.exe`.

La compilación todavía no está firmada digitalmente. Windows SmartScreen puede advertir sobre ella la primera vez que se inicia, y donde Control inteligente de aplicaciones está activo Windows puede bloquearla. Ejecútala solo si la descargaste de la página de versiones y, si tienes dudas, [comprueba el archivo](#comprobar-la-descarga).

La versión de Microsoft Store se instala y se actualiza desde la Store. Puede ser anterior a la de la página de versiones. Su línea de comandos se inicia desde cualquier carpeta con el nombre `Luck-cli`.

## Linux

1. Instala unixODBC, si no lo tienes (ver la tabla de arriba).
2. Descarga el archivo para Linux (`.tar.gz`) de la versión más reciente de la [página de versiones](https://github.com/jlondohi/Luck/releases).
3. Extráelo, por ejemplo en tu carpeta de usuario, con `tar -xzf` seguido del nombre del archivo. Se crea una carpeta `Luck`.
4. Inicia `Luck/Luck`.
5. Para tener LUCK en el menú de aplicaciones, y en "Abrir con" para los archivos `.sql`, ejecuta `./install-desktop-entry.sh` en esa carpeta. Ejecútalo otra vez si mueves la carpeta. Sus primeras líneas dicen cómo quitar la entrada.

## Comprobar la descarga

La página de versiones tiene un archivo llamado SHA256SUMS con el SHA-256 de cada archivo. Si el de tu descarga no es el mismo, no lo uses.

| Windows (PowerShell) | Linux |
|---|---|
| `Get-FileHash` seguido del nombre del archivo | `sha256sum` seguido del nombre del archivo |

## Dónde guarda LUCK tus datos

LUCK nunca escribe en su carpeta de instalación. Tu configuración, tus sesiones y tus logs se guardan en tu carpeta de usuario:

| Windows | Linux |
|---|---|
| `%LOCALAPPDATA%\Luck` | `~/.local/share/Luck` (o `$XDG_DATA_HOME/Luck`) |

Dentro de ella, `Settings` guarda tu configuración, `Sessions` tus pestañas abiertas y el historial, y `Logs` el log de depuración (`Luck-Debug.log`). Los archivos exportados van a tu carpeta de Descargas, salvo que elijas otra.

## Actualizaciones

**Ayuda** > **Actualizar** (`Ctrl+U`) comprueba si existe una versión más reciente en GitHub y ofrece abrir su página de descarga. LUCK nunca descarga ni instala nada por sí mismo: extrae la versión nueva, iníciala y borra la carpeta de la anterior. Tu configuración y tus sesiones se conservan, y LUCK deja una copia de la configuración anterior en una carpeta dentro de `Settings`, como `backup-1.2.0`. La versión de Microsoft Store se actualiza desde la Store.

## Desinstalación

Si activaste **Configuración** > **Ofrecer LUCK en "Abrir con"**, o instalaste la entrada de menú de Linux, quítalas primero. Después borra la carpeta donde extrajiste LUCK, o desinstala la versión de Microsoft Store desde el menú Inicio. Tu carpeta de usuario (ver arriba) se conserva: bórrala también para eliminar tu configuración y tus sesiones.

> Versión de Microsoft Store: si nunca usaste LUCK desde la página de versiones, Windows guarda tu configuración y tus sesiones dentro de la aplicación y las borra al desinstalarla. Para conservarlas, copia antes `Settings` y `Sessions`, o guarda tus preferencias con **Configuración** > **Exportar preferencias...**

---

[Inicio](Home) · [Orígenes de datos ODBC →](ES-Origenes-de-datos-ODBC)
