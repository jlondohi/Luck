# Editor and queries

[Home](Home) · [Español](ES-Editor-y-consultas)

Each tab of LUCK holds a SQL script: an editor on the left, with its parameters below, and its results on the right. The queries of a script are separated by `;`.

![The editor with a script, its parameter and the rows of a query](images/en/main-window.png)

## Files

| Menu | Shortcut | What it does |
|---|---|---|
| **File** > **New** | `Ctrl+N` | Opens an empty tab |
| **File** > **Open** | `Ctrl+O` | Opens one or more `.sql` files, each in its own tab |
| **File** > **Open in block** | `Ctrl+Shift+O` | Joins several `.sql` files into one script, with a heading line for each file |
| **File** > **Reload** | `Ctrl+R` | Reads the file of the tab again. If the tab has changes that are not saved, LUCK asks first |
| **File** > **Save** | `Ctrl+S` | Saves the script |
| **File** > **Save As** | `Ctrl+Shift+S` | Saves the script in another file |

**Open in block** saves the joined script as `combined_script.sql` in your Downloads folder and opens it.

You can also drop files on the window of LUCK: one opens in its tab, and with several LUCK asks whether to join them in one script. The files named when LUCK starts open in their own tabs too: `Luck.exe query.sql` on Windows, `./Luck query.sql` on Linux, or a `.sql` file opened with LUCK from the file manager. When LUCK is already running for your user, the new start gives its files to that window, which comes to the front, and ends. The setting `single-instance` ([settings](EN-Settings#other-settings)) turns this off, so that every start opens its own window.

## Running queries

LUCK must be connected to a DSN first (see [ODBC data sources](EN-ODBC-data-sources)).

| Menu | Shortcut | What it runs |
|---|---|---|
| **SQL** > **Run query** | `F9` | The query where the cursor is |
| **SQL** > **Run selected** | | The selected text |
| **SQL** > **Run all** | `F10` | Every query of the script, in order |
| **SQL** > **Run queries above** | | The queries before the cursor |
| **SQL** > **Run query and below** | | The query at the cursor and the following ones |

Comments (`--` and `/* */`) are removed before a query runs, and a `;` inside quotes or comments does not split it. Optimizer hints are the exception: a comment whose text starts with `+` (`/* +SHUFFLE */`, `/*+ BROADCAST(t) */`, `-- +NOSHUFFLE`) reaches the database as it is, so that engines such as Impala, Hive or Spark can use it. **Run all** asks for confirmation first. A single query shows its rows in the results. Several queries run as a block: see [Block execution](EN-Block-execution).

The way LUCK finds comments, quotes and the end of each query was designed for Impala, Hive and MySQL. In other databases, some scripts are split differently than the database would read them:

- Inside quotes, a backslash always escapes the next character. In SQL Server, Oracle or PostgreSQL, a text that ends with a backslash, such as `'C:\'`, then does not close, and the rest of the script becomes one query. Write that text another way, for example with the function of your database that returns a character from its code.
- A function body between `$$` (PostgreSQL) is split at each `;` inside it.
- A block comment inside another one ends at the first `*/`.
- A comment that starts with `#` (MySQL) is not removed, and a `;` inside it splits the query.
- `GO` (SQL Server) does not separate queries: end each query with `;`.

While a query runs:

- **SQL** > **Stop execution** asks the database to cancel it.
- **SQL** > **Abandon query** stops waiting for it and opens a new connection, so you can keep working while the old query ends on the server.

If you close LUCK while a query runs, it asks whether to **Keep working**, **Cancel the query and close** or **Close without waiting**.

## Review before running

![The question about a DELETE without WHERE and a JOIN without condition](images/en/review.png)

Before a query runs, LUCK checks its text for common mistakes. When it finds one, it lists them and asks whether to run the query anyway; the default answer is no. The review follows fixed rules, uses no AI and sends nothing:

| Rule | What it finds |
|---|---|
| `dml-without-where` | An `UPDATE` or `DELETE` without `WHERE`, which changes every row of the table |
| `join-without-condition` | A `JOIN` without `ON` or `USING`, which combines every row with every row (`CROSS JOIN` and `NATURAL JOIN` are not reported) |
| `drop-or-truncate` | A `DROP` or `TRUNCATE`, which removes a table or all its rows |
| `select-star` | A `SELECT *`, which reads every column; off unless you add it |

Quotes and comments are not read, so `'where'` in a text does not count as a `WHERE`. The rules and the question are chosen in the [settings](EN-Settings#other-settings) (`query-review-rules` and `query-review-confirm`), and an administrator can fix them for every user. [Silent mode](EN-Silent-mode) does not review its file.

## Scheduling a run

![The dialog of a scheduled run](images/en/schedule.png)

**SQL** > **Schedule run...** runs the query of the cursor, the selection or the whole script later, at a date and time you choose; the dialog says how long is left, and a time that has passed can be corrected. Everything is taken when you schedule it: the queries, their parameters, their `--#assert` conditions and the data source, and the review before running asks its questions then. Later changes of the tab do not change the run. LUCK must be connected to schedule a run.

At its time, the run starts in its tab, and its results arrive there as in a normal run. If another query is running then, it waits until that query ends. It does not run, and LUCK tells you why, when there is no connection or the connected data source is not the one it was scheduled on. If its time passed while the computer was asleep, LUCK asks whether to run it now.

The dialog also asks for the number of attempts and the minutes between them. When a query of the run fails, LUCK waits those minutes and tries again from the failed query on: the queries that already ran are not repeated. It stops at the first attempt without failure, or after the last attempt. A run that you stop or abandon is not tried again, and a retry with no connection, or with another data source connected, counts as a failed attempt. Retrying a statement that changes data (`INSERT`, `UPDATE`, `DELETE`...) may repeat its effect. The most attempts are set by `schedule-max-attempts` (3 by default; see [Settings](EN-Settings#other-settings)).

Every scheduled run keeps a log, from the moment you schedule it, so that you can see later what happened even if nobody was there: a file named "Luck Schedule-" followed by the date and time it was scheduled and the number of the run, in the downloads folder of LUCK. If that folder cannot be written, the log goes to the temporary folder of the system. The log follows the format of [a recorded log](EN-Tabs-sessions-and-history#recording-a-log): it starts with the user, the data source (by its name, never a password), the tab, the scheduled time and the retries, if any; then each attempt, with the time when it started and the text, status, error and time of each query; then how many queries did not run (or their text, when the run never started); and at the end, how the run ended: finished, failed, stopped, cancelled (by you, or because its tab was closed), not run, missed, or LUCK closed. It is written as the run goes, so it keeps what happened even if LUCK closes. When the run ends, the status bar says where its log is, and in the list of scheduled runs each row shows it when you rest the mouse on it. If no folder can be written, the run goes on without a log and the status bar says so.

**SQL** > **Scheduled runs** lists the runs of the session with their time, tab, queries, attempt and state; **Cancel run** cancels the selected one. The runs live in LUCK: closing their tab, or LUCK, asks first, and cancels them. An administrator can turn the feature off (`schedule-enabled`, see [Settings](EN-Settings#other-settings)).

![The list of the scheduled runs](images/en/scheduled-runs.png)

## Execution plan

![The execution plan of a query in its own window](images/en/execution-plan.png)

**SQL** > **View the execution plan** shows how the database would run the selected text, or the query at the cursor, without running it: LUCK asks it with the `EXPLAIN` of the database (`EXPLAIN QUERY PLAN` in SQLite) on its own connection, so it also works while another query runs. The assistant `Explain` does the same. The plan opens in a window of its own, one line per row, in letters of one width so that its tree keeps its shape; it can be copied and filtered like any result.

The [parameters](EN-Parameters) of the query take their values, as in a run. Only one query is explained at a time, and not one that already starts with `EXPLAIN`: `EXPLAIN ANALYZE` would run it. Impala and Hive, PostgreSQL, MySQL and MariaDB, and SQLite are supported; the plan of SQL Server and Oracle needs more than one statement, and the file drivers (Access, Excel) have none.

With Impala, the first lines warn of the usual causes of a slow query: a table without statistics (`COMPUTE STATS` computes them), a scan that reads every partition of a partitioned table, and a join that sends one side to every node (`BROADCAST`).

## Editing

| Menu | Shortcut |
|---|---|
| **Edit** > **Search** | `Ctrl+F` |
| **Edit** > **Replace** | `Ctrl+H` |
| **Edit** > **Comment/Uncomment** | `Ctrl+}` |
| **Edit** > **Insert super comment** | `Ctrl+Shift+}` |
| **Edit** > **Convert keywords to uppercase** | |
| **Selection** > **Sel. up to previous query** | `Ctrl+Shift+Up` |
| **Selection** > **Sel. until next query** | `Ctrl+Shift+Down` |
| **Selection** > **Sel. sig. occurrence** | `Ctrl+D` |
| **Selection** > **Add cursor to end of lines** | `Ctrl+I` |
| **Selection** > **Add cursor to start of lines** | `Ctrl+Shift+I` |
| **Selection** > **Add cursor up** | `Ctrl+Alt+Up` |
| **Selection** > **Add cursor down** | `Ctrl+Alt+Down` |
| **View** > **Word wrap** | `Alt+Z` |

The usual editing keys also work: `Ctrl+Z` undoes, `Ctrl+Y` redoes, `Ctrl+A` selects everything, and `Ctrl+C`, `Ctrl+X` and `Ctrl+V` copy, cut and paste.

From the third letter of a word, the editor offers a list of words that start with it: `Tab` or `Enter` writes the chosen one, and `Esc` closes the list. The list has the words of `config_autocomplete_list.yaml`, the databases or schemas and the tables of the database tree, and the columns of the tables you described in the tree. A moment after you stop typing, LUCK also reads in the background the columns of the tables of the tree that the query of the cursor names: after `FROM` (also the tables of its list, separated by commas), `JOIN`, `UPDATE`, `INSERT INTO`, `MERGE INTO` and `USING`, with one, two or three parts (`catalog.schema.table`), plain, in quotes or in brackets (`[dbo].[table]`). It reads a few at a time, and the rest when those are answered, without you writing again, once per data source, so typing never waits for the database. What you ask yourself, such as the columns of a table of the tree or an execution plan, goes before these readings.

After a name and a dot, the list shows only what that name names, as soon as the dot is written and without the three letters: after the alias of a table of the query (`p.` in `SELECT p.total FROM ventas.pedidos p`, also when the alias is written after the cursor) or after the name of one of its tables, the columns of that table; after a database or schema of the tree (`ventas.`), its tables. The letters you write after the dot filter the list. Columns that LUCK does not know yet are read at once and appear when they arrive. A name that is in several databases shows the columns of all of them; a name that LUCK cannot find keeps the usual list. Subqueries and `WITH` queries are not looked into.

![The columns of a table after its alias and a dot](images/en/autocompletion.png)

The style profile may show some keywords in uppercase without changing what you typed. **Edit** > **Convert keywords to uppercase** writes them in uppercase in the text, so that a saved or copied script has them as you see them: in the selection, or in the whole script without one. Strings, comments and parameters are not changed, and `Ctrl+Z` undoes the whole conversion.

## Searching

**Edit** > **Search** (`Ctrl+F`) opens a small window over the editor, with the selected text already written. The arrows, or `Enter` in the first field, go to the next or the previous place, and start again at the other end. **Edit** > **Replace** (`Ctrl+H`), or the double arrow of the window, shows the second field: its first button replaces the place selected and goes to the next one, and the second one replaces them all, which `Ctrl+Z` undoes at once.

![The search window with its replacement, and the places found](images/en/search.png)

The search does not tell uppercase from lowercase, and also finds the text inside a longer word.

## Several cursors

With several cursors, you write the same in several places at once. Hold `Ctrl` and click to add a cursor, or to remove the one that is there. The menu **Selection** adds them too: at the ends of the selected lines, above, below, or at the next place with the same text (`Ctrl+D`). `Esc`, or a click, ends them.

## Comments and blocks

| Line that starts with | In the editor |
|---|---|
| `--` | A normal comment |
| `--#` | A comment that stands out |
| `--#1`, `--#2`... | One with a color for each number |
| `--#-` | The heading of a block: `Ctrl+Q` and `Ctrl+W` go from one to another |

**Edit** > **Comment/Uncomment** (`Ctrl+}`) puts `--` in the selected lines or removes it, and **Edit** > **Insert super comment** (`Ctrl+Shift+}`) writes `--#`. For the database they are all comments, except `--#assert`, which [checks the rows](EN-Block-execution#row-assertions).

## Moving around

| Menu | Shortcut | Moves to |
|---|---|---|
| **Go** > **Go to line, column** | `Ctrl+G` | A line, such as `12`, or a line and a column, such as `12,4` for the fourth character of line 12 |
| **Go** > **Previous query** | `Ctrl+Up` | The previous `;` |
| **Go** > **Next query** | `Ctrl+Down` | The next `;` |
| **Go** > **Previous block** | `Ctrl+Q` | The previous block heading |
| **Go** > **Next block** | `Ctrl+W` | The next block heading |
| **Go** > **Previous tab** | `Ctrl+PgUp` | The tab on the left |
| **Go** > **Next tab** | `Ctrl+PgDown` | The tab on the right |

**Go to start** and **Go to end**, in the same menu, go to the ends of the script, like `Ctrl+Home` and `Ctrl+End`.

A block heading is a line that starts with `--#-`. **Open in block** writes one before each file.

## Assistants

The right button of the mouse on the editor opens the menu of the assistants, the same of **SQL** > **Assistant** (`F8`). It has the actions that run queries and, below, one for each assistant. An assistant works on the word where the cursor is: put it on the name of a table, such as `sales.orders`, and choose one.

| Assistant | What it does |
|---|---|
| Count, Select limit, Select all | Runs a `SELECT` on the table: how many rows, the first 50, or all of them |
| Copy columns | Copies the names of the columns, separated by commas |
| Describe | Shows the columns and their types |
| Explain | Shows the [execution plan](#execution-plan) of the query of the cursor |
| Count by ingestion | Counts the rows by the date columns of the table |
| Count by {input} | Counts the rows by a column, whose name it asks for |
| Compute stats, Compute incremental stats, Describe extended, Describe formatted, Show create table, Show partitions, Show table stats, Show databases, Show tables of database | Runs that statement of Impala and Hive |

The ones of the last row, and some of your organization, only work in the databases that have those statements. The tree of the **Ecosystem** tab has the assistants that only read in the menu of each table, and shows their answer there.

The assistants are in the file **Assistants** of **Settings** > **Edit settings**: `{table}` is the word of the cursor, and LUCK asks for the value of any other [parameter](EN-Parameters), such as `{input}`, unless the tab already has it. Change them, remove them or add yours.

## Templates

**SQL** > **Templates** (`F7`) inserts a ready-made piece of SQL at the cursor. The words between braces in a template, such as `{TABLE_NAME}`, are [parameters](EN-Parameters).

LUCK comes with templates and assistants (**SQL** > **Assistant**). The ones for a data lake whose tables have the columns `ingestion_year`, `ingestion_month` and `ingestion_day`, with their autocompletion words, are in its default pack. If you do not need them, uncheck **Settings** > **Default assistants and templates**: they go away when LUCK restarts, and the ones you added or changed stay. You can also remove only some of them in **Settings** > **Edit settings**.

---

[← First steps](EN-First-steps) · [Home](Home) · [Parameters →](EN-Parameters)
