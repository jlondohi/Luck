# Parameters

[Español](ES-Parametros)

A parameter is a word between braces in a script, such as `{year}`. Before a query runs, LUCK replaces each parameter with its value. A script can then run again with other values without editing it:

```sql
SELECT *
FROM sales
WHERE year = {year} AND region = '{region}';
```

## Giving values

When you write a parameter, LUCK adds a field for it to the parameter panel of the tab. Write its value there: `2026` for `{year}` and `North` for `{region}`, and the query runs as `WHERE year = 2026 AND region = 'North'`. The value is written exactly as you type it, so quotes go in the script, as in the example, or in the value.

![The parameter panel below the editor, with the value of {min_weight}](images/en/parameters.png)

If a parameter of the query has no value, LUCK does not run the query and lists the parameters that are missing.

Each tab remembers the values of its parameters: if you delete a parameter from the script and write it again, its field starts with its last value.

## Values are text

LUCK writes each value in the query as it is, without adding or escaping quotes:

- A value with a quote breaks the text that contains it: for `'{name}'`, the value `O'Brien` gives `'O'Brien'`. Write the quote twice (`O''Brien`).
- A value with `;` or `--` does not split the query, since LUCK splits the script before it writes the values, but it reaches the database inside the query, which may read it as the end of a statement or the start of a comment.

Check the values that come from a parameter file or from the clipboard before you run the query.

## The parameter panel

Right-click the panel for these options:

| Option | What it does |
|---|---|
| **Copy parameters** | Copies the parameters and their values to the clipboard, as a JSON object |
| **Paste parameters** | Fills the fields from a JSON object in the clipboard, such as one copied from another tab |
| **Delete parameters** | Clears the values of the panel and the remembered values |
| **Clear memory** | Forgets the remembered values and keeps the current ones |
| **Open parameters** | Loads the values from a parameter file |
| **Save parameters** | Saves the values to the parameter file of the tab |
| **Save parameters as** | Saves the values to another parameter file |

## Parameter files

The values of a script can be kept in a parameter file (`.sqlp`), next to the script, and loaded again later.

| Menu | What it does |
|---|---|
| **File** > **Open parameters** | Loads a parameter file into the current tab |
| **File** > **Open parameters in block** | Loads several parameter files at once |
| **File** > **Save parameters** | Saves the values of the tab |
| **File** > **Save parameters as** | Saves the values of the tab in another file |

## In silent mode

[Silent mode](EN-Silent-mode) takes the values as a JSON object: `--params "{\"year\": 2026}"` replaces `{year}`.
