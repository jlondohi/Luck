# Silent mode

[Home](Home) · [Español](ES-Modo-silencioso)

Silent mode runs a `.sql` file without opening the window: for example from a script, the Windows Task Scheduler or `cron`. It runs the statements of the file in order, as **Run all** does, and stops at the first one that fails.

## Running a file

Windows:

```
Luck-cli.exe --silent --path C:\scripts\load.sql --dsn MY_DSN --output C:\exports --log C:\exports\load.log
```

Linux:

```
./Luck --silent --path ~/scripts/load.sql --dsn MY_DSN --output ~/exports --log ~/exports/load.log
```

| Option | What it does |
|---|---|
| `-s`, `--silent` | Runs without the window |
| `-p`, `--path` | The `.sql` file to run (required) |
| `--dsn` | The ODBC data source to run it on (required) |
| `-j`, `--params` | The [parameters](EN-Parameters), as a JSON object |
| `--params-file` | A [parameter file](EN-Parameters#parameter-files) (`.sqlp`) with the values of the parameters |
| `-o`, `--output` | A folder where each query that returns rows is saved as a CSV file |
| `--format` | The format of the files saved in `--output`: `csv` (the default), `parquet` or `ndjson` |
| `--limit` | The most rows of each query saved in `--output`, a whole number from 1. Without it, every row is saved |
| `-l`, `--log` | A file where the log entry of each query is added |
| `--summary` | A JSON file with the result of each query, for other programs |
| `--stop-on-stdin` | Lets the program that started LUCK [stop the run](#stopping-a-run-from-another-program) |
| `--statements` | Runs only some statements of the file, by their numbers: `2,5`. See [Statements of a file](#statements-of-a-file) |
| `--expect-sha256` | Runs nothing, with code 2, when the file is not the one with that SHA-256 |
| `-d`, `--debug` | Writes more details to the debug log |

If `--path` or `--dsn` is missing, or an option has no value, LUCK runs nothing: it writes what is missing, the options of the silent mode with what each one does, and an example, and ends with code 2. `--check-dsn` without the name of a data source does the same.

## Parameters

`--params` takes a JSON object whose keys are the names of the parameters:

```
Luck-cli.exe --silent --path report.sql --dsn MY_DSN --params "{\"year\": 2026, \"region\": \"North\"}"
```

`--params-file` takes the values from a parameter file saved by LUCK (**File** > **Save parameters**). With both options, the values of `--params` replace those of the file.

As in the window, every parameter of the file needs a value: if one is missing or empty, LUCK runs nothing, names the parameters without a value and ends with code 2.

When you run LUCK in a console, it asks first for each value that is missing, by the name of its parameter, and runs the file with your answers:

```
Parameters without a value: 2. Type each one and press Enter (Ctrl+C to cancel).
  {region:str} (text): North
  {since:date} (YYYY-MM-DD, today, today-N or today+N): today-7
```

An empty answer, or one that does not fit the type, is asked again. LUCK never asks when another program or a scheduled task runs it, when its input or its messages go to a file, nor with `--stop-on-stdin`: it ends with code 2.

## Results and log

With `--output`, each query that returns rows is saved as `<file name>-<number>.csv`, such as `report-01.csv` and `report-02.csv`. The folder is created if it does not exist. The separator is `;` where the decimal separator of the system is a comma, and `,` otherwise. With `--format parquet` or `--format ndjson`, the files are `report-01.parquet` (with the types of the columns) or `report-01.ndjson` (one JSON object per line) instead. Without `--output`, the rows are not saved.

With `--limit 10000`, at most the first 10000 rows of each query are saved, so a very large result does not fill the memory or the disk. LUCK says when a result has more rows. The query is the same: the limit does not make it lighter for the database, and it does not say which rows come first (use `ORDER BY` for that). The [row assertions](#row-assertions) check every row, also the ones not saved.

With `--log`, the entry of each query is added to the file, in the same format and language as [a log recorded from the window](EN-Tabs-sessions-and-history#recording-a-log). If the file cannot be written in the middle of a run (a full disk, for example), LUCK says so and the run goes on without the log.

## Summary for other programs

With `--summary`, LUCK writes a JSON file at the end of the run, also when it fails or is stopped with `Ctrl+C`:

```json
{
  "schemaVersion": 1,
  "file": "C:\\scripts\\report.sql",
  "dsn": "MY_DSN",
  "started": "2026-12-14T06:00:00",
  "finished": "2026-12-14T06:00:04",
  "exitCode": 1,
  "statements": [
    {"number": 1, "line": 3, "status": "executed", "seconds": 2.41, "rows": 120, "truncated": false, "separator": ",", "columns": [{"name": "region", "numeric": false}, {"name": "sales", "numeric": true}], "error": null, "output": "C:\\exports\\report-01.csv", "warnings": []},
    {"number": 2, "line": 9, "status": "failed", "seconds": 0.05, "rows": null, "truncated": false, "separator": null, "columns": null, "error": "Table not found: sales_old", "output": null, "warnings": []},
    {"number": 3, "line": 12, "status": "not-run", "seconds": null, "rows": null, "truncated": false, "separator": null, "columns": null, "error": null, "output": null, "warnings": []}
  ]
}
```

`exitCode` is the [exit code](#exit-codes). Each query has its `number`, the `line` of the file where it starts, its `status` (`executed`, `failed`, `assertion-failed`, `stopped` or `not-run`), its `seconds`, its `rows` (the rows saved or counted by an assertion; `null` when they were not read), `truncated` (`true` when `--limit` left rows out of the saved file), the `separator` of the saved CSV file, the `columns` of the saved file in order (the `name` written in the file, and whether it is `numeric`), its `error`, the saved file (`output`) and its `warnings`: one object for each column of numbers saved as exact text, with the `column` and the reason (`textNumber`: `too-many-digits`, `not-finite` or `not-convertible`; see [Numbers kept as text](EN-Results#numbers-kept-as-text)). The console says it too, below the line of the query. `schemaVersion` changes when a field changes its meaning or is removed; new fields can be added without changing it.

A program that reads the summary should know that:

- The paths of the summary are written as they were given: use absolute paths to get absolute paths.
- When the options themselves are not valid (for example, the `.sql` file does not exist), LUCK ends with code 2 without writing the summary, and an earlier file stays as it was. Use a new file for each run.
- When the run does not start for another reason (a parameter without a value, a data source that cannot be connected), `statements` is empty.
- A process ended by force writes no summary, and the database may go on with the query.
- An unexpected error of LUCK ends with code 1: `exitCode` is 1 and no query has the status `failed`. Code 130 only means that the run was stopped, by the user or by the program that started it.

When another program or a file receives the messages of the console, they are written in UTF-8, on Windows too. The environment variable `PYTHONIOENCODING` can choose another encoding when LUCK runs from its source code; a character that the encoding lacks is written escaped, as `\u540d`, and never stops the run.

## Stopping a run from another program

With `--stop-on-stdin`, a program that starts LUCK can stop the run on Windows and Linux: it writes the line `stop` to the standard input of LUCK. The run then ends as with `Ctrl+C`, with code 130 and its summary:

- The query that runs is cancelled in the database and is `stopped`, with the message of the driver in `error`. The database decides how soon it ends; some only answer when the query finishes. A query that changes data may have changed it before it was stopped: check it in the database.
- A query that finished before the cancel is `executed`, and no other one starts. If it was the last one, the run ends as if nothing had been asked.
- Anything else that is written, and the end of the input, change nothing. Without the option, LUCK does not read the standard input.

## Parameters of a file

Another option describes the parameters of a file:

| Option | What it does |
|---|---|
| `--list-params` | Writes the parameters of a `.sql` file as JSON; only `--params-file`, `--statements` and `--expect-sha256` can go with it |

`Luck --list-params report.sql` writes the parameters of a `.sql` file to the console as JSON, without connecting nor running anything. With `--params-file values.sqlp`, it says which values a run with that file would use:

```json
{
  "schemaVersion": 1,
  "file": "report.sql",
  "paramsFile": "values.sqlp",
  "parameters": [
    {"key": "{region:str}", "name": "region", "type": "str", "default": null, "value": "North", "origin": "file", "missing": false, "problem": null},
    {"key": "{since:date=today-7}", "name": "since", "type": "date", "default": "today-7", "value": "today-7", "origin": "default", "missing": false, "problem": null},
    {"key": "{year}", "name": "year", "type": null, "default": null, "value": null, "origin": null, "missing": true, "problem": null}
  ]
}
```

They are in the order of the file, once each. The `key` is the parameter as it is written, and its key in a parameter file; `type` is `null` for an [ordinary parameter](EN-Parameters). `problem` says why a value does not fit its type. A missing or invalid value is not an error of this option: it ends with code 0, and with 2 when a file cannot be read. The values are written to the console, but not to the debug log.

A parameter file can also be a JSON object, such as `{"{year}": "2026"}`, which another program can write easily.

## Statements of a file

Another option tells an editor, or any other program, which statements a file has and what the window would ask before running them:

| Option | What it does |
|---|---|
| `--list-statements` | Writes the statements of a `.sql` file as JSON; only `--dsn` can go with it |

`Luck --list-statements report.sql --dsn SALES` connects to nothing and runs nothing: the data source is only a name, to know what the [pack](EN-Writing-a-pack) of the organization says of it.

```json
{
  "schemaVersion": 1,
  "file": "report.sql",
  "sha256": "9f2c...e1",
  "dsn": "SALES",
  "review": {"askFindings": true, "confirmChanges": true, "dataSourceName": "Sales - live"},
  "statements": [
    {"number": 1, "rangeStart": {"line": 1, "column": 1}, "rangeEnd": {"line": 2, "column": 20}, "textStart": {"line": 2, "column": 1}, "findings": [], "changesData": false},
    {"number": 2, "rangeStart": {"line": 2, "column": 21}, "rangeEnd": {"line": 3, "column": 18}, "textStart": {"line": 3, "column": 1}, "findings": [{"rule": "dml-without-where", "risky": true}], "changesData": true}
  ]
}
```

- `number` is the one of the summary and of `--statements`. The statements are in the order of the file; one with only comments does not count.
- With the cursor between `rangeStart` and `rangeEnd`, both included, `F9` runs that statement in the window. The range starts after the `;` before it and ends at its own `;`. Between two ranges, or after the last one, `F9` runs nothing.
- `textStart` is where the statement starts, after its comments; its line is the `line` of the summary.
- The lines and columns start at 1. The columns are UTF-16 units, as most editors count them: an emoji has two. A Windows line break is one line break, and the byte order mark at the start of the file does not count.
- `findings` are the ones of the [review before running](EN-Editor-and-queries#review-before-running), with the rules of the user, and whether each one is `risky`. `changesData` is `true` for any statement not known to only read.
- In `review`, `askFindings` says whether the user wants to be asked about the findings, and `confirmChanges` whether the organization wants a confirmation before the data of that data source changes; `dataSourceName` is its name for people, or `null`.
- `sha256` is the one of the bytes of the file.

To run one of them, give its number and the `sha256` of the list. When the file changed since, LUCK runs nothing and ends with code 2, so that a number never runs another statement:

```
Luck-cli.exe --silent --path report.sql --dsn SALES --statements 2 --expect-sha256 9f2c...e1
```

Only the parameters of the chosen statements need a value. They run in the order of the file, and the summary has only them, with their number and line in the whole file. A number that the file does not have, or a repeated one, is code 2.

This review is a help for the person, not a control: silent mode runs what it is told, without asking. The permissions of the database decide what each user can do.

## Data sources

Two options check the ODBC data sources without opening the window:

| Option | What it does |
|---|---|
| `--list-dsn` | Lists the data sources of the system, one per line: the name, a tab and the driver |
| `--check-dsn` | Connects to a data source and disconnects: `Luck --check-dsn MY_DSN` ends with code 0 when it connected and 3 when it did not |

They are used alone, without `--silent`.

## Checking a pack

`--check-pack` checks the [pack of an organization](EN-Writing-a-pack) without opening the window: it writes what the pack has, its problems and what is probably a mistake, and ends with code 0 when LUCK can use it and 2 when it cannot: `Luck-cli --check-pack packs/acme`. It is used alone.

## Checking the policy of an administrator

`--check-policy` checks a [policy file](EN-Administrator-guide) without opening the window: it writes what the user cannot change, what is proposed and the problems, and ends with code 0 when it is right and 2 when it is not. Without a file, it checks the one of the computer. It is used alone: `Luck-cli --check-policy policy.yaml`.

## Row assertions

The [row assertions](EN-Block-execution#row-assertions) of the file (`--#assert`) are checked as in the window: when the rows of a query do not meet them, the run stops, its rows are not saved and LUCK ends with code 4. An assertion that is not written in a known form runs nothing and ends with code 2.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Every statement ran |
| 1 | A statement failed, or its rows could not be saved; the following ones did not run |
| 2 | An option, the file, the parameters, the output folder or the log file is not valid |
| 3 | The DSN could not be connected |
| 4 | The rows of a statement did not meet its [assertions](#row-assertions); the following ones did not run |
| 130 | Stopped with `Ctrl+C`, or by the program that started it with `--stop-on-stdin` |

On Windows, use `Luck-cli.exe`, next to `Luck.exe` in the folder of LUCK: it is the same program with a console, so it shows the progress, the summary and the errors, and `echo %ERRORLEVEL%` in `cmd` or `$LASTEXITCODE` in PowerShell gives its exit code. `Luck.exe` also runs the silent mode, but it has no console and shows no message: read its exit code with `start /wait Luck.exe --silent ...` followed by `echo %ERRORLEVEL%` in `cmd`, or with `(Start-Process Luck.exe -ArgumentList ... -Wait -PassThru).ExitCode` in PowerShell, and the details in the `--log` file or in the debug log.

---

[← Settings](EN-Settings) · [Home](Home) · [Menu reference →](EN-Menu-reference)
