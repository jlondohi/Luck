"""Silent mode of LUCK: run a .sql file without the window.

Usage::

    Luck --silent --path script.sql --dsn MY_DSN [--params JSON] [--output FOLDER] [--log FILE]

The statements of the file run in order on the DSN, as "Run all" does in the window:
the comments are removed and the statements are split at the ';' outside quotes and
comments, the parameters are replaced, and the run stops at the first
statement that fails. A statement with assertions (``--#assert``) also stops the run
when the number of its rows does not meet them (exit code 4). Each statement that returns rows is saved as a CSV file in
``--output``; without it, its rows are discarded. ``--log`` appends to a file the
entry of each statement, as the query log recorded from the window. Every statement
is also written to the debug log of LUCK, without its text.

The functions do not use Qt objects, so no window and no display are needed.
"""
import json
import logging
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import pyodbc

from MyPackages.core.sqlText import applyParams, cleanSql, defaultCsvSeparator, formatLogEntry, splitSqlStatements
from MyPackages.core.queryRunner import countRows, driverError, runStatement
from MyPackages.core.rowAssertions import AssertionSyntaxError, failedAssertions, statementAssertions
from MyPackages.core.typedParameters import hasDefault, invalidParameters, parameterName, parameterSpec
from MyPackages.utils.file_methods import readScript
from MyPackages.ConnectionOptions import describeLoginTimeout, openConnection, resolveLoginTimeout

#Exit codes of the silent mode
exitOk          = 0  #Every statement ran
exitSqlError    = 1  #A statement failed, or its rows could not be saved; the next ones did not run
exitInvalid     = 2  #Invalid arguments, file or parameters (argparse uses 2 for its errors too)
exitNoConnection = 3 #The DSN could not be connected
exitAssertion   = 4  #The rows of a statement did not meet its assertions; the next ones did not run
exitInterrupted = 130 #Stopped by the user (Ctrl+C)

#Parameters written in a query: {name} (same pattern as MainWindow.re_parameters)
parameterPattern = r'\{([^\n{}]*)\}'

#Labels of the query log when the language file of the user cannot be read
defaultLabels = {'query': 'Query', 'type': 'Type', 'status': 'Status', 'error': 'Error',
                 'time': 'Time', 'executed': 'Executed', 'failed': 'Failed', 'kind': 'Silent mode'}


class SilentRunError(Exception):
    """A problem of the arguments, the file or the parameters; the message is shown to the user."""


def parseParams(text: str | None) -> dict:
    """
    Return the parameters of ``--params`` as LUCK writes them in a query: the JSON
    object ``{"year": 2026}`` gives ``{'{year}': '2026'}``. Keys already written with
    braces (``{"{year}": 2026}``) are accepted.

    Raises:
        SilentRunError: The text is not a JSON object.
    """
    if not text:
        return {}
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SilentRunError(f'--params is not valid JSON: {exc}') from exc
    if not isinstance(data, dict):
        raise SilentRunError('--params must be a JSON object, as {"year": 2026}')
    params = {}
    for key, value in data.items():
        key = str(key).strip()
        if not (key.startswith('{') and key.endswith('}')):
            key = f'{{{key}}}'
        params[key] = '' if value is None else str(value)
    return params


def readStatements(path: Path) -> list[str]:
    """
    Return the statements of the .sql file ``path``, without comments.

    Raises:
        SilentRunError: The file cannot be read or has nothing to run.
    """
    return readScriptStatements(path)[0]


def readScriptStatements(path: Path) -> tuple[list[str], list[list]]:
    """
    Return the statements of the .sql file ``path``, without comments, and the assertions
    (``--#assert``) of each one.

    Returns:
        tuple: (statements (list[str]), assertions (list[list[RowAssertion]])), one entry
        of assertions per statement.

    Raises:
        SilentRunError: The file cannot be read, has nothing to run or has an assertion
            that is not written in a known form.
    """
    try:
        text = readScript(path)
    except (OSError, UnicodeDecodeError) as exc:
        raise SilentRunError(f'The file {path} cannot be read: {exc}') from exc
    statements = splitSqlStatements(cleanSql(text))
    if not statements:
        raise SilentRunError(f'The file {path} has no statement to run')
    try:
        assertions = statementAssertions(text)
    except AssertionSyntaxError as exc:
        raise SilentRunError(f'The file {path} has an invalid assertion: {exc}') from exc
    if len(assertions) != len(statements):
        #Not expected: the assertions could not be matched with the statements
        raise SilentRunError(f'The assertions of the file {path} cannot be matched with its statements')
    return statements, assertions


