# SPDX-License-Identifier: GPL-3.0-or-later
"""Silent mode of LUCK: run a .sql file without the window.

Usage::

    Luck --silent --path script.sql --dsn MY_DSN [--params JSON] [--params-file FILE.sqlp]
         [--output FOLDER] [--format csv|parquet|ndjson] [--limit N] [--log FILE] [--summary FILE.json]
         [--stop-on-stdin] [--statements 2,5] [--expect-sha256 HASH]
    Luck --list-params script.sql [--params-file FILE.sqlp] [--statements 2,5] [--expect-sha256 HASH]
    Luck --list-statements script.sql [--dsn MY_DSN]
    Luck --list-dsn
    Luck --check-dsn MY_DSN

The statements of the file run in order on the DSN, as "Run all" does in the window:
the comments are removed and the statements are split at the ';' outside quotes and
comments, the parameters are replaced, and the run stops at the first
statement that fails. A statement with assertions (``--#assert``) also stops the run
when the number of its rows does not meet them (exit code 4). Each statement that returns rows is saved in
``--output`` (as CSV, or in the format of ``--format``; at most ``--limit`` rows); without it, its rows are
discarded. ``--summary`` writes a JSON file with the result of each statement, for other
tools. ``--log`` appends to a file the
entry of each statement, as the query log recorded from the window. Every statement
is also written to the debug log of LUCK, without its text. ``--statements`` runs only some
of them, by the numbers that ``--list-statements`` gives, and ``--expect-sha256`` refuses a file
that changed since. With ``--stop-on-stdin``, the program
that started the run can stop it (``MyPackages.core.stopRequest``).

The functions do not use Qt objects, so no window and no display are needed. The modules of the
rows (polars, the exports) are the slowest to load, and only a run or an error of the driver needs
them: each function that uses them imports them, so the lists of a file start sooner.
"""
import hashlib
import json
import logging
import platform
import re
import select
import sys
import time
from datetime import datetime
from pathlib import Path

import pyodbc
import yaml

from MyPackages.core.sqlText import (applyParams, cleanSql, defaultCsvSeparator, formatLogEntry, linePositions,
                                     splitSqlStatements, statementRanges, statementStarts)
from MyPackages.core.packCheck import checkPack
from MyPackages.core.policyOptions import checkPolicy, valueText
from MyPackages.core.queryReview import changesData, reviewStatements
from MyPackages.core.rowAssertions import AssertionSyntaxError, failedAssertions, statementAssertions
from MyPackages.core.settingPacks import confirmChangesKey, dataSource, readInherited
from MyPackages.core.stopRequest import StopRequest
from MyPackages.core.systemLanguage import sessionLanguage
from MyPackages.core.typedParameters import (hasDefault, invalidParameters, needsQuoteRule, parameterName,
                                             parameterSpec, renderValue, ParameterValueError)
from MyPackages.QueryReviewOptions import resolveQueryReview
from MyPackages.utils.file_methods import decodeScript, parseParameters, readScript
from MyPackages.ConnectionOptions import describeLoginTimeout, openConnection, resolveLoginTimeout

#Exit codes of the silent mode
exitOk          = 0  #Every statement ran
exitSqlError    = 1  #A statement failed, or its rows could not be saved; the next ones did not run
exitInvalid     = 2  #Invalid arguments, file or parameters (argparse uses 2 for its errors too)
exitNoConnection = 3 #The DSN could not be connected
exitAssertion   = 4  #The rows of a statement did not meet its assertions; the next ones did not run
exitInterrupted = 130 #Stopped by the user (Ctrl+C), or by the program that started it (--stop-on-stdin)

#Formats of the saved rows (--format) and the extension of their files
outputFormats = {'csv': '.csv', 'parquet': '.parquet', 'ndjson': '.ndjson'}
#Version of the layout of the --summary file: raised when a field changes meaning or is removed
summarySchemaVersion = 1
#Version of the layout of the output of --list-params, with the same rule
parametersSchemaVersion = 1
#Version of the layout of the output of --list-statements, with the same rule
statementsSchemaVersion = 1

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


def readParamsFile(path) -> dict:
    """
    Return the parameters of the parameter file ``path`` (a ``.sqlp`` saved by LUCK: a YAML
    mapping such as ``'{year}': '2026'``, or a JSON object), keyed as LUCK writes them in a query. Keys
    without braces are accepted.

    Raises:
        SilentRunError: The file cannot be read or is not a mapping.
    """
    import yaml
    try:
        data = parseParameters(readScript(path))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise SilentRunError(f'The parameter file {path} cannot be read: {exc}') from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise SilentRunError(f'The parameter file {path} must hold parameters and values, as {{year}}: 2026')
    params = {}
    for key, value in data.items():
        key = str(key).strip()
        if not (key.startswith('{') and key.endswith('}')):
            key = f'{{{key}}}'
        params[key] = '' if value is None else str(value)
    return params


