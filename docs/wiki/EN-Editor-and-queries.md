# Editor and queries

[Español](ES-Editor-y-consultas)

Each tab of LUCK holds a SQL script: an editor above and its results below. The queries of a script are separated by `;`.

![The editor with a script, its parameter and the rows of a query](images/en/main-window.png)

## Files

| Menu | Shortcut | What it does |
|---|---|---|
| **File** > **New** | `Ctrl+N` | Opens an empty tab |
| **File** > **Open** | `Ctrl+O` | Opens one or more `.sql` files, each in its own tab |
| **File** > **Open in block** | `Ctrl+Shift+O` | Joins several `.sql` files into one script, with a heading line for each file |
| **File** > **Reload** | `Ctrl+R` | Reads the file of the tab again |
| **File** > **Save** | `Ctrl+S` | Saves the script |
| **File** > **Save As** | `Ctrl+Shift+S` | Saves the script in another file |

**Open in block** saves the joined script as `combined_script.sql` in your Downloads folder and opens it.

The files named when LUCK starts open in their own tabs too: `Luck.exe query.sql` on Windows, `./Luck query.sql` on Linux, or a `.sql` file opened with LUCK from the file manager. When LUCK is already running for your user, the new start gives its files to that window, which comes to the front, and ends. The setting `single-instance` ([settings](EN-Settings#other-settings)) turns this off, so that every start opens its own window.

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

Before a query runs, LUCK checks its text for common mistakes. When it finds one, it lists them and asks whether to run the query anyway; the default answer is no. The review follows fixed rules, uses no AI and sends nothing:

| Rule | What it finds |
|---|---|
| `dml-without-where` | An `UPDATE` or `DELETE` without `WHERE`, which changes every row of the table |
| `join-without-condition` | A `JOIN` without `ON` or `USING`, which combines every row with every row (`CROSS JOIN` and `NATURAL JOIN` are not reported) |
| `drop-or-truncate` | A `DROP` or `TRUNCATE`, which removes a table or all its rows |
| `select-star` | A `SELECT *`, which reads every column; off unless you add it |

Quotes and comments are not read, so `'where'` in a text does not count as a `WHERE`. The rules and the question are chosen in the [settings](EN-Settings#other-settings) (`query-review-rules` and `query-review-confirm`), and an administrator can fix them for every user. [Silent mode](EN-Silent-mode) does not review its file.

## Execution plan

**SQL** > **View the execution plan** shows how the database would run the selected text, or the query at the cursor, without running it: LUCK asks it with the `EXPLAIN` of the database (`EXPLAIN QUERY PLAN` in SQLite) on its own connection, so it also works while another query runs. The assistant `Explain` does the same. The plan opens in a window of its own, one line per row, in letters of one width so that its tree keeps its shape; it can be copied, filtered and saved like any result.

Only one query is explained at a time, and not one that already starts with `EXPLAIN`: `EXPLAIN ANALYZE` would run it. Impala and Hive, PostgreSQL, MySQL and MariaDB, and SQLite are supported; the plan of SQL Server and Oracle needs more than one statement, and the file drivers (Access, Excel) have none.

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

With several cursors, what you type is written at every cursor. The usual editing keys also work: `Ctrl+Z` undoes, `Ctrl+Y` redoes, `Ctrl+A` selects everything, and `Ctrl+C`, `Ctrl+X` and `Ctrl+V` copy, cut and paste.

From the third letter of a word, the editor offers a list of words that start with it: `Tab` or `Enter` writes the chosen one, and `Esc` closes the list. The list has the words of `config_autocomplete_list.yaml`, the databases or schemas and the tables of the database tree, and the columns of the tables you described in the tree. A moment after you stop typing, LUCK also reads in the background the columns of the tables of the tree that the query of the cursor reads after `FROM` or `JOIN`, a few at a time and once per data source, so typing never waits for the database.

The style profile may show some keywords in uppercase without changing what you typed. **Edit** > **Convert keywords to uppercase** writes them in uppercase in the text, so that a saved or copied script has them as you see them: in the selection, or in the whole script without one. Strings, comments and parameters are not changed, and `Ctrl+Z` undoes the whole conversion.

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

A block heading is a line that starts with `--#-`. **Open in block** writes one before each file.

## Templates

**SQL** > **Templates** (`F7`) inserts a ready-made piece of SQL at the cursor. The words between braces in a template, such as `{TABLE_NAME}`, are [parameters](EN-Parameters).

A new installation has general templates and assistants (**SQL** > **Assistant**). **SQL** > **Add assistants and templates** > **Impala — ingestion zones** adds the ones of a data lake organized in ingestion zones: tables copied between the zones `{STARTING_ZONE}` and `{END_ZONE}`, and the columns `ingestion_year`, `ingestion_month` and `ingestion_day`. Only the items you do not have are added, so yours are kept, and LUCK shows them after a restart.