def bindParams(statements: list[str], params: dict) -> dict:
    """
    Return the value of each parameter written in the statements, keyed as written.

    A typed parameter (``{region:str}``) takes the value given for its name (``{region}``)
    or for the parameter as written; without one, it takes its default
    (``{d:date=today}``). A parameter without a value gets ``''``.
    """
    written = {f'{{{name}}}' for statement in statements for name in re.findall(parameterPattern, statement)}
    bound = {}
    for key in written:
        value = params.get(key, '')
        spec = parameterSpec(key)
        if spec is not None:
            if value == '':
                value = params.get(f'{{{parameterName(key)}}}', '')
            if value == '' and spec.default is not None:
                value = spec.default
        bound[key] = value
    return bound


def missingParams(statements: list[str], params: dict) -> list[str]:
    """
    Return the parameters written in the statements that have no value, sorted: those that
    ``params`` does not give and those it gives empty (``""`` or ``null``), as the window
    counts a parameter whose field is empty. A typed parameter with a default always has one.
    """
    return sorted(key for key, value in bindParams(statements, params).items()
                  if value == '' and not hasDefault(key))


def readLabels(settingsDir: Path | None, i18nDir: Path | None) -> dict:
    """
    Return the labels of the query log in the language of the user's session, or in
    English when the settings or the language file cannot be read.
    """
    labels = dict(defaultLabels)
    if settingsDir is None or i18nDir is None:
        return labels
    try:
        import yaml
        with open(settingsDir / 'config_session.yaml', encoding='utf-8') as file:
            language = (yaml.safe_load(file) or {}).get('language', 'en-US')
        with open(i18nDir / f'{language}.yaml', encoding='utf-8') as file:
            texts = yaml.safe_load(file) or {}
        execution = texts['execution']
        labels.update({'query': execution['header']['query'], 'status': execution['header']['status'],
                       'error': execution['header']['error'], 'time': execution['msgs']['msgT'],
                       'type': texts['tab-eco']['history']['type'],
                       'executed': execution['status']['executed'], 'failed': execution['status']['failed'],
                       'kind': execution['msgs']['msgS']})
    except (OSError, KeyError, TypeError, AttributeError, ValueError) as exc:
        logging.warning(f'Silent mode: the labels of the query log are in English: {type(exc).__name__}: {exc}')
    return labels


def readAppSettings(settingsDir: Path | None) -> dict | None:
    """Return the user's ``config_app.yaml``, or None when it is missing or cannot be read."""
    if settingsDir is None:
        return None
    import yaml
    try:
        with open(settingsDir / 'config_app.yaml', encoding='utf-8') as file:
            data = yaml.safe_load(file)
    except FileNotFoundError:
        return None
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        logging.warning(f'Silent mode: the settings of the application cannot be read: {type(exc).__name__}: {exc}')
        return None
    return data if isinstance(data, dict) else None


def say(text: str, error: bool = False) -> None:
    """Write a line to the console when there is one (the Windows build has none)."""
    stream = sys.stderr if error else sys.stdout
    if stream is not None:
        print(text, file=stream, flush=True)


def runSilent(sqlPath, dsn: str, paramsText: str | None = None, outputDir=None, logPath=None,
              settingsDir: Path | None = None, i18nDir: Path | None = None, connect=None,
              policy=None) -> int:
    """
    Run the statements of the .sql file ``sqlPath`` on the DSN ``dsn``.

    Args:
        sqlPath: The .sql file, in UTF-8.
        dsn (str): The ODBC data source name.
        paramsText (str): The parameters as a JSON object (``--params``).
        outputDir: Folder where each statement that returns rows is saved as
            ``<file name>-<number>.csv``; created when missing. None discards the rows.
        logPath: File where the entry of each statement is appended (``--log``).
        settingsDir, i18nDir: Folders of the user's settings and of the language files,
            for the labels of the query log.
        connect: Function that opens the connection (``pyodbc.connect``; replaced in tests).
        policy (AdminPolicy): The administrator's policy, for the login timeout; read from the
            system when None.

    Returns:
        int: The exit code (exitOk, exitSqlError, exitInvalid, exitNoConnection, exitAssertion
        or exitInterrupted).
    """
    connect = connect or pyodbc.connect
    sqlPath = Path(sqlPath)
    logging.info(f'Silent mode: running {sqlPath.name} on the DSN {dsn}')
    try:
        if not dsn or not dsn.strip():
            raise SilentRunError('--dsn is required in silent mode')
        params = parseParams(paramsText)
        statements, assertions = readScriptStatements(sqlPath)
        missing = missingParams(statements, params)
        if missing:
            #As in the window, nothing runs while a parameter has no value
            raise SilentRunError(f'Parameters without a value: {", ".join(missing)}; nothing was run')
        params = bindParams(statements, params)
        invalid = invalidParameters(params)
        if invalid:
            raise SilentRunError(f'Parameters with an invalid value: {"; ".join(invalid)}; nothing was run')
        if outputDir is not None:
            outputDir = Path(outputDir)
            try:
                outputDir.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                raise SilentRunError(f'The output folder {outputDir} cannot be created: {exc}') from exc
        logFile = None
        if logPath is not None:
            try:
                logFile = open(logPath, 'a', encoding='utf-8')
            except OSError as exc:
                raise SilentRunError(f'The log file {logPath} cannot be opened: {exc}') from exc
    except SilentRunError as exc:
        logging.error(f'Silent mode: {exc}')
        say(f'Error: {exc}', error=True)
        return exitInvalid

    labels = readLabels(settingsDir, i18nDir)
    #Login timeout: the user's setting or the administrator's policy, as in the window
    loginTimeout, source, problems = resolveLoginTimeout(readAppSettings(settingsDir), policy)
    for problem in problems:
        logging.warning(f'Silent mode: {problem}')
    logging.info(f'Silent mode: {describeLoginTimeout(loginTimeout, source)}')
    try:
        try:
            conn = openConnection(f'DSN={dsn}', loginTimeout, connect)
        except Exception as exc:
            logging.error(f'Silent mode: the DSN {dsn} could not be connected: {driverError(exc)}')
            say(f'Error: the DSN {dsn} could not be connected: {driverError(exc)}', error=True)
            return exitNoConnection
        try:
            return runStatements(conn, statements, params, sqlPath, outputDir, logFile, labels,
                                 assertions=assertions)
        finally:
            try:
                conn.close()
            except Exception as exc:
                logging.warning(f'Silent mode: the connection could not be closed: {driverError(exc)}')
    finally:
        if logFile is not None:
            logFile.close()