def readSqlFile(path, expectedHash: str | None = None) -> tuple[str, str]:
    """
    Return the text of the .sql file ``path`` and the SHA-256 of its bytes, both of one reading.

    Args:
        expectedHash (str | None): The SHA-256 that the file must have (``--expect-sha256``).

    Raises:
        SilentRunError: The file cannot be read, or it is not the one expected.
    """
    try:
        data = Path(path).read_bytes()
        fileHash = hashlib.sha256(data).hexdigest()
        if expectedHash is not None and fileHash != expectedHash.lower():
            raise SilentRunError(f'The file {path} has changed: it does not have the SHA-256 of --expect-sha256; '
                                 'nothing was run')
        return decodeScript(data), fileHash
    except (OSError, UnicodeDecodeError) as exc:
        raise SilentRunError(f'The file {path} cannot be read: {exc}') from exc


def checkNumbers(path, numbers: list[int] | None, total: int) -> list[int]:
    """
    Return the numbers of the statements to use, in the order of the file: ``numbers``
    (``--statements``), or the ``total`` of them without it.

    Raises:
        SilentRunError: The file has no statement with one of the numbers.
    """
    if numbers is None:
        return list(range(1, total + 1))
    unknown = [number for number in sorted(numbers) if number > total]
    if unknown:
        raise SilentRunError(f"The file {path} has {total} statements: --statements has "
                             f"{', '.join(map(str, unknown))}; nothing was run")
    return sorted(numbers)


def readScriptStatements(path: Path) -> tuple[list[str], list[list]]:
    """
    Return the statements of the .sql file ``path``, without comments, and the assertions
    (``--#assert``) of each one (see ``readScriptDetails``).
    """
    statements, assertions, _ = readScriptDetails(path)
    return statements, assertions


def readScriptDetails(path: Path, numbers: list[int] | None = None,
                      expectedHash: str | None = None) -> tuple[list[str], list[list], list]:
    """
    Return the statements of the .sql file ``path``, without comments, the assertions
    (``--#assert``) of each one and the line of the file where each one starts.

    Args:
        numbers (list[int] | None): Only the statements with these numbers (``--statements``);
            the assertions of the others are not read.
        expectedHash (str | None): See ``readSqlFile``.

    Returns:
        tuple: (statements (list[str]), assertions (list[list[RowAssertion]]), lines
        (list[int | None])), one entry per statement; a line is None when it is not known.

    Raises:
        SilentRunError: The file cannot be read, has nothing to run or has an assertion
            that is not written in a known form.
    """
    text, _ = readSqlFile(path, expectedHash)
    statements = splitSqlStatements(cleanSql(text))
    if not statements:
        raise SilentRunError(f'The file {path} has no statement to run')
    chosen = checkNumbers(path, numbers, len(statements))
    starts = statementStarts(text)
    if numbers is not None and len(starts) != len(statements):
        #Not expected: a number could name another statement
        raise SilentRunError(f'The statements of the file {path} cannot be told apart')
    try:
        if numbers is None:
            assertions = statementAssertions(text)
        else:
            ranges = statementRanges(text, [starts[number - 1] for number in chosen])
            assertions = [entry for left, right in ranges for entry in statementAssertions(text[left:right])]
    except AssertionSyntaxError as exc:
        raise SilentRunError(f'The file {path} has an invalid assertion: {exc}') from exc
    if len(assertions) != len(chosen):
        #Not expected: the assertions could not be matched with the statements
        raise SilentRunError(f'The assertions of the file {path} cannot be matched with its statements')
    if len(starts) == len(statements):
        lines = [text.count('\n', 0, starts[number - 1]) + 1 for number in chosen]
    else:
        lines = [None] * len(chosen)
    return [statements[number - 1] for number in chosen], assertions, lines


def writtenParams(statements: list[str]) -> list[str]:
    """Return the parameters written in the statements (``'{year}'``), once each, in order of appearance."""
    return list(dict.fromkeys(f'{{{name}}}' for statement in statements
                              for name in re.findall(parameterPattern, statement)))


def bindParams(statements: list[str], params: dict) -> dict:
    """
    Return the value of each parameter written in the statements, keyed as written.

    A typed parameter (``{region:str}``) takes the value given for its name (``{region}``)
    or for the parameter as written; without one, it takes its default
    (``{d:date=today}``). A parameter without a value gets ``''``.
    """
    bound = {}
    for key in writtenParams(statements):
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


