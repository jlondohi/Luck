# Tabs, sessions and history

[Español](ES-Pestanas-sesiones-e-historial)

## Tabs

Each script tab has its own editor, parameters and results. Open one with **File** > **New** (`Ctrl+N`) or **File** > **Open** (`Ctrl+O`), and move between tabs with `Ctrl+PgUp` and `Ctrl+PgDown`. The tooltip of a tab shows its name, the path of its file, whether it is saved, and whether its results are partial or full. Closing a tab frees the memory of its text and its results; when you close the last script tab, LUCK opens a new empty one.

## Sessions

LUCK saves your session while you work: when you run a query, when you change or close a tab, and when you close LUCK. The next time it starts, it opens the same tabs with their text, their parameters and their results.

Sessions are kept in the `Sessions` folder of your user folder (see [Installation](EN-Installation#where-luck-keeps-your-data)). They stay on your computer, unless you choose a backup folder.

### Session backup

LUCK can also keep a backup copy of your session in a folder you choose, such as a network or cloud drive, so that you can recover your tabs if your computer fails.

- **File** > **Session backup** > **Choose backup folder...** selects the folder. LUCK refuses a folder where it cannot write, and copies the session at once. If the folder already has a copy (to recover it on another computer, for example), LUCK first asks whether to restore it or to replace it. From then on, it updates the copy each time it saves the session.
- **File** > **Session backup** > **Stop backup** stops the copies. The last copy stays in its folder.
- **File** > **Session backup** > **Restore session from backup...** shows the time of the copy and, if you confirm, restarts LUCK with it. The session it replaces is kept as `session_previous.json` in the `Sessions` folder.

The copy is the file `luck_session_backup.json`, with the text, the parameters and the state of your tabs. The results are not copied: a restored tab whose result is not on your computer opens without it. If the folder is not available (a disconnected drive, for example), your session is still saved on your computer, LUCK tells you once in the status bar, and it tries again at the next save. Keeping the folder safe is up to you: anyone who can read it can read your queries.

## The Ecosystem tab

The **Ecosystem** tab is always open. It has:

- **Databases**: the databases and tables of the connected DSN. Click a database to open it, and click a table to see its columns in **Table structure**. **Search table** finds a table by name.
- **History**: the last 100 statements run (the setting `history-rows`), newest first, with their **Type** (**Single** or **Block**), **Time**, **Query**, **Parameters**, **DSN**, **Seconds**, **Status** and **Rows** (the rows of the result, empty when the statement returns none or its rows are not downloaded, as in a block). The rows saved by versions before 1.3.0 have the last four columns empty. **Filter the history** shows only the rows that contain its text in any column, in any letter case. Copy a query from it with the menu of its cells.

Right-click the tree for **Copy table**, **Update DB** (reads the tables of one database again), **Update all**, **Expand**, **Expand all**, **Collapse** and **Collapse all**. With Impala and Hive, the tree shows the databases and reads them with `SHOW DATABASES`, `SHOW TABLES` and `DESCRIBE`. With any other database it shows the schemas, read from the catalog of the ODBC driver: tables and views, without the system tables. A database without schemas, such as SQLite, shows its tables under `main`. A file read as a database (Access, Excel) shows its file name, and the sheets of an Excel workbook appear as tables (`dogs$`). **Copy table** copies the name that a query uses: `database.table`, or for a file the table alone, between brackets when it has spaces or symbols (`[dogs$]`, `[my owners]`).

## Recording a log

**SQL** > **Start recording** (`Ctrl+L`) asks for a `.log` file and writes into it each query that runs, until **SQL** > **Stop recording**. Each entry has the time, the query with its parameters applied, its state, its duration and its error, if it has one. The file starts with your user name and the DSN, and the entries are written in the language of LUCK.

[Silent mode](EN-Silent-mode) writes the same entries with `--log`.
