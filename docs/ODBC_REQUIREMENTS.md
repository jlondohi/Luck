# ODBC requirements

LUCK connects to databases only through **ODBC data sources (DSNs)** that already exist on the computer. It does not install drivers and does not create, edit or store DSNs or their credentials: they are managed by the operating system's ODBC driver manager and by the database driver.

This document describes what must be installed and configured before LUCK can connect, on Windows and on Linux.

## How LUCK uses ODBC

- The **Select DSN** menu lists the data sources reported by the ODBC driver manager (`pyodbc.dataSources()`): user and system DSNs. If the list cannot be read (for example, because the ODBC driver manager is missing on Linux), the menu shows a single entry named `None`, whose tooltip says "No results".
- A connection is opened with the connection string `DSN=<name>` and autocommit enabled. **Every other setting comes from the DSN:** server, port, database, authentication and credentials.
- If the selected DSN no longer exists, LUCK does not try to connect.
- LUCK's SQL syntax highlighting and query templates are written for **Impala/Hive**. `src/resources/settings/version.yaml` declares the recommended driver: **Cloudera ODBC Driver for Impala, version 2.6 or later**. The steps below are for that driver.
- Other databases work through their own ODBC driver: the database tree reads their schemas and tables from the ODBC catalog. The execution plan is available for Impala, Hive, PostgreSQL, MySQL, MariaDB and SQLite.

## Windows

### Requirements

1. **The Cloudera ODBC Driver for Impala, 64-bit, version 2.6 or later.** LUCK is a 64-bit application, so it only sees 64-bit drivers and DSNs. Download the driver from Cloudera's website.
2. **A DSN that uses that driver.**

### Creating the DSN

1. Open **ODBC Data Sources (64-bit)** (`odbcad32.exe` in `C:\Windows\System32`).
2. On the **User DSN** tab (only for the current user) or the **System DSN** tab (for every user of the computer), choose **Add**.
3. Select **Cloudera ODBC Driver for Impala** and fill in the host, port (21050 by default for Impala), database and authentication method required by your server.
4. Use **Test** to check the connection, then save the DSN.
5. Start LUCK and select the DSN in the **Select DSN** menu.

### Notes

- Windows stores DSNs in the Registry (`HKEY_CURRENT_USER\Software\ODBC\ODBC.INI` for user DSNs and `HKEY_LOCAL_MACHINE\SOFTWARE\ODBC\ODBC.INI` for system DSNs). LUCK reads them through the ODBC driver manager and does not change them.
- The Microsoft Store (MSIX) version uses the drivers and DSNs installed on the computer in the same way: they are installed and configured outside LUCK.
- A DSN created with the 32-bit administrator (`C:\Windows\SysWOW64\odbcad32.exe`) is not visible to LUCK.

## Linux

### Requirements

1. **unixODBC**, the ODBC driver manager. `pyodbc` needs its library (`libodbc.so.2`).
   - Debian / Ubuntu: `sudo apt install unixodbc`
   - Fedora / RHEL: `sudo dnf install unixODBC`
2. **The Cloudera ODBC Driver for Impala for Linux, 64-bit, version 2.6 or later.** Install the `.deb` or `.rpm` package from Cloudera's website (for example `sudo apt install ./clouderaimpalaodbc_<version>_amd64.deb`). By default it is installed in `/opt/cloudera/impalaodbc`.
3. **The driver registered in unixODBC and a DSN that uses it** (see below).

### Configuring the driver for unixODBC

In the driver's own configuration file, `/opt/cloudera/impalaodbc/lib/64/cloudera.impalaodbc.ini`, set the encoding and the installer library that unixODBC uses:

```ini
[Driver]
DriverManagerEncoding=UTF-16
ODBCInstLib=libodbcinst.so.2
```

Register the driver in `/etc/odbcinst.ini` (this needs administrator rights):

```ini
[Cloudera ODBC Driver for Impala]
Description = Cloudera ODBC Driver for Impala (64-bit)
Driver      = /opt/cloudera/impalaodbc/lib/64/libclouderaimpalaodbc64.so
```

### Creating the DSN

Add the DSN to `~/.odbc.ini` (only for the current user) or `/etc/odbc.ini` (for every user). For example:

```ini
[my_impala]
Description = Impala
Driver      = Cloudera ODBC Driver for Impala
Host        = impala.example.com
Port        = 21050
Database    = default
AuthMech    = 0
```

- `AuthMech = 0` means no authentication. Use the authentication method and options that your server requires, as described in the driver's installation guide.
- If the DSN stores a user name or a password, restrict the file to its owner: `chmod 600 ~/.odbc.ini`.
- `odbcinst -j` shows which `odbcinst.ini` and `odbc.ini` files unixODBC reads.
- `odbcinst -q -s` lists the DSNs that unixODBC (and therefore LUCK) can see.

Start LUCK and select the DSN in the **Select DSN** menu.

### Tested configuration

The Linux steps above were tested on 2026-12-05 on Ubuntu 24.04 running in WSL2 (Windows Subsystem for Linux), with:

- unixODBC 2.3.12 (`unixodbc` package);
- Cloudera ODBC Driver for Impala 2.9.0.1000 (`.deb` package);
- an Impala 3.2.0 test server, with a DSN in `~/.odbc.ini`.

They have not been tested yet on other distributions (`.rpm` packages, Fedora / RHEL) or on a native Linux desktop.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| The **Select DSN** menu only shows `None` | On Linux, unixODBC is not installed or `pyodbc` cannot load `libodbc.so.2`. |
| A DSN created in the ODBC administrator does not appear in LUCK | On Windows, it was created with the 32-bit administrator. On Linux, it is in a file that unixODBC does not read (check `odbcinst -j`). |
| The connection fails right after selecting the DSN | The DSN settings (host, port, authentication) or the server. Test the DSN with the driver's own tools first. On Linux, check the `[Driver]` settings above. |

Connection errors are written to LUCK's debug log (`Luck-Debug.log` in the `Logs` folder of LUCK's user data folder).