def describeParams(statements: list[str], params: dict) -> list[dict]:
    """
    Describe the parameters written in the statements, with the value that a run with ``params``
    gives them (``bindParams``), in order of appearance.

    Returns:
        list[dict]: For each one: ``key`` (as written, and its key in a parameter file), ``name``,
        ``type`` and ``default`` (None for an ordinary parameter), ``value``, ``origin``
        ('file', 'default' or None), ``missing`` and ``problem`` (why the value does not fit the
        type, or None).
    """
    described = []
    for key, value in bindParams(statements, params).items():
        spec = parameterSpec(key)
        given = params.get(key, '') or (params.get(f'{{{parameterName(key)}}}', '') if spec else '')
        missing = value == '' and not hasDefault(key)
        problems = [] if missing else invalidParameters({key: value})
        described.append({'key': key, 'name': parameterName(key), 'type': spec.kind if spec else None,
                          'default': spec.default if spec else None, 'value': None if missing else value,
                          'origin': 'file' if given != '' else 'default' if hasDefault(key) else None,
                          'missing': missing, 'problem': problems[0] if problems else None})
    return described


def listParameters(sqlPath, paramsFile=None, numbers: list[int] | None = None,
                   expectedHash: str | None = None) -> int:
    """
    Write the parameters of the .sql file ``sqlPath`` as JSON to the standard output
    (``--list-params``), as a run with the parameter file ``paramsFile`` would read them. Nothing
    is connected nor executed, and the values are not written to the debug log.

    The object holds ``schemaVersion``, ``file``, ``paramsFile`` and ``parameters``
    (``describeParams``).

    Args:
        numbers (list[int] | None): Only the parameters of these statements (``--statements``).
        expectedHash (str | None): See ``readSqlFile``.

    Returns:
        int: exitOk, also when a value is missing or invalid; exitInvalid when a file cannot be
        read, it is not the one expected or it has not a statement of ``numbers``.
    """
    try:
        text, _ = readSqlFile(sqlPath, expectedHash)
        statements = splitSqlStatements(cleanSql(text))
        statements = [statements[number - 1] for number in checkNumbers(sqlPath, numbers, len(statements))]
        params = readParamsFile(paramsFile) if paramsFile is not None else {}
    except SilentRunError as exc:
        #The message can have a part of the parameter file: it is not logged
        logging.error('Silent mode: the parameters were not listed, a file cannot be read')
        say(f'Error: {exc}', error=True)
        return exitInvalid
    parameters = describeParams(statements, params)
    say(json.dumps({'schemaVersion': parametersSchemaVersion, 'file': str(sqlPath),
                    'paramsFile': str(paramsFile) if paramsFile is not None else None,
                    'parameters': parameters}, ensure_ascii=False, indent=2))
    logging.info(f'Silent mode: {len(parameters)} parameters listed')
    return exitOk


def listStatements(sqlPath, dsn: str | None = None, settingsDir: Path | None = None, policy=None) -> int:
    """
    Write the statements of the .sql file ``sqlPath`` as JSON to the standard output
    (``--list-statements``), with what the window would ask before running them on ``dsn``.
    Nothing is connected nor executed, and the text of the statements is not logged.

    The object holds ``schemaVersion``, ``file``, ``sha256`` (of the bytes of the file), ``dsn``,
    ``review`` (``askFindings``: the user wants to be asked about the findings;
    ``confirmChanges``: the organization wants a confirmation of the changes in this data source;
    ``dataSourceName``: its name for people, or null) and ``statements``, one object for each:

    - ``number``: the one of the summary and of ``--statements``.
    - ``rangeStart`` and ``rangeEnd``: the cursor between them, both included, chooses it (F9).
    - ``textStart``: where it starts, after the comments; its line is the one of the summary.
    - ``findings``: the ``rule`` of each one and whether it is ``risky``.
    - ``changesData``: it is not known to only read.

    A position has ``line`` and ``column``, from 1; the columns are UTF-16 units. A line break of
    Windows is one, and the byte order mark does not count.

    Args:
        dsn (str | None): The name of the data source, which is not checked.
        settingsDir (Path | None): The settings of the user, for the review.
        policy (AdminPolicy | None): The administrator's policy; read from the system when None.

    Returns:
        int: exitOk, also without statements; exitInvalid when the file cannot be read.
    """
    try:
        text, fileHash = readSqlFile(sqlPath)
        statements = splitSqlStatements(cleanSql(text))
        starts = statementStarts(text)
        if len(starts) != len(statements):
            raise SilentRunError(f'The statements of the file {sqlPath} cannot be told apart')
    except SilentRunError as exc:
        logging.error(f'Silent mode: {exc}')
        say(f'Error: {exc}', error=True)
        return exitInvalid
    rules, confirm, problems = resolveQueryReview(readAppSettings(settingsDir), policy)
    for problem in problems:
        logging.warning(f'Silent mode: {problem}')
    source = dataSource(readInherited(settingsDir) if settingsDir is not None else None, dsn)
    findings = {}
    for finding in reviewStatements(statements, rules):
        findings.setdefault(finding.statement, []).append({'rule': finding.rule, 'risky': finding.risky})
    ranges = statementRanges(text, starts)
    listed = [{'number': number, 'rangeStart': left, 'rangeEnd': right, 'textStart': start,
               'findings': findings.get(number, []), 'changesData': changesData(statement)}
              for number, (statement, left, right, start) in enumerate(
                  zip(statements, linePositions(text, [left for left, _ in ranges]),
                      linePositions(text, [right for _, right in ranges]), linePositions(text, starts)), start=1)]
    say(json.dumps({'schemaVersion': statementsSchemaVersion, 'file': str(sqlPath), 'sha256': fileHash, 'dsn': dsn,
                    'review': {'askFindings': confirm, 'confirmChanges': bool(source.get(confirmChangesKey)),
                               'dataSourceName': source.get('name')},
                    'statements': listed}, ensure_ascii=False, indent=2))
    logging.info(f'Silent mode: {len(listed)} statements listed')
    return exitOk


