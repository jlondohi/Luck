# Silent mode

[Español](ES-Modo-silencioso)

Silent mode runs a `.sql` file without opening the window: for example from a script, the Windows Task Scheduler or `cron`. It runs the statements of the file in order, as **Run all** does, and stops at the first one that fails.

## Running a file

Windows:

```
Luck.exe --silent --path C:\scripts\load.sql --dsn MY_DSN --output C:\exports --log C:\exports\load.log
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
| `-l`, `--log` | A file where the log entry of each query is added |
| `--summary` | A JSON file with the result of each query, for other programs |
| `-d`, `--debug` | Writes more details to the debug log |

## Parameters

`--params` takes a JSON object whose keys are the names of the parameters:

```
Luck.exe --silent --path report.sql --dsn MY_DSN --params "{\"year\": 2026, \"region\": \"North\"}"
```

`--params-file` takes the values from a parameter file saved by LUCK (**File** > **Save parameters**). With both options, the values of `--params` replace those of the file.

As in the window, every parameter of the file needs a value: if one is missing or empty, LUCK runs nothing, names the parameters without a value and ends with code 2.

## Results and log

With `--output`, each query that returns rows is saved as `<file name>-<number>.csv`, such as `report-01.csv` and `report-02.csv`. The folder is created if it does not exist. The separator is `;` where the decimal separator of the system is a comma, and `,` otherwise. With `--format parquet` or `--format ndjson`, the files are `report-01.parquet` (with the types of the columns) or `report-01.ndjson` (one JSON object per line) instead. Without `--output`, the rows are not saved.

With `--log`, the entry of each query is added to the file, in the same format and language as [a log recorded from the window](EN-Tabs-sessions-and-history#recording-a-log).

## Summary for other programs

With `--summary`, LUCK writes a JSON file at the end of the run, also when it fails or is stopped:

```json
{
  "schemaVersion": 1,
  "file": "C:\\scripts\\report.sql",
  "dsn": "MY_DSN",
  "started": "2026-12-14T06:00:00",
  "finished": "2026-12-14T06:00:04",
  "exitCode": 1,
  "statements": [
    {"number": 1, "line": 3, "status": "executed", "seconds": 2.41, "rows": 120, "error": null, "output": "C:\\exports\\report-01.csv"},
    {"number": 2, "line": 9, "status": "failed", "seconds": 0.05, "rows": null, "error": "Table not found: sales_old", "output": null},
    {"number": 3, "line": 12, "status": "not-run", "seconds": null, "rows": null, "error": null, "output": null}
  ]
}
```

`exitCode` is the [exit code](#exit-codes). Each query has its `number`, the `line` of the file where it starts, its `status` (`executed`, `failed`, `assertion-failed`, `stopped` or `not-run`), its `seconds`, its `rows` (the rows saved or counted by an assertion; `null` when they were not read), its `error` and the saved file (`output`). `schemaVersion` changes when a field changes its meaning or is removed; new fields can be added without changing it.

## Data sources

Two options check the ODBC data sources without opening the window:

| Option | What it does |
|---|---|
| `--list-dsn` | Lists the data sources of the system, each one with its driver |
| `--check-dsn` | Connects to a data source and disconnects: `Luck --check-dsn MY_DSN` ends with code 0 when it connected and 3 when it did not |

They are used alone, without `--silent`.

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
| 130 | Stopped with `Ctrl+C` |

The Windows build does not show messages in the console. Read its exit code with `start /wait Luck.exe --silent ...` followed by `echo %ERRORLEVEL%` in `cmd`, or with `(Start-Process Luck.exe -ArgumentList ... -Wait -PassThru).ExitCode` in PowerShell, and read the details in the `--log` file or in the debug log.
