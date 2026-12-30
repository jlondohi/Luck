# First steps

[Home](Home) · [Español](ES-Primeros-pasos)

From an installed LUCK to a saved result, in a few minutes. You need LUCK ([Installation](EN-Installation)) and a DSN of your database ([ODBC data sources](EN-ODBC-data-sources)); if your organization gave you a file with its pack, see [its settings](EN-Settings#settings-of-an-organization) too.

## 1. Connect

Open **SQL** > **Select DSN** and choose your data source. The status bar, at the bottom, shows its name when the connection is ready. LUCK remembers it for the next time.

## 2. Write a query and run it

LUCK opens with an empty tab: the editor on the left and the results on the right. Write a query and press `F9`:

```sql
SELECT name, breed, weight_kg
FROM dogs;
```

![The editor with a script, its parameter and the rows of a query](images/en/main-window.png)

End each query with `;` to have several in the same tab: `F9` runs the one where the cursor is, and `F10` runs all of them, one after another ([Block execution](EN-Block-execution)). A query that would change or remove a whole table is asked about before it runs.

## 3. Find your tables

The **Ecosystem** tab has the databases and their tables. Click a table to see its columns. Once LUCK has read them, the editor offers the names of tables and columns while you type.

## 4. Use a parameter

Write a word between braces and LUCK adds a field for it below the editor, so that you can run the query again with another value:

```sql
SELECT name, breed, weight_kg
FROM dogs
WHERE weight_kg >= {min_weight};
```

The value is written as you type it: put the quotes of a text in the script, as in `'{breed}'`. More in [Parameters](EN-Parameters).

## 5. Keep the result

- To take a few cells, select them and press `Ctrl+C`.
- To save every row in a CSV file and open it, press `F5` on the query. `Shift+F5` asks for the place and the format: CSV, Excel, Parquet or NDJSON.

The table shows at most 10,000 rows, but a saved file has them all. More in [Results](EN-Results).

## 6. Put your script in order

A comment that starts with `--#` stands out in the editor, and a number after it gives it a color. A line that starts with `--#-` begins a block, and `Ctrl+Q` and `Ctrl+W` go from one block to another:

```sql
--#- Orders of each dog
--#1 Only the paid ones
SELECT dog_id, SUM(amount) AS total
FROM orders
GROUP BY dog_id;
```

`Ctrl+S` saves the script. If you close LUCK without saving, it keeps your tabs and their results for the next time ([Tabs, sessions and history](EN-Tabs-sessions-and-history)).

## What next

- [Editor and queries](EN-Editor-and-queries): autocompletion, several cursors, templates, scheduled runs and execution plans.
- [Results](EN-Results): filters, comparing two results and SQL over the results.
- [Settings](EN-Settings): language, colors, fonts and shortcuts.
- [Silent mode](EN-Silent-mode): running a script without the window.

---

[← ODBC data sources](EN-ODBC-data-sources) · [Home](Home) · [Editor and queries →](EN-Editor-and-queries)