#What to type for each type of parameter, in the questions of the console
kindTexts = {'str': 'text', 'num': 'number', 'list': 'texts separated by commas',
             'numlist': 'numbers separated by commas', 'date': 'YYYY-MM-DD, today, today-N or today+N'}


def hasConsole() -> bool:
    """
    Return whether a person can answer in the console: the standard input and the error output,
    where the questions are written, are both a console. Another program that runs LUCK gets the
    error of the missing parameters instead of a question that nobody answers.
    """
    try:
        return sys.stdin.isatty() and sys.stderr.isatty()
    except (AttributeError, ValueError):
        return False


def askInConsole(question: str) -> str | None:
    """Write `question` and return the line typed; None at the end of the input (``Ctrl+Z``, ``Ctrl+D``)."""
    sys.stderr.write(question)
    sys.stderr.flush()
    if sys.platform != 'win32':
        #polars installs a handler of Ctrl+C with which the system goes on reading the terminal: the
        ##line is waited for in short steps, so that Ctrl+C is attended at once and not after Enter
        while not select.select([sys.stdin], [], [], 0.2)[0]:
            continue
    line = sys.stdin.readline()
    return line.rstrip('\r\n') if line else None


def askMissingParams(statements: list[str], params: dict, ask) -> dict:
    """
    Ask for the value of each parameter without one, in order of appearance, until every one has
    a value that fits its type.

    Args:
        params (dict): The values given; not changed.
        ask (callable): Receives the question and returns the answer, None when there is none
            (``askInConsole``).

    Returns:
        dict: ``params`` and the answers. When the input ends, the parameters left stay without
        a value.
    """
    params = dict(params)
    missing = [entry for entry in describeParams(statements, params) if entry['missing']]
    if missing:
        say(f'Parameters without a value: {len(missing)}. Type each one and press Enter (Ctrl+C to cancel).',
            error=True)
    while missing:
        key, kind = missing[0]['key'], missing[0]['type']
        value = ask(f"  {key} ({kindTexts.get(kind, 'written in the query as it is typed')}): ")
        if value is None:
            say('', error=True)
            break
        if not value.strip():
            say('    A value is needed.', error=True)
            continue
        try:
            renderValue(key, value, backslash=False)
        except ParameterValueError as exc:
            say(f'    {exc}', error=True)
            continue
        params[key] = value
        missing = [entry for entry in describeParams(statements, params) if entry['missing']]
    return params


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
            session = yaml.safe_load(file)
        language, _ = sessionLanguage(session, {item.stem for item in Path(i18nDir).glob('*.yaml')})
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
    """Write a line to the console when there is one (``Luck.exe`` of Windows has none; ``Luck-cli.exe`` has one)."""
    stream = sys.stderr if error else sys.stdout
    if stream is not None:
        print(text, file=stream, flush=True)


