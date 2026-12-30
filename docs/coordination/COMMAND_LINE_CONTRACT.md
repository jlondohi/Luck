# Contract of the command line of LUCK

- **Contract version:** 1.6.0 (2026-12-28, adds `--list-statements`, `--statements` and `--expect-sha256`)
- **LUCK revision:** the commit that adds `--list-statements`, and later ones
- **`schemaVersion` of the summary:** 1

What another program, such as the editor extension, can rely on. The options, the exit codes
and the fields of the summary are described in [Silent mode](../wiki/EN-Silent-mode.md), which
is part of this contract; they are not repeated here. The tests of
`tests/integration/test_commandLineContract.py` start the command line as a process and check
it.

## Versions of the contract

LUCK maintains this document. The version of the contract is not the one of LUCK:

- **Major:** an option, an exit code or a field is removed or changes its meaning
  (`schemaVersion` rises too when it is a field of the summary).
- **Minor:** something is added. A reader ignores the fields that it does not know.
- **Patch:** a correction or a clarification.

A program finds out whether an option exists by looking for it in the output of `--help`.

## Guarantees

- With the exit codes 2 and 3, no statement of the file was executed, and `statements` is empty
  when there is a summary.
- With the exit codes 1, 4 and 130, the statements before the one that stopped the run were
  executed, and the ones after it are `not-run`. An unexpected error (code 1) can leave
  statements without an entry.
- A failure to write the `--log` file or the summary does not change the exit code.
- The output that is not a console is UTF-8. `PYTHONIOENCODING` changes it only when LUCK runs from its
  source code; the built program ignores it.
- LUCK can send one query of its own, which is not in the summary:
  `SELECT length('a\\b')`, on Impala, Hive, Spark and MySQL, when a typed text parameter has a
  quote or a backslash. It reads no table. A code 2 can come after it, when a text has a
  backslash and the answer does not say how it is read.

## Row limit

- `--limit N` needs `--silent` and `--output`. `N` is a whole number from 1 to 2147483646, only
  digits; anything else ends with code 2, without a summary. Without the option, every row is
  saved.
- `truncated` is in every statement: `true` only when a file was saved and rows of the result
  were left out of it.
- `rows` is the number of rows saved. When a statement does not meet its assertion, nothing is
  saved and `rows` is the total that was checked. Without `--output`, it is the total counted by
  the assertion, or `null` without one.
- The assertions check every row of the result, with and without the limit: the rows left out
  are read to be counted, and not kept.
- The limit does not change the query sent to the database.

## Stop request

- `--stop-on-stdin` needs `--silent`. The caller gives LUCK a pipe as its standard input and
  writes `stop`, in UTF-8, ended with LF or CR LF. The line must be exactly that; other lines,
  a repeated one and the end of the input change nothing. Without the option, the standard
  input is not read.
- While a statement runs, LUCK sends a cancel to the driver, again every half second until the
  statement ends. If it ends with an error it is `stopped`, with the text of the driver in
  `error`; if it ends well it is `executed`. The next ones are `not-run`, and the code is 130.
- Before the first statement or between two, no other one starts: code 130, with no `stopped`
  entry. While LUCK connects, the request waits for the end of the connection.
- If the last statement ends well, the code is 0, as without a request. An invalid run or a
  failed connection keep their codes 2 and 3.
- The time to stop depends on the driver, which may only answer when the statement ends. A
  statement `stopped` may have changed data. A caller that ends the process by force gets no
  summary, and the result is not known.

## Parameters

- `--list-params FILE.sql`, alone or with `--params-file`, writes one JSON object to the standard
  output, described in the wiki page. Its `schemaVersion` (1) is its own, not the one of the
  summary, and follows the same rule. It needs no data source and executes nothing.
- It uses the rules of a run: the parameters, the missing ones and the problems are the ones that
  a run with the same files finds. Text between braces in one line counts, also inside quotes
  and optimizer hints; comments do not. A backslash that the database may refuse is only known
  when connected, and is not reported.
- Code 0 also with missing or invalid values, and with a file without statements (a run refuses
  it); code 2 when a file cannot be read, without output.
- The output has the values: treat it as private. They are not written to the debug log.
- A `--params-file` can be a JSON object in UTF-8. Every text keeps its exact characters, and
  the numbers their digits; `null` is no value. Texts are the safe way to write any value.
- LUCK asks for the missing values only when its standard input and its error output are both a
  console, and never with `--stop-on-stdin`. Any other caller gets the code 2, as before.

## Statements

- `--list-statements FILE.sql`, alone or with `--dsn`, writes one JSON object to the standard output,
  described in the wiki page. Its `schemaVersion` (1) is its own. It connects to nothing: the data
  source is a name, and one that does not exist is not an error. Code 0 also with a file without
  statements, which a run refuses; code 2 when the file cannot be read, without output.
- For any position of the cursor, the ranges choose the statement that `F9` runs in the window, or
  none when it runs nothing. A position is a line and a column from 1, in UTF-16 units; a CRLF is one
  line break, and the byte order mark does not count.
- `findings`, `askFindings` and `confirmChanges` are what the window uses, with the same settings,
  policy and pack. The names of the rules are stable; a new rule is a minor version. The window asks
  with "No" as the default answer.
- **The review is a help for the person and not a control.** The silent mode never asks nor refuses a
  statement because of it, and the rules read the text: they do not replace the permissions of the
  database.
- `--statements 2,5`, with `--silent` or `--list-params`: only those statements, in the order of the
  file, with the number and the line of the whole file. The others are not in the summary, their
  parameters are not needed and their assertions are not read. A number that is repeated, out of the
  file or not a number is code 2.
- `--expect-sha256 HASH`, with the same modes: with another file, code 2 and nothing is executed. The
  hash and the statements come from the same reading of the file. Use it with `--statements`.

## Packs

`--check-pack FOLDER`, alone, checks the pack of an organization and executes nothing: code 0 when
LUCK can use it and 2 when it has problems. Its text is for a person and may change.

`--check-policy [FILE]`, alone, checks a policy file of an administrator (the one of the computer
without `FILE`) and executes nothing: code 0 when it is right, and 2 when it has problems or it does
not exist.

## Saved files

Each statement with a saved file has, and any other has `null` in both:

- `separator`: the separator of the CSV; `null` for the other formats.
- `columns`: in the order of the file, `name` (as written in it: repeated names are numbered,
  `id`, `id_2`) and `numeric` (the type of the column is a number). Numbers kept as text are not
  numeric, nor is a column without any value, whose type is not known.

## Changes

| Version | Changes |
|---|---|
| 1.6.0 | `--list-statements`; `--statements`; `--expect-sha256` |
| 1.5.0 | `--check-policy` |
| 1.4.0 | `--check-pack` |
| 1.3.0 | `--list-params`; `separator` and `columns`; JSON objects in `--params-file`; the questions in a console |
| 1.2.0 | `--stop-on-stdin`; `error` can have a text in a `stopped` statement |
| 1.1.0 | `--limit` and `truncated`; `--debug` also applies to the silent mode and the data source commands; a `--log` file that fails no longer ends the run; a date out of range is code 2; the query about the backslashes |
| 1.0.1 | The version used by the extension until now; its document was kept outside this repository |
