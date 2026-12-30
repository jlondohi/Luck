# Troubleshooting and privacy

[Home](Home) · [Español](ES-Solucion-de-problemas-y-privacidad)

## Troubleshooting

**Help** > **Documentation** (`F1`) opens this wiki in the browser, and **Help** > **Report a problem** opens the page where problems are reported. LUCK sends nothing with them.

| Problem | What to check |
|---|---|
| **Select DSN** shows only `None` | On Linux, unixODBC is not installed. See [ODBC data sources](EN-ODBC-data-sources). |
| A DSN does not appear in **Select DSN** | On Windows, it was created with the 32-bit ODBC tool. On Linux, it is in a file that unixODBC does not read: `odbcinst -j` shows which files it reads. |
| The connection fails | The host, port and authentication of the DSN, or the server. Test the DSN with the tools of the driver first, then use **SQL** > **Connect/Reconnect DSN**. |
| A query takes too long | **SQL** > **Stop execution** asks the database to cancel it. If the database does not answer, **SQL** > **Abandon query** lets you keep working with a new connection. |
| The results do not show every row | The results table shows up to the results fetch limit (10,000 rows by default). Save the result with **SQL** > **Query and save** to get every row. See [Results](EN-Results). |
| A query does not run and lists parameters | Those [parameters](EN-Parameters) have no value. |
| Windows blocks `Luck.exe` | The build is not code-signed yet. Make sure it comes from the [releases page](https://github.com/jlondohi/Luck/releases). |
| LUCK does not start on Linux and mentions `GLIBC` | The system is older than the package needs. See the [requirements](EN-Installation#requirements). |
| LUCK does not start on Linux and mentions the `xcb` platform plugin | Qt needs the X11 libraries of the desktop. On Debian and Ubuntu, install `libxcb-cursor0`. |
| LUCK says some settings were restored | A settings file could not be read: LUCK restored its default values and kept a copy of the damaged file. |

### The debug log

LUCK writes what happens, including connection errors, to `Logs/Luck-Debug.log` in your user folder (see [Installation](EN-Installation#where-luck-keeps-your-data)). Start LUCK with `--debug` for more details. LUCK connects with the name of the DSN only, so the log has no passwords from the connection. Attach the relevant part of the log when you [report a problem](https://github.com/jlondohi/Luck/issues), after checking that it has no data of yours that you do not want to share, such as the text of your queries.

## Privacy

- LUCK keeps your settings, sessions, history and logs only on your computer. The only exception is the [session backup](EN-Tabs-sessions-and-history#session-backup), when you choose its folder. It does not collect or send usage data, and it has no telemetry.
- It does not store database credentials: they belong to the DSN and the driver.
- It connects to the internet only to check for a new version on GitHub, when you choose **Help** > **Update** or turn on `update-check-days`.
- The queries run with the permissions of the DSN user. LUCK runs what you write, including statements that change or delete data: keep backups of your databases.

The full text is in the [Privacy Policy and Terms of Use](https://github.com/jlondohi/Luck/blob/main/PRIVACY-POLICY.md).

---

[← Writing a pack for an organization](EN-Writing-a-pack) · [Home](Home) · [Architecture →](EN-Architecture)