def runSilent(sqlPath, dsn: str, paramsText: str | None = None, outputDir=None, logPath=None,
              settingsDir: Path | None = None, i18nDir: Path | None = None, connect=None,
              policy=None, paramsFile=None, outputFormat: str = 'csv', summaryPath=None,
              rowLimit: int | None = None, stop: StopRequest | None = None, ask=None,
              numbers: list[int] | None = None, expectedHash: str | None = None) -> int:
    """
    Run the statements of the .sql file ``sqlPath`` on the DSN ``dsn``.

    Args:
        sqlPath: The .sql file, in UTF-8.
        dsn (str): The ODBC data source name.
        paramsText (str): The parameters as a JSON object (``--params``).
        outputDir: Folder where each statement that returns rows is saved as
            ``<file name>-<number>.<format>``; created when missing. None discards the rows.
        logPath: File where the entry of each statement is appended (``--log``).
        settingsDir, i18nDir: Folders of the user's settings and of the language files,
            for the labels of the query log.
        connect: Function that opens the connection (``pyodbc.connect``; replaced in tests).
        policy (AdminPolicy): The administrator's policy, for the login timeout; read from the
            system when None.
        paramsFile: A parameter file (``--params-file``, a ``.sqlp``); the values of
            ``paramsText`` replace its values.
        outputFormat (str): 'csv', 'parquet' or 'ndjson' (``--format``).
        summaryPath: JSON file where the result of each statement is written (``--summary``);
            see ``writeSummary``.
        rowLimit (int): The most rows saved of each statement (``--limit``); None saves every row.
        stop (StopRequest): How another thread asks the run to stop (``--stop-on-stdin``).
        ask: Asks the user for the value of a parameter without one (``askInConsole``); without
            it, such a parameter ends the run with exitInvalid.
        numbers (list[int] | None): Run only the statements with these numbers (``--statements``),
            in the order of the file; the others are not in the summary.
        expectedHash (str | None): The SHA-256 that the file must have (``--expect-sha256``).

    Returns:
        int: The exit code (exitOk, exitSqlError, exitInvalid, exitNoConnection, exitAssertion
        or exitInterrupted).
    """
    started = datetime.now().isoformat(timespec='seconds')
    records = []
    #An unexpected error ends the process with code 1: the summary says the same
    code = exitSqlError
    try:
        code = runScript(sqlPath, dsn, paramsText, outputDir, logPath, settingsDir, i18nDir, connect,
                         policy, paramsFile, outputFormat, records, rowLimit, stop, ask, numbers, expectedHash)
    except KeyboardInterrupt:
        code = exitInterrupted
        raise
    finally:
        if summaryPath is not None:
            writeSummary(summaryPath, sqlPath, dsn, started, code, records)
    return code


def reportPackCheck(folder: Path, luckVersion: str) -> int:
    """
    Check the pack of `folder` and write what it has, its problems and its notes
    (``--check-pack``).

    Returns:
        int: exitOk when LUCK can use it, also with notes; exitInvalid when it has problems.
    """
    problems, notes, summary = checkPack(folder, luckVersion)
    if summary:
        say(f"{summary.pop('name')} {summary.pop('version')}".strip())
        say(', '.join(f'{kind}: {count}' for kind, count in summary.items()))
    for note in notes:
        say(f'Note: {note}')
    for problem in problems:
        say(f'Problem: {problem}', error=True)
    logging.info(f'Pack checked: {len(problems)} problems, {len(notes)} notes')
    say('LUCK can use the pack.' if not problems else 'LUCK cannot use the pack.', error=bool(problems))
    return exitInvalid if problems else exitOk


def reportPolicyCheck(path: Path) -> int:
    """
    Check the policy file `path` and write what it sets for every user, what it proposes and its
    problems (``--check-policy``).

    Returns:
        int: exitOk when it is right; exitInvalid when something of it is not used.
    """
    try:
        with open(path, 'r', encoding='utf-8') as file:
            content = checkPolicy(yaml.safe_load(file))
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        say(f'Problem: the file cannot be read, so LUCK would ignore it: {exc}', error=True)
        return exitInvalid
    for title, values in (('The user cannot change:', content.locked), ('Proposed, the user can change:', content.defaults)):
        if values:
            say(title)
            for name, value in values.items():
                say(f'  {name}: {valueText(value)}')
    if not content.locked and not content.defaults and not content.problems:
        say('The file changes nothing: every setting has the value of LUCK and the user can change it.')
    pack = {**content.defaults, **content.locked}.get('settings-pack')
    if pack and not (Path(path).resolve().parent / 'packs' / pack).is_dir():
        say(f"Note: the pack '{pack}' is not in the folder 'packs' next to the file")
    for problem in content.problems:
        say(f'Problem: {problem}', error=True)
    logging.info(f'Policy checked: {len(content.problems)} problems')
    say('LUCK can use the policy.' if not content.problems else 'LUCK would not use all of the policy.',
        error=bool(content.problems))
    return exitInvalid if content.problems else exitOk


def listDataSources(dataSources=None) -> int:
    """
    Write the ODBC data sources of the system, one per line with its driver (``--list-dsn``).

    Args:
        dataSources: Function that returns {name: driver} (``pyodbc.dataSources``; replaced
            in tests).

    Returns:
        int: exitOk, or exitNoConnection when the ODBC manager cannot be read.
    """
    dataSources = dataSources or pyodbc.dataSources
    try:
        sources = dataSources()
    except Exception as exc:
        from MyPackages.core.queryRunner import driverError
        logging.error(f'Silent mode: the ODBC data sources cannot be read: {driverError(exc)}')
        say(f'Error: the ODBC data sources cannot be read: {driverError(exc)}', error=True)
        return exitNoConnection
    if not sources:
        say(f'No ODBC data source is defined ({platform.system()}).')
    for name in sorted(sources, key=str.lower):
        say(f'{name}\t{sources[name]}')
    logging.info(f'Silent mode: {len(sources)} ODBC data sources listed')
    return exitOk


