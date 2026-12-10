# Tabs, sessions and history

[Español](ES-Pestanas-sesiones-e-historial)

## Tabs

Each script tab has its own editor, parameters and results. Open one with **File** > **New** (`Ctrl+N`) or **File** > **Open** (`Ctrl+O`), and move between tabs with `Ctrl+PgUp` and `Ctrl+PgDown`. The tooltip of a tab shows its name, the path of its file, whether it is saved, and whether its results are partial or full.

## Sessions

LUCK saves your session while you work: when you run a query, when you change or close a tab, and when you close LUCK. The next time it starts, it opens the same tabs with their text, their parameters and their results.

Sessions are kept in the `Sessions` folder of your user folder (see [Installation](EN-Installation#where-luck-keeps-your-data)). They never leave your computer.

## The Ecosystem tab

The **Ecosystem** tab is always open. It has:

- **Databases**: the databases and tables of the connected DSN. Click a database to open it, and click a table to see its columns in **Table structure**. **Search table** finds a table by name.
- **History**: the last 100 runs, newest first, with their **Type** (**Single** or **Block**), **Time**, **Query** and **Parameters**. Copy a query from it with the menu of its cells.

Right-click the tree for **Copy table**, **Update DB** (reads the tables of one database again), **Update all**, **Expand**, **Expand all**, **Collapse** and **Collapse all**. The tree is built for Impala: with other databases it may stay empty.

## Recording a log

**SQL** > **Start recording** (`Ctrl+L`) asks for a `.log` file and writes into it each query that runs, until **SQL** > **Stop recording**. Each entry has the time, the query with its parameters applied, its state, its duration and its error, if it has one. The file starts with your user name and the DSN, and the entries are written in the language of LUCK.

[Silent mode](EN-Silent-mode) writes the same entries with `--log`.
