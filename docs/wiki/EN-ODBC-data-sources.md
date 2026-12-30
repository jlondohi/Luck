# ODBC data sources

[Home](Home) · [Español](ES-Origenes-de-datos-ODBC)

LUCK connects only through ODBC data sources (DSNs) that already exist on the computer. It does not install drivers and does not create, change or store DSNs or their credentials: the server, the port, the database and the authentication all come from the DSN.

LUCK is written first for Impala and Hive: its syntax highlighting, its templates and the warnings of the execution plan. The recommended driver is the Cloudera ODBC Driver for Impala, 64-bit, version 2.6 or later. It also works with other databases that have an ODBC driver: the database tree reads them through the catalog of the driver.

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

![The menu of the data sources; each tab has the color of its own](images/en/data-sources.png)

Each script tab has its own DSN, and runs its queries there: the DSN you choose is the one of the tab shown, and a new tab starts on the DSN of the tab shown. When you change tab, the status bar, the checked item of **Select DSN**, the tree of the **Ecosystem** tab and the autocompletion follow the DSN of that tab; the tooltip of a tab shows its DSN. The status bar always shows the DSN of the tab shown, with a square of its color; click it to open **Select DSN**. Each DSN keeps the same color, chosen from the colors of the theme by its name; when the tabs use more than one DSN, each tab shows the square of its DSN, and the tree of the **Ecosystem** tab shows it next to each DSN. Two DSNs can get the same color: the name in the status bar and in the tooltip tells them apart. The tabs on the same DSN share its connection, and LUCK closes the connection of a DSN that no tab uses any more. A query keeps the DSN of its tab while it runs, even if you show another tab; while it runs, the queries of a tab on another DSN have to wait until it ends.

Your organization can give a data source another name and a color, and ask for a confirmation where its data must not change by mistake. Then LUCK asks before running a query that may change it, whatever your settings.

LUCK has no default DSN: on the first start, choose one. It remembers the DSN of each tab with the session, and connects to them the next time it starts.

---

[← Installation](EN-Installation) · [Home](Home) · [First steps →](EN-First-steps)