def checkDsn(dsn: str, settingsDir: Path | None = None, connect=None, policy=None) -> int:
    """
    Open and close a connection to the DSN ``dsn`` (``--check-dsn``), with the login timeout
    of the window, and tell whether it worked.

    Returns:
        int: exitOk when it connected, exitNoConnection when it did not, exitInvalid
        without a DSN.
    """
    from MyPackages.core.queryRunner import driverError
    connect = connect or pyodbc.connect
    if not dsn or not dsn.strip():
        say('Error: --check-dsn needs the name of a data source', error=True)
        return exitInvalid
    loginTimeout, source, problems = resolveLoginTimeout(readAppSettings(settingsDir), policy)
    for problem in problems:
        logging.warning(f'Silent mode: {problem}')
    start = time.perf_counter()
    try:
        conn = openConnection(f'DSN={dsn}', loginTimeout, connect)
    except Exception as exc:
        logging.error(f'Silent mode: the DSN {dsn} could not be connected: {driverError(exc)}')
        say(f'Error: the DSN {dsn} could not be connected: {driverError(exc)}', error=True)
        return exitNoConnection
    try:
        conn.close()
    except Exception as exc:
        logging.warning(f'Silent mode: the connection could not be closed: {driverError(exc)}')
    logging.info(f'Silent mode: the DSN {dsn} was connected')
    say(f'The DSN {dsn} was connected ({time.perf_counter() - start:.1f} s).')
    return exitOk


def writeSummary(summaryPath, sqlPath, dsn: str, started: str, exitCode: int, records: list) -> bool:
    """
    Write the summary of a silent run to ``summaryPath`` as JSON, for other tools.

    The object holds ``schemaVersion`` (raised when a field changes meaning or is removed),
    ``file``, ``dsn``, ``started`` and ``finished`` (ISO times), ``exitCode`` and
    ``statements``: one object per statement of the file (only the chosen ones, with
    ``--statements``), with ``number``, ``line`` (where
    it starts in the file; null when unknown), ``status`` ('executed', 'failed',
    'assertion-failed', 'stopped' or 'not-run'), ``seconds``, ``rows`` (the rows saved or
    counted; null when they were not read), ``truncated`` (whether ``--limit`` left rows of the
    result out of the saved file), ``separator`` (of the saved CSV) and ``columns`` (of the saved
    file: ``name`` and ``numeric``), null without them, ``error``, ``output`` (the saved file) and
    ``warnings``: one object per column of numbers saved as exact text, with ``column`` and
    ``textNumber`` (the reason: 'too-many-digits', 'not-finite' or 'not-convertible').
    A failure to write it is logged and told, without changing the exit code.

    Returns:
        bool: Whether the file was written.
    """
    summary = {'schemaVersion': summarySchemaVersion, 'file': str(sqlPath), 'dsn': dsn,
               'started': started, 'finished': datetime.now().isoformat(timespec='seconds'),
               'exitCode': exitCode, 'statements': records}
    try:
        Path(summaryPath).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    except OSError as exc:
        logging.error(f'Silent mode: the summary {summaryPath} cannot be written: {exc}')
        say(f'Error: the summary {summaryPath} cannot be written: {exc}', error=True)
        return False
    return True


def runScript(sqlPath, dsn, paramsText, outputDir, logPath, settingsDir, i18nDir, connect, policy,
              paramsFile, outputFormat, records, rowLimit=None, stop=None, ask=None, numbers=None,
              expectedHash=None) -> int:
    """Run the file as ``runSilent`` describes, adding to ``records`` the result of each statement."""
    connect = connect or pyodbc.connect
    sqlPath = Path(sqlPath)
    logging.info(f'Silent mode: running {sqlPath.name} on the DSN {dsn}')
    try:
        if not dsn or not dsn.strip():
            raise SilentRunError('--dsn is required in silent mode')
        if outputFormat not in outputFormats:
            raise SilentRunError(f"--format must be one of {', '.join(outputFormats)}")
        params = readParamsFile(paramsFile) if paramsFile is not None else {}
        params.update(parseParams(paramsText))
        statements, assertions, lines = readScriptDetails(sqlPath, numbers, expectedHash)
        numbers = sorted(numbers) if numbers is not None else list(range(1, len(statements) + 1))
        if ask is not None:
            params = askMissingParams(statements, params, ask)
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

    #Before the connection: loading them is not part of the time of a statement
    from MyPackages.core.queryRunner import driverError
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
        #How the data source reads a backslash is known once it is connected
        backslash = askBackslashRule(conn) if needsQuoteRule(params) else None
        invalid = invalidParameters(params, backslash=backslash)
        if invalid:
            closeConnection(conn)
            message = f'Parameters with an invalid value: {"; ".join(invalid)}; nothing was run'
            logging.error(f'Silent mode: {message}')
            say(f'Error: {message}', error=True)
            return exitInvalid
        try:
            return runStatements(conn, statements, params, sqlPath, outputDir, logFile, labels,
                                 assertions=assertions, outputFormat=outputFormat, records=records,
                                 lines=lines, backslash=backslash, rowLimit=rowLimit, stop=stop, numbers=numbers)
        finally:
            #The statements after the one that stopped the run
            for index in range(len(records), len(statements)):
                records.append(statementRecord(numbers[index], lines[index], 'not-run'))
            closeConnection(conn)
    finally:
        if logFile is not None:
            try:
                logFile.close()
            except OSError as exc:
                logging.error(f'Silent mode: the log file could not be closed: {exc}')


