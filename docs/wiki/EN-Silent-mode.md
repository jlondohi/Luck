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
| `-o`, `--output` | A folder where each query that returns rows is saved as a CSV file |
| `-l`, `--log` | A file where the log entry of each query is added |
| `-d`, `--debug` | Writes more details to the debug log |

## Parameters

`--params` takes a JSON object whose keys are the names of the parameters:

```
Luck.exe --silent --path report.sql --dsn MY_DSN --params "{\"year\": 2026, \"region\": \"North\"}"
```

As in the window, every parameter of the file needs a value: if one is missing or empty, LUCK runs nothing, names the parameters without a value and ends with code 2.

## Results and log

With `--output`, each query that returns rows is saved as `<file name>-<number>.csv`, such as `report-01.csv` and `report-02.csv`. The folder is created if it does not exist. The separator is `;` where the decimal separator of the system is a comma, and `,` otherwise. Without `--output`, the rows are not saved.

With `--log`, the entry of each query is added to the file, in the same format and language as [a log recorded from the window](EN-Tabs-sessions-and-history#recording-a-log).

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
