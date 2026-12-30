# Parameters

[Home](Home) · [Español](ES-Parametros)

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

Check the values that come from a parameter file or from the clipboard before you run the query, or use typed parameters.

## Typed parameters

A parameter can say its type after a colon: `{region:str}`. LUCK then checks its value and writes it in the form the type needs, so the quotes are not written in the script:

```sql
SELECT *
FROM sales
WHERE region = {region:str}
  AND store_id IN ({stores:numlist})
  AND sale_date >= {since:date=today-7};
```

| Type | Value in the field | Written in the query |
|---|---|---|
| `str` | `O'Brien` | `'O''Brien'`: between quotes, with its quotes written twice |
| `num` | `42` or `-3.5` | `42`, `-3.5`; a value that is not a number is an error |
| `list` | `North, South` (commas or one per line) | `'North', 'South'` |
| `numlist` | `1, 2, 3` | `1, 2, 3`; every item must be a number |
| `date` | `2026-12-31`, `today`, `today-7` or `today+1` | `'2026-12-31'`; `today` is the day the query runs |

A default value goes after `=`: `{since:date=today-7}`. While its field is empty, the field shows the default and the query uses it. A typed parameter without a value and without a default is missing, as any other parameter.

If a value does not fit its type, LUCK does not run the query and names the parameter and its value.

Write the quotes and the backslashes of a `str` or `list` value once, as they are: LUCK writes them as your database needs. Impala, Hive, Spark and MySQL may read a backslash as an escape, depending on the connection, so LUCK asks them first with a small query (`SELECT length('a\\b')`). If LUCK does not know how the database reads a backslash, it does not run a query whose value has one, because it could change the query.

Only these five types are read: a placeholder such as `{12:30}` or `{name:other}` is an ordinary parameter, and its value is written as it is. `{region}` and `{region:str}` are two different fields.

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

You can also drop a parameter file on the panel; several are joined.

## In silent mode

[Silent mode](EN-Silent-mode) takes the values as a JSON object: `--params "{\"year\": 2026}"` replaces `{year}`. A typed parameter takes the value of its name: `{\"region\": \"North\"}` fills `{region:str}`, and without one it takes its default. A value that does not fit its type runs nothing and ends with code 2.

---

[← Editor and queries](EN-Editor-and-queries) · [Home](Home) · [Results →](EN-Results)