def askBackslashRule(conn) -> bool | None:
    """Return how `conn` reads a backslash (``backslashRule``), asked on a cursor of its own."""
    from MyPackages.core.queryRunner import backslashRule
    cursor = conn.cursor()
    try:
        return backslashRule(conn, cursor)
    finally:
        cursor.close()


def closeConnection(conn) -> None:
    """Close the connection of a run; a failure is only logged."""
    try:
        conn.close()
    except Exception as exc:
        from MyPackages.core.queryRunner import driverError
        logging.warning(f'Silent mode: the connection could not be closed: {driverError(exc)}')


def checkRows(cursor, result, assertions) -> tuple[str, int | None]:
    """
    Check the assertions of the statement just run, on all its rows: the ones not fetched (all
    of them, or those that ``--limit`` left out) are counted on ``cursor``.

    Returns:
        tuple: ('' when its rows meet them, or the message of the failure; the rows: the ones
        fetched or, without them or in a failure, all; None when they were not read).

    Raises:
        Exception: The error of the driver while the rows are counted.
    """
    fetched = result.frame.height if result.frame is not None else None
    if not assertions:
        return '', fetched
    from MyPackages.core.queryRunner import countRows
    rows = fetched if fetched is not None else countRows(cursor)
    if result.truncated:
        #The row read past the limit, and the rest
        rows += 1 + (countRows(cursor) or 0)
    texts = ', '.join(assertion.text for assertion in assertions)
    if rows is None:
        return f'Assertion needs a statement that returns rows: {texts}', None
    failed = failedAssertions(assertions, rows)
    if failed:
        return f'Assertion not met: {", ".join(assertion.text for assertion in failed)} ({rows} rows)', rows
    return '', fetched if fetched is not None else rows


def statementRecord(number: int, line, status: str, seconds: float | None = None, rows=None,
                    error: str = '', output=None, textNumbers: dict | None = None,
                    truncated: bool = False, separator: str | None = None, frame=None) -> dict:
    """Return the entry of one statement in the summary of a silent run (see ``writeSummary``)."""
    return {'number': number, 'line': line, 'status': status,
            'seconds': round(seconds, 3) if seconds is not None else None, 'rows': rows,
            'truncated': truncated, 'separator': separator,
            'columns': [{'name': name, 'numeric': dataType.is_numeric()} for name, dataType in frame.schema.items()]
                       if frame is not None else None,
            'error': error or None, 'output': str(output) if output is not None else None,
            'warnings': [{'column': column, 'textNumber': reason}
                         for column, reason in (textNumbers or {}).items()]}

#How the console names the reason of a column of numbers kept as exact text
textNumberReasons = {'too-many-digits': 'more than 38 digits', 'not-finite': 'NaN or infinity',
                     'not-convertible': 'it could not be read as its type'}