def checkRows(cursor, result, assertions) -> str:
    """
    Check the assertions of the statement just run: return '' when its rows meet them, or
    the message of the failure. The rows not fetched are counted on ``cursor``.

    Raises:
        Exception: The error of the driver while the rows are counted.
    """
    if not assertions:
        return ''
    rows = result.frame.height if result.frame is not None else countRows(cursor)
    texts = ', '.join(assertion.text for assertion in assertions)
    if rows is None:
        return f'Assertion needs a statement that returns rows: {texts}'
    failed = failedAssertions(assertions, rows)
    if failed:
        return f'Assertion not met: {", ".join(assertion.text for assertion in failed)} ({rows} rows)'
    return ''


def runStatements(conn, statements, params, sqlPath, outputDir, logFile, labels, assertions=None) -> int:
    """
    Run the statements in order on ``conn``; stop at the first that fails, or whose rows do
    not meet its assertions (``assertions``: one list per statement, None for none). Return
    the exit code.
    """
    total = len(statements)
    assertions = assertions or [[] for _ in statements]
    cursor = conn.cursor()
    try:
        for number, statement in enumerate(statements, start=1):
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            start = time.perf_counter()
            saved = None
            #The query that runs, with its parameters, as the log of the window records it
            query = applyParams(statement, params)
            try:
                #The runner of the window: the rows are fetched only to be saved
                result = runStatement(cursor, query, fetch=outputDir is not None)
                error = result.error
                #As in the window, rows that do not meet the assertions are not saved
                failed = checkRows(cursor, result, assertions[number - 1]) if not error else ''
                if result.frame is not None and not failed:
                    saved = Path(outputDir) / f'{sqlPath.stem}-{number:02d}.csv'
                    result.frame.write_csv(file=saved, separator=defaultCsvSeparator(), include_header=True)
            except KeyboardInterrupt:
                try:
                    cursor.cancel()
                except Exception as exc:
                    logging.warning(f'Silent mode: the query could not be cancelled: {driverError(exc)}')
                logging.warning(f'Silent mode: stopped by the user at statement {number} of {total}')
                say(f'[{number}/{total}] Stopped by the user', error=True)
                return exitInterrupted
            except Exception as exc:
                error = driverError(exc)
                failed = ''
            seconds = int(time.perf_counter() - start)
            error = error or failed
            status = labels['failed'] if error else labels['executed']
            if logFile is not None:
                logFile.write(formatLogEntry(labels, timestamp, query, labels['kind'], status,
                                             error, f'{seconds} s', labels['failed']))
                logFile.flush()
            if error:
                logging.error(f'Silent mode: statement {number} of {total} failed ({seconds} s): {error}')
                say(f'[{number}/{total}] Failed ({seconds} s): {error}', error=True)
                if number < total:
                    say(f'The {total - number} following statements did not run.', error=True)
                return exitAssertion if failed else exitSqlError
            detail = f', rows saved in {saved}' if saved else ''
            logging.info(f'Silent mode: statement {number} of {total} executed ({seconds} s){detail}')
            say(f'[{number}/{total}] Executed ({seconds} s){detail}')
    finally:
        try:
            cursor.close()
        except Exception as exc:
            logging.warning(f'Silent mode: the cursor could not be closed: {driverError(exc)}')
    logging.info(f'Silent mode: {total} statements executed')
    return exitOk
