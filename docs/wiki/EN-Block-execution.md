# Block execution

[Home](Home) · [Español](ES-Ejecucion-en-bloque)

**Run all**, **Run selected**, **Run queries above** and **Run query and below** can send several queries at once. They run one after another, as a block, and the results of the tab show a status table instead of rows: one line for each query, with its state, its text, its parameters, its time and its error, if it has one.

![The status table of a block of two queries](images/en/block-status.png)

The block stops at the first query that fails; the following ones do not run. To see the rows of a query, run it alone with **Run query** (`F9`).

## Row assertions

A comment `--#assert` checks the number of rows of the query that follows it, so that a block stops when the data is not as expected:

```sql
--#assert empty
SELECT * FROM load_errors WHERE load_date = '{date}';

--#assert rows >= 1000
SELECT * FROM sales WHERE load_date = '{date}';
```

The conditions are `empty`, `not empty` and `rows` followed by `=`, `!=`, `<`, `<=`, `>` or `>=` and a number. A query may have several assertions, one per line, and all of them must hold. When one does not, the query is marked as failed, its error names the condition and the rows it had, and the block stops as after an error. A query with an assertion must return rows; one that returns none, such as an `INSERT`, fails.

The rows are counted without being kept: the results still show only the first rows (the fetch limit), and **Query and save** does not save the rows of a query whose assertion fails. An assertion that is not written in one of these forms stops the run before any query starts. The same assertions work in [silent mode](EN-Silent-mode).

## The status table menu

Right-click a line of the status table:

| Option | What it does |
|---|---|
| **Go to query** | Shows the tab of the query and puts the cursor at its start, even if the script was edited since |
| **Stop the execution** | Asks the database to cancel the query that is running |
| **Abandon the execution** | Stops waiting for the block and opens a new connection |
| **Run the previous ones again** | Runs again the queries above this line |
| **Run this one again** | Runs again the query of this line |
| **Run this one and the following ones** | Runs again this query and every one below it |

The queries run again with the text and the parameters that the status table keeps, so editing the script does not change them. Their lines go back to waiting in the same table, and the other lines keep their result. While the block is running, the queries you choose are added to the end of it.

If the status table has a single line, running it again shows its rows instead of the table.

The status table only has the menu above: it cannot be copied, sorted or filtered like a table of rows, except for **Copy column** on a column name, and **Copy row** and **Copy row with header** on a row number.

## Logging a block

**SQL** > **Start recording** (`Ctrl+L`) writes each query you run, with its parameters applied, its state, its time and its error, to a log file of your choice, until **SQL** > **Stop recording**. See [Tabs, sessions and history](EN-Tabs-sessions-and-history).

---

[← Results](EN-Results) · [Home](Home) · [Tabs, sessions and history →](EN-Tabs-sessions-and-history)
