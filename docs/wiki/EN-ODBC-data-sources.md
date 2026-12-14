# ODBC data sources

[Español](ES-Origenes-de-datos-ODBC)

LUCK connects only through ODBC data sources (DSNs) that already exist on the computer. It does not install drivers and does not create, change or store DSNs or their credentials: the server, the port, the database and the authentication all come from the DSN.

LUCK is written for Impala/Hive (syntax highlighting and the templates). The database tree also reads other databases, through the catalog of their ODBC driver. The recommended driver is the Cloudera ODBC Driver for Impala, 64-bit, version 2.6 or later. Other ODBC drivers may connect, but the database features assume Impala.

The complete steps are in [ODBC requirements](https://github.com/jlondohi/Luck/blob/main/docs/ODBC_REQUIREMENTS.md).

## Windows

1. Install the 64-bit Cloudera ODBC Driver for Impala.
2. Open "ODBC Data Sources (64-bit)". A DSN created with the 32-bit tool is not visible to LUCK.
3. Add a user DSN (only for you) or a system DSN (for every user of the computer) with that driver, fill in the host, port and authentication of your server, test it and save it.

## Linux

1. Install unixODBC: `sudo apt install unixodbc` on Debian and Ubuntu, `sudo dnf install unixODBC` on Fedora and RHEL.
2. Install the Cloudera ODBC Driver for Impala for Linux and register it in `/etc/odbcinst.ini`.
3. Add the DSN to `~/.odbc.ini` (only for you) or `/etc/odbc.ini` (for every user). If it stores a user name or a password, protect the file with `chmod 600 ~/.odbc.ini`.

`odbcinst -q -s` lists the DSNs that LUCK can see.

## Connecting from LUCK

1. Choose the DSN in **SQL** > **Select DSN**. LUCK connects to it, and the status bar shows the connection.
2. If the connection drops, use **SQL** > **Connect/Reconnect DSN**.

LUCK has no default DSN: on the first start, choose one. It remembers the last DSN you chose and connects to it the next time it starts.
