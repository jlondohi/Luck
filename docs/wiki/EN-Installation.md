# Installation

[Home](Home) · [Español](ES-Instalacion)

LUCK needs no installer and no administrator rights: you extract a folder and start the program. Install it only from its official sources: the [releases page](https://github.com/jlondohi/Luck/releases) of the repository and the Microsoft Store.

## Requirements

| | Windows | Linux |
|---|---|---|
| System | Windows 10 (version 1809 or later) or Windows 11, 64-bit. LUCK is tested on Windows 11 | 64-bit (x86_64), with glibc 2.38 or later: Ubuntu 24.04, Debian 13, Fedora 39, or a later version of them. LUCK is tested on Ubuntu |
| Processor | With AVX2: most of the ones made since 2015 | The same |
| Disk | 300 MB | 410 MB |
| ODBC | It is part of Windows | unixODBC: `sudo apt install unixodbc` or `sudo dnf install unixODBC` |
| Database | A 64-bit ODBC driver and a DSN: see [ODBC data sources](EN-ODBC-data-sources) | The same |
| Desktop | — | X11 or Wayland, with OpenGL (`libgl1` and `libegl1`, which a desktop already has) |

The results are kept in memory while you see them or save them: a query of many millions of rows needs a computer with enough memory for all of them.

On a Linux with an older glibc, such as Ubuntu 22.04, Debian 12 or RHEL 9, the package does not start: run LUCK from its source code, as the [development guide](https://github.com/jlondohi/Luck/blob/main/docs/DEVELOPMENT.md) explains.

### What comes inside

Python, Qt and every library that LUCK uses are inside its folder: you do not have to install them, and they do not change the ones of your computer. The only parts apart are the ODBC driver of your database and, on Linux, unixODBC. The file `licenses/README.md` of the folder lists the libraries, with their versions and licenses.

## Windows

1. Open the [releases page](https://github.com/jlondohi/Luck/releases) and download the Windows file (`.zip`) of the latest version.
2. Extract it to a folder of your own, for example inside your user folder. It creates a `Luck` folder that holds `Luck.exe`, `Luck-cli.exe` (the same program for the command line, see [Silent mode](EN-Silent-mode)) and an `_internal` folder: keep them together.
3. Start `Luck.exe`.

The build is not code-signed yet. Windows SmartScreen may warn about it the first time it starts, and where Smart App Control is enforced Windows may block it. Run it only if you downloaded it from the releases page, and [check the file](#checking-the-download) if in doubt.

The Microsoft Store version is installed and updated by the Store. It can be an earlier version than the one of the releases page. Its command line starts from any folder with the name `Luck-cli`.

## Linux

1. Install unixODBC, if you do not have it (see the table above).
2. Download the Linux file (`.tar.gz`) of the latest version from the [releases page](https://github.com/jlondohi/Luck/releases).
3. Extract it, for example in your user folder, with `tar -xzf` followed by the file name. It creates a `Luck` folder.
4. Start `Luck/Luck`.
5. To have LUCK in the menu of applications, and in "Open with" for the `.sql` files, run `./install-desktop-entry.sh` in that folder. Run it again if you move the folder. Its first lines say how to remove the entry.

## Checking the download

The releases page has a file named SHA256SUMS with the SHA-256 of each file. If the one of your download is not the same, do not use it.

| Windows (PowerShell) | Linux |
|---|---|
| `Get-FileHash` followed by the file name | `sha256sum` followed by the file name |

## Where LUCK keeps your data

LUCK never writes to its installation folder. Your settings, sessions and logs are kept in your user folder:

| Windows | Linux |
|---|---|
| `%LOCALAPPDATA%\Luck` | `~/.local/share/Luck` (or `$XDG_DATA_HOME/Luck`) |

Inside it, `Settings` holds your settings, `Sessions` your open tabs and history, and `Logs` the debug log (`Luck-Debug.log`). Exported files go to your Downloads folder unless you choose another one.

## Updates

**Help** > **Update** (`Ctrl+U`) checks whether a newer version exists on GitHub and offers to open its download page. LUCK never downloads or installs anything by itself: extract the new version, start it, and delete the folder of the earlier one. Your settings and sessions are kept, and LUCK leaves a copy of the previous settings in a folder inside `Settings`, such as `backup-1.2.0`. The Microsoft Store version is updated by the Store.

## Uninstalling

If you turned on **Settings** > **Offer LUCK in "Open with"**, or installed the menu entry of Linux, remove them first. Then delete the folder where you extracted LUCK, or uninstall the Microsoft Store version from the Start menu. Your user folder (see above) is kept: delete it too to remove your settings and sessions.

> Microsoft Store version: if you never used LUCK from the releases page, Windows keeps your settings and sessions inside the application and deletes them when you uninstall it. To keep them, first copy `Settings` and `Sessions`, or save your preferences with **Settings** > **Export preferences...**

---

[Home](Home) · [ODBC data sources →](EN-ODBC-data-sources)