def runStatements(conn, statements, params, sqlPath, outputDir, logFile, labels, assertions=None,
                  outputFormat: str = 'csv', records=None, lines=None, backslash: bool | None = None,
                  rowLimit: int | None = None, stop: StopRequest | None = None,
                  numbers: list[int] | None = None) -> int:
    """
    Run the statements in order on ``conn``; stop at the first that fails, or whose rows do
    not meet its assertions (``assertions``: one list per statement, None for none). The rows
    are saved in ``outputFormat``, at most ``rowLimit`` of each statement. The result of each statement run is added to ``records``
    (see ``statementRecord``), with its line in ``lines``. When ``logFile`` cannot be written,
    the run goes on without it. ``backslash``: how the engine reads one (``backslashRule``).
    ``numbers``: the number of each statement in its file, when only some of them run.

    When ``stop`` is requested, the statement that runs is cancelled: if it ends with an error it
    is ``stopped``, with the text of the driver; if it ended well before the cancel, it is
    ``executed``. No other statement starts. Return the exit code.
    """
    from MyPackages.ResultExport import writeResult
    from MyPackages.core.queryRunner import driverError, runStatement
    stop = stop or StopRequest()
    total = len(statements)
    assertions = assertions or [[] for _ in statements]
    records = records if records is not None else []
    lines = lines or [None] * total
    numbers = numbers or list(range(1, total + 1))
    last = numbers[-1]
    cursor = conn.cursor()
    try:
        for index, (number, statement) in enumerate(zip(numbers, statements)):
            if not stop.begin(cursor):
                logging.warning(f'Silent mode: stopped by request before statement {number} of {last}')
                say(f'Stopped by request: the statements from {number} to {last} did not run', error=True)
                return exitInterrupted
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            start = time.perf_counter()
            saved = None
            rows = None
            truncated = False
            separator = None
            textNumbers = {}
            stopped = False
            #The query that runs, with its parameters, as the log of the window records it
            query = applyParams(statement, params, backslash=backslash)
            try:
                #The runner of the window: the rows are fetched only to be saved
                result = runStatement(cursor, query, fetch=outputDir is not None, limit=rowLimit)
                error = result.error
                textNumbers = result.textNumbers
                #As in the window, rows that do not meet the assertions are not saved
                failed, rows = checkRows(cursor, result, assertions[index]) if not error else ('', None)
                #From here nothing runs in the database
                stopped = stop.end() and bool(error)
                if result.frame is not None and not failed:
                    saved = Path(outputDir) / f'{sqlPath.stem}-{number:02d}{outputFormats[outputFormat]}'
                    separator = defaultCsvSeparator() if outputFormat == 'csv' else None
                    writeResult(result.frame, str(saved), outputFormat, separator)
                    truncated = result.truncated
            except KeyboardInterrupt:
                try:
                    cursor.cancel()
                except Exception as exc:
                    logging.warning(f'Silent mode: the query could not be cancelled: {driverError(exc)}')
                logging.warning(f'Silent mode: stopped by the user at statement {number} of {last}')
                say(f'[{number}/{last}] Stopped by the user', error=True)
                records.append(statementRecord(number, lines[index], 'stopped',
                                               time.perf_counter() - start))
                return exitInterrupted
            except Exception as exc:
                #With the description, a decimal that cannot be read while counting gets a clear
                #message (a closed pyodbc cursor has none)
                error = driverError(exc, getattr(cursor, 'description', None))
                failed = ''
                saved = None
                separator = None
                #The rows were being counted, or saved: only the first can be cancelled
                stopped = stop.cursor is not None and stop.end()
            elapsed = time.perf_counter() - start
            seconds = int(elapsed)
            error = error or failed
            if stopped:
                logging.warning(f'Silent mode: stopped by request at statement {number} of {last}: {error}')
                say(f'[{number}/{last}] Stopped by request ({seconds} s): {error}', error=True)
                records.append(statementRecord(number, lines[index], 'stopped', elapsed, error=error))
                return exitInterrupted
            status = labels['failed'] if error else labels['executed']
            #The result first: whatever happens to the log, the summary knows that it ran
            records.append(statementRecord(
                number, lines[index], ('assertion-failed' if failed else 'failed') if error else 'executed',
                elapsed, rows, error, saved, textNumbers, truncated,
                separator, result.frame if saved is not None else None))
            if logFile is not None:
                try:
                    logFile.write(formatLogEntry(labels, timestamp, query, labels['kind'], status,
                                                 error, f'{seconds} s', labels['failed']))
                    logFile.flush()
                except OSError as exc:
                    #A log that cannot be written does not stop the statements left
                    logging.error(f'Silent mode: the log file cannot be written: {exc}')
                    say(f'Error: the log file cannot be written, the run goes on without it: {exc}', error=True)
                    logFile = None
            if error:
                logging.error(f'Silent mode: statement {number} of {last} failed ({seconds} s): {error}')
                say(f'[{number}/{last}] Failed ({seconds} s): {error}', error=True)
                if index + 1 < total:
                    say(f'The {total - index - 1} following statements did not run.', error=True)
                return exitAssertion if failed else exitSqlError
            detail = f', rows saved in {saved}' if saved else ''
            logging.info(f'Silent mode: statement {number} of {last} executed ({seconds} s){detail}')
            say(f'[{number}/{last}] Executed ({seconds} s){detail}')
            if truncated:
                say(f'    Only the first {rows} rows were saved (--limit): the result has more')
            #Numbers saved as exact text: they are not numbers in the saved file
            for column, reason in textNumbers.items():
                say(f"    Column '{column}' saved as exact text: {textNumberReasons.get(reason, reason)}")
    finally:
        #No cancel reaches the cursor from here on
        stop.end()
        try:
            cursor.close()
        except Exception as exc:
            logging.warning(f'Silent mode: the cursor could not be closed: {driverError(exc)}')
    logging.info(f'Silent mode: {total} statements executed')
    return exitOk
