# Results

[Home](Home) · [Español](ES-Resultados)

The rows of a query appear in the results table of its tab, to the right of the editor.

## How many rows are shown

To keep LUCK fast, the results table shows at most 10,000 rows. The tooltip of the tab says whether the table holds a **Partial result** or the **Full result**. Change the limit in **Settings** > **Set results fetch limit**; it applies from the next query. To get every row, save the result to a file (see [Saving results](#saving-results)).

## Long numbers

A number that does not fit its column is shortened without losing its size or its decimals: LUCK keeps its sign, its decimal point, its exponent, the first and last digits of its integer part and its first decimals, and marks the digits left out with `…`. For example, `0.023424234878801023` is shown as `0.0234242…` and `5321662823697237632.923723878` as `532…632.923…`. Widen the column to see more digits; the tooltip of the cell and the copies always give the whole number.

Decimal columns (`DECIMAL` or `NUMERIC`) are aligned and colored like the other numbers with decimals. When their scale is larger than 4, such as `DECIMAL(38, 15)`, each value is shown without the zeros after its last decimal: `1.500000000000000` is shown as `1.5` and a zero as `0`. A scale of 4 or less is shown as the database defines it, such as `1500.50`. The value does not change: the tooltip of the cell, the copies, the saved files, sorting and filters use the exact value. The tooltip of the header of every column gives its type, such as `Decimal(38, 15)` or `Float64`, so you can tell an exact decimal from an approximate float.

### Numbers kept as text

A decimal column can hold at most 38 digits between its integer part and its decimals. When a query returns longer decimals, or `NaN` or infinity, LUCK keeps that column as the exact text of its numbers instead of losing digits or failing: the header of the column shows a warning icon, and its tooltip says why; the status bar says how many columns were kept as text when the query ends. Their values are shown, copied and saved exactly, and they are shortened like numbers, but they are sorted and filtered as texts.

A `NaN` or an infinity of a PostgreSQL `numeric` column cannot be read by the ODBC library of LUCK: the query fails with a message that names the numeric columns of the result. LUCK does not change the query. To see the rows, convert those columns in the query, for example `CAST(amount AS VARCHAR)`.

## The window of a cell

A double click on a cell shows its whole text in a small window, from which you can copy a part, or all of it with its button. It closes when the mouse leaves it, or with `Esc`; the pin keeps it open, and then closes it. The error of a query opens in the same way.

## Sum and average

Select several cells and the status bar shows how many they are, with the **Sum** and the **Average** of their numbers, rounded to two decimals (a very small one keeps its first digits, so that it does not look like zero). Empty cells, texts and dates are ignored. In a partial result, only the rows shown count.

## Copying

Select cells and press `Ctrl+C` to copy them as text separated by tabs, ready to paste in a spreadsheet. When whole rows or columns are selected, the column names are copied too.

Right-click a cell:

| Option | What it copies |
|---|---|
| **Copy value** | The selected cells |
| **Copy value with header** | The selected cells and their column names |
| **Copy as filter** | A SQL condition for the selected values, such as `region = 'North'` or `year IN (2025, 2026)`, ready for a `WHERE` |
| **Copy full table** | Every row, with the column names |

Right-click a row number for **Copy row** and **Copy row with header**.

**Profile the results**, at the end of the same menu, opens a window with one row per column of the results as they are shown (with their filters): its **Type**, **Rows**, **Nulls** and **% nulls**, the **Distinct** values, the **Minimum** and **Maximum**, the five **Most frequent values** with their counts, and a **Histogram** of the numbers in eight ranges of equal width. When the result is partial (more rows than the fetch limit), the profile describes only the rows fetched, and its title says how many.

![The profile of a result, with a row for each column](images/en/profile.png)

**Compare with another result**, in the same menu, compares the results with those of another tab or of a copy window, for example a copy made before you changed a query. Choose the other result, then write the key columns that identify a row, separated by commas (the first common column is proposed). A window lists the differences: the rows **removed** (only in the other result), the rows **added** (only in this one) and, for each **changed** row, one line per changed column with its value in each result. Two empty values are equal. Its title sums up the added, removed, changed and unchanged rows, and names the columns that are only in one of the results, which are not compared. A key that is missing in a result or repeated in it is reported. Both results are compared as they are shown (with their filters); when one is partial, only its fetched rows are compared, and the title says so.

![The differences between two results: a removed row and a changed one](images/en/compare.png)

## SQL over the results

**SQL** > **Query the results** runs the selected text, or the query at the cursor, over the results already fetched, on your computer: nothing is sent to the data source. Each result of a tab or of a copy window is a table named after its title, in lowercase, with `_` instead of spaces and symbols and without accents (`Script1` is `script1`, `Ñandú (copy)` is `nandu_copy`; a title that starts with a digit or is an SQL word gets `t_` in front, and a repeated one a number: `script1_2`). The names appear in the title of the window, and in the message when the query cannot run.

```sql
SELECT d.name, a.age
FROM script1 d
JOIN copy_of_script1 a ON a.id = d.id
```

![The rows of a query over the results of a tab](images/en/local-sql.png)

The rows open in an independent window, like a copy of results. The SQL is the one of polars, not the one of your database, so some functions differ; only one query that reads (`SELECT` or `WITH`) runs at a time, and parameters are not replaced. `read_csv('C:/data/file.csv')` and `read_parquet(...)` read local files in the same query. A partial result is queried on its fetched rows, and the title says so.

## Sorting and filtering

Right-click a column name:

![The menu of a column of texts, with its filters](images/en/filters.png)

| Option | What it does |
|---|---|
| **Copy column** | Copies the column name and its values |
| **Sort ascending** / **Sort descending** | Sorts the rows by the column |
| **Number filters** | Keeps the rows whose number is equal or not equal to a value, greater or less than it, between two values, in the top ten, or above or below the average |
| **Text filters** | Keeps the rows whose text is equal or not equal to a value, starts or ends with it, or contains it or not |
| **Restore original table** | Removes the sorting and the filters |

Sorting and filtering change only what you see: the query does not run again. The status table of a [block execution](EN-Block-execution) cannot be sorted or filtered.

## Saving results

| Menu | Shortcut | What it does |
|---|---|---|
| **SQL** > **Query and save** | `F5` | Runs the query at the cursor and saves all its rows as a CSV file in your Downloads folder, then opens it |
| **SQL** > **Query and save as** | `Shift+F5` | Runs the query at the cursor and asks where to save all its rows: CSV separated by commas, semicolons or pipes, Excel, Parquet or NDJSON |

These commands always save every row, whatever the limit of the results table. The CSV of **Query and save** is separated by `;` where the decimal separator of the system is a comma, and by `,` otherwise; since it opens at once, usually in Excel, a text that starts with `=`, `+`, `-`, `@` or a tab gets a `'` in front, so that Excel shows it instead of running it as a formula (a text that is a number, such as `-5`, does not change). **Query and save as** and the [silent mode](EN-Silent-mode) keep the texts as they are. In Excel, numbers, dates and times keep their type, and a text stays a text even when it starts with `=`. Excel keeps 15 digits of each number: a column of whole numbers or decimals with a longer value, such as an identifier of 19 digits, is written as text, so that no digit is lost. Parquet keeps the type of every column, for tools such as Polars, pandas, Spark or DuckDB. NDJSON writes one JSON object per row; dates are written as text, and decimals too, so that no digit is lost. A typed extension (`.csv`, `.xlsx`, `.parquet` or `.ndjson`) decides the type of the file; otherwise the type chosen in the dialog does. Excel holds about one million rows: a larger result is saved as CSV instead, next to the name you chose. If you cancel the dialog, the file is saved in your Downloads folder.

The file is written in the background: the pointer shows that LUCK is busy, but you can keep working, and a message tells you when the file is saved (**Query and save** opens it instead). If you close LUCK before, it waits until the file is complete.

The **Open downloads folder** button of the title bar opens that folder.

## Buttons of the title bar

![A copy of the results in its own window, with its note](images/en/results-copy.png)

| Button | What it does |
|---|---|
| **Copy the results to a separate window** | Opens a copy of the current results in their own window, with a note to remember what they are. **Keep this window above LUCK** pins it over the main window. The copy stays while you run other queries. |
| **Show the results in a separate window** | Moves the results of every tab to a second window, for example on another screen. It always shows the results of the current tab. **Collapse**, in either window, brings them back. |
| **Expand** / **Collapse** (`F12`) | Gives the whole window to the results, or restores the editor |
| **Highlight** / **Normalize** (`F11`) | Shows the results with light colors for a moment, or returns to your style profile |
| **Basic mode** / **Styled mode** | Shows the cells plain or with the colors of their type |

---

[← Parameters](EN-Parameters) · [Home](Home) · [Block execution →](EN-Block-execution)
