# Installation

[Español](ES-Instalacion)

LUCK runs on 64-bit Windows and Linux. It connects to databases through ODBC data sources: after installing it, set one up as described in [ODBC data sources](EN-ODBC-data-sources).

Install LUCK only from its official sources: the [releases page](https://github.com/jlondohi/Luck/releases) of the repository and the Microsoft Store.

## Windows

1. Open the [releases page](https://github.com/jlondohi/Luck/releases) and download the Windows file of the latest version.
2. Extract it to a folder of your own, for example inside your user folder. It creates a `Luck` folder that holds `Luck.exe` and an `_internal` folder: keep them together.
3. Start `Luck.exe`.

The build is not code-signed yet. Windows SmartScreen may warn about it the first time it starts, and where Smart App Control is enforced Windows may block it. Run it only if you downloaded it from the releases page.

The Microsoft Store version is installed and updated by the Store.

## Linux

When the latest release includes a Linux package (`.tar.gz`):

1. Download it from the [releases page](https://github.com/jlondohi/Luck/releases).
2. Extract it, for example with `tar -xzf` followed by the file name. It creates a `Luck` folder.
3. Start `Luck/Luck`.

LUCK needs unixODBC on Linux (see [ODBC data sources](EN-ODBC-data-sources)). LUCK can also run from the source code, as the [development guide](https://github.com/jlondohi/Luck/blob/main/docs/DEVELOPMENT.md) explains.

## Where LUCK keeps your data

LUCK never writes to its installation folder. Your settings, sessions and logs are kept in your user folder:

| Windows | Linux |
|---|---|
| `%LOCALAPPDATA%\Luck` | `~/.local/share/Luck` (or `$XDG_DATA_HOME/Luck`) |

Inside it, `Settings` holds your settings, `Sessions` your open tabs and history, and `Logs` the debug log (`Luck-Debug.log`). Exported files go to your Downloads folder unless you choose another one.

## Updates

**Help** > **Update** (`Ctrl+U`) checks whether a newer version exists on GitHub and offers to open its download page. LUCK never downloads or installs anything by itself. The Microsoft Store version is updated by the Store.

## Uninstalling

Delete the folder where you extracted LUCK, or uninstall the Microsoft Store version from the Start menu. Your user folder (see above) is kept: delete it too to remove your settings and sessions.
