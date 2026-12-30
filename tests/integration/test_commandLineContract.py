# SPDX-License-Identifier: GPL-3.0-or-later
"""The command line as another program uses it: a process, its exit code, its streams and files.

``test_silentRun.py`` checks the functions of the silent mode. These tests start the real
command line in a process of its own, on a simulated driver
(``helpers/simulatedCommandLine.py``), and check what an integration such as an editor
extension relies on. Changing one of them changes the public contract.
"""
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

import polars as pl
import pytest

commandLine = Path(__file__).resolve().parents[1] / 'helpers' / 'simulatedCommandLine.py'
processLimit = 60

summaryFields = {'schemaVersion', 'file', 'dsn', 'started', 'finished', 'exitCode', 'statements'}
statementFields = {'number', 'line', 'status', 'seconds', 'rows', 'truncated', 'separator', 'columns', 'error',
                   'output', 'warnings'}


@pytest.fixture
def luck(tmp_path):
    """Run the command line in ``tmp_path``; ``encoding`` replaces the one that LUCK gives its output."""
    def run(*arguments, encoding=None):
        environment = {name: value for name, value in os.environ.items()
                       if name not in ('PYTHONIOENCODING', 'PYTHONUTF8')}
        if encoding:
            environment['PYTHONIOENCODING'] = encoding
        return subprocess.run([sys.executable, str(commandLine), *map(str, arguments)], cwd=tmp_path,
                              env=environment, capture_output=True, encoding=encoding or 'utf-8',
                              timeout=processLimit)
    return run


def writeSql(folder, text, name='report.sql'):
    path = folder / name
    path.write_text(text, encoding='utf-8')
    return path


def readSummary(path):
    return json.loads(path.read_text(encoding='utf-8'))


def testARunGivesItsSummaryAndItsFiles(luck, tmp_path):
    sqlPath = writeSql(tmp_path, "-- Report\nCREATE TABLE t (n INT);\n\n/* rows */\nSELECT 'a' AS n UNION SELECT 'b';\n")
    summaryPath = tmp_path / 'summary.json'

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--output', tmp_path / 'out',
                  '--summary', summaryPath)

    assert (result.returncode, result.stderr) == (0, '')
    summary = readSummary(summaryPath)
    assert set(summary) == summaryFields
    assert (summary['schemaVersion'], summary['exitCode']) == (1, 0)
    assert (summary['file'], summary['dsn']) == (str(sqlPath), 'LUCK_DEMO')
    assert all(set(statement) == statementFields for statement in summary['statements'])
    saved = tmp_path / 'out' / 'report-02.csv'
    assert [(entry['line'], entry['status'], entry['rows'], entry['output']) for entry in summary['statements']] == [
        (2, 'executed', None, None), (5, 'executed', 2, str(saved))]
    assert saved.read_text(encoding='utf-8').split() == ['n', 'a', 'b']


def testAFailureNamesTheLineOfItsStatement(luck, tmp_path):
    sqlPath = writeSql(tmp_path, 'SELECT 1;\n\n-- The table does not exist\nSELECT *\nFROM missing;\nSELECT 3;\n')
    summaryPath = tmp_path / 'summary.json'

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--summary', summaryPath)

    assert result.returncode == 1
    summary = readSummary(summaryPath)
    assert summary['exitCode'] == 1
    assert [(entry['line'], entry['status']) for entry in summary['statements']] == [
        (1, 'executed'), (4, 'failed'), (6, 'not-run')]
    assert 'missing' in summary['statements'][1]['error']


def testAnAssertionNotMetEndsWithCode4(luck, tmp_path):
    sqlPath = writeSql(tmp_path, '--#assert empty\nSELECT 1;\n')
    summaryPath = tmp_path / 'summary.json'

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--summary', summaryPath)

    assert result.returncode == 4
    [statement] = readSummary(summaryPath)['statements']
    assert (statement['line'], statement['status'], statement['rows']) == (2, 'assertion-failed', 1)


@pytest.mark.parametrize('text, dsn, code', [
    ('SELECT {year};', 'LUCK_DEMO', 2),
    ('-- nothing to run\n', 'LUCK_DEMO', 2),
    ('SELECT 1;', 'NO_SUCH_DSN', 3),
])
def testARunThatDoesNotStartHasASummaryWithoutStatements(luck, tmp_path, text, dsn, code):
    summaryPath = tmp_path / 'summary.json'

    result = luck('--silent', '--path', writeSql(tmp_path, text), '--dsn', dsn, '--summary', summaryPath)

    assert result.returncode == code
    assert result.stderr.startswith('Error: ')
    summary = readSummary(summaryPath)
    assert (summary['exitCode'], summary['statements']) == (code, [])


@pytest.mark.parametrize('arguments', [
    ('--path', 'missing.sql', '--dsn', 'LUCK_DEMO'),
    ('--path', 'report.sql'),
    ('--path', 'report.sql', '--dsn', 'LUCK_DEMO', '--params', '{year'),
    ('--path', 'report.sql', '--dsn', 'LUCK_DEMO', '--params-file', 'missing.sqlp'),
    ('--path', 'report.sql', '--dsn', 'LUCK_DEMO', '--format', 'csv'),
])
def testARefusedCommandLineLeavesTheSummaryAsItWas(luck, tmp_path, arguments):
    """The summary of an earlier run stays: a caller must use a new file for each run."""
    writeSql(tmp_path, 'SELECT 1;')
    summaryPath = tmp_path / 'summary.json'
    summaryPath.write_text('earlier', encoding='utf-8')

    result = luck('--silent', *arguments, '--summary', summaryPath)

    assert result.returncode == 2
    assert 'error: ' in result.stderr
    assert summaryPath.read_text(encoding='utf-8') == 'earlier'


def testRelativePathsAreGivenBackAsTheyWereWritten(luck, tmp_path):
    writeSql(tmp_path, 'SELECT 1;')

    result = luck('--silent', '--path', 'report.sql', '--dsn', 'LUCK_DEMO', '--output', 'out',
                  '--summary', 'summary.json')

    assert result.returncode == 0
    summary = readSummary(tmp_path / 'summary.json')
    assert summary['file'] == 'report.sql'
    assert summary['statements'][0]['output'] == str(Path('out', 'report-01.csv'))


def testTheParameterFileIsUsedOnlyWhenItIsGiven(luck, tmp_path):
    sqlPath = writeSql(tmp_path, 'SELECT {year};')
    parameters = tmp_path / 'report.sqlp'
    parameters.write_text("'{year}': '2026'\n", encoding='utf-8')

    assert luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO').returncode == 2
    assert luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--params-file', parameters).returncode == 0


def testAFileThatIsNotUtf8RunsNothing(luck, tmp_path):
    sqlPath = tmp_path / 'report.sql'
    sqlPath.write_bytes(b"SELECT '\xf1';")
    summaryPath = tmp_path / 'summary.json'

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--summary', summaryPath)

    assert result.returncode == 2
    assert readSummary(summaryPath)['statements'] == []


def testALogThatCannotBeOpenedRunsNothing(luck, tmp_path):
    summaryPath = tmp_path / 'summary.json'

    result = luck('--silent', '--path', writeSql(tmp_path, 'SELECT 1;'), '--dsn', 'LUCK_DEMO',
                  '--log', tmp_path / 'missing' / 'run.log', '--summary', summaryPath)

    assert result.returncode == 2
    assert readSummary(summaryPath)['statements'] == []


def testASummaryThatCannotBeWrittenKeepsTheCodeOfTheRun(luck, tmp_path):
    """The statements already ran: a caller must check that the file exists."""
    summaryPath = tmp_path / 'missing' / 'summary.json'

    result = luck('--silent', '--path', writeSql(tmp_path, 'SELECT 1;'), '--dsn', 'LUCK_DEMO',
                  '--summary', summaryPath)

    assert result.returncode == 0
    assert 'cannot be written' in result.stderr
    assert not summaryPath.exists()


def testASavedFileOfTheSameNameIsReplacedAndTheOthersStay(luck, tmp_path):
    output = tmp_path / 'out'
    output.mkdir()
    for name in ('report-01.csv', 'report-02.csv'):
        (output / name).write_text('earlier', encoding='utf-8')

    result = luck('--silent', '--path', writeSql(tmp_path, "SELECT 'a' AS n;"), '--dsn', 'LUCK_DEMO',
                  '--output', output)

    assert result.returncode == 0
    assert (output / 'report-01.csv').read_text(encoding='utf-8').split() == ['n', 'a']
    assert (output / 'report-02.csv').read_text(encoding='utf-8') == 'earlier'


def testTheDataSourcesAreListedAsNameTabDriver(luck):
    result = luck('--list-dsn')

    assert (result.returncode, result.stderr) == (0, '')
    assert result.stdout.splitlines() == ['LUCK_DEMO\tSimulated driver', 'LUCK_\u540d\tSimulated driver']


@pytest.mark.parametrize('dsn, code', [('LUCK_DEMO', 0), ('NO_SUCH_DSN', 3)])
def testADataSourceIsChecked(luck, dsn, code):
    assert luck('--check-dsn', dsn).returncode == code


@pytest.mark.parametrize('identifier, code', [('acme', 0), ('other', 2)])
def testAPackIsChecked(luck, tmp_path, identifier, code):
    (tmp_path / 'acme').mkdir()
    (tmp_path / 'acme' / 'pack.yaml').write_text(f'id: {identifier}\nname: Acme\nformat: 1\n', encoding='utf-8')
    assert luck('--check-pack', tmp_path / 'acme').returncode == code


@pytest.mark.parametrize('value, code', [(30, 0), ('many', 2)])
def testAPolicyIsChecked(luck, tmp_path, value, code):
    (tmp_path / 'policy.yaml').write_text(f'login-timeout: {{value: {value}, user-can-change: no}}\n', encoding='utf-8')
    result = luck('--check-policy', tmp_path / 'policy.yaml')
    assert result.returncode == code
    assert ('login-timeout: 30' in result.stdout) is (code == 0)


@pytest.mark.skipif(sys.platform == 'win32', reason='Windows has no SIGINT for another process')
def testAnInterruptedRunWritesItsSummary(tmp_path):
    sqlPath = writeSql(tmp_path, 'SELECT 1;\nSELECT WAIT_FOR_STOP;\nSELECT 3;\n')
    summaryPath = tmp_path / 'summary.json'
    process = subprocess.Popen([sys.executable, str(commandLine), '--silent', '--path', str(sqlPath),
                                '--dsn', 'LUCK_DEMO', '--summary', str(summaryPath)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, encoding='utf-8')
    try:
        assert process.stderr.readline().strip() == 'waiting'
        process.send_signal(signal.SIGINT)
        process.communicate(timeout=processLimit)
    finally:
        process.kill()

    assert process.returncode == 130
    summary = readSummary(summaryPath)
    assert summary['exitCode'] == 130
    assert [entry['status'] for entry in summary['statements']] == ['executed', 'stopped', 'not-run']


def testANameOutsideTheCodePageDoesNotStopTheRun(luck, tmp_path):
    """An encoding chosen for the output is kept, and the characters it lacks are escaped."""
    sqlPath = writeSql(tmp_path, 'SELECT 1;\nSELECT 2;\n', name='report \u540d.sql')

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--output', tmp_path / 'out',
                  encoding='cp1252')

    assert result.returncode == 0
    assert 'report \\u540d-02.csv' in result.stdout


def testTheOutputReadByAnotherProgramIsUtf8(luck, tmp_path):
    sqlPath = writeSql(tmp_path, 'SELECT 1;\nSELECT 2;\n', name='report \u540d.sql')
    summaryPath = tmp_path / 'summary.json'

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--output', tmp_path / 'out',
                  '--summary', summaryPath)

    assert (result.returncode, result.stderr) == (0, '')
    assert 'report \u540d-02.csv' in result.stdout
    summary = readSummary(summaryPath)
    assert summary['exitCode'] == 0
    assert [entry['status'] for entry in summary['statements']] == ['executed', 'executed']


def testTheListOfDataSourcesIsCompleteInAnEncodingThatLacksAName(luck):
    result = luck('--list-dsn', encoding='cp1252')

    assert (result.returncode, result.stderr) == (0, '')
    assert result.stdout.splitlines() == ['LUCK_DEMO\tSimulated driver', 'LUCK_\\u540d\tSimulated driver']


@pytest.mark.skipif(sys.platform == 'win32', reason='Windows takes the language from its settings')
def testACsvIsSavedWithoutTheLanguageOfTheSystem(luck, tmp_path, monkeypatch):
    """Over SSH and in containers the language of the session is often not installed."""
    monkeypatch.setenv('LC_ALL', 'xx_YY.UTF-8')
    sqlPath = writeSql(tmp_path, 'SELECT 1 AS a, 2 AS b;\n')

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--output', tmp_path / 'out')

    assert (result.returncode, result.stderr) == (0, '')
    assert (tmp_path / 'out' / 'report-01.csv').read_text(encoding='utf-8').splitlines()[0] == 'a,b'


@pytest.mark.parametrize('debug', [False, True])
@pytest.mark.parametrize('arguments', [('--silent', '--path', 'report.sql', '--dsn', 'LUCK_DEMO'),
                                       ('--list-dsn',), ('--check-dsn', 'LUCK_DEMO')])
def testTheDebugOptionWritesMoreDetailsButNotTheQueries(luck, tmp_path, arguments, debug):
    writeSql(tmp_path, "SELECT 'a private value';\n")

    result = luck(*arguments, *(['--debug'] if debug else []))

    assert result.returncode == 0
    root = Path(os.environ['LOCALAPPDATA' if sys.platform == 'win32' else 'XDG_DATA_HOME'])
    text = (root / 'Luck' / 'Logs' / 'Luck-Debug.log').read_text(encoding='utf-8')
    assert ('[DEBUG]' in text) is debug
    assert 'a private value' not in text


def numbers(count):
    """A query that returns the rows 1 to `count`."""
    return f'WITH RECURSIVE t(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM t WHERE n < {count}) SELECT n FROM t'


def savedRows(path):
    """The rows of a file saved by the silent mode, whatever its format."""
    reader = {'.csv': pl.read_csv, '.parquet': pl.read_parquet, '.ndjson': pl.read_ndjson}[Path(path).suffix]
    return reader(path)['n'].to_list()


@pytest.mark.parametrize('outputFormat', ['csv', 'parquet', 'ndjson'])
def testTheLimitSavesAtMostItsRows(luck, tmp_path, outputFormat):
    """One row less than the limit, the limit, one more, and a statement without rows."""
    sqlPath = writeSql(tmp_path, ';\n'.join([*(numbers(count) for count in (4, 5, 6)), 'CREATE TABLE x (n INT)']))
    summaryPath = tmp_path / 'summary.json'

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--output', tmp_path / 'out',
                  '--format', outputFormat, '--limit', 5, '--summary', summaryPath)

    assert (result.returncode, result.stderr) == (0, '')
    summary = readSummary(summaryPath)
    assert summary['schemaVersion'] == 1
    assert [(entry['rows'], entry['truncated']) for entry in summary['statements']] == [
        (4, False), (5, False), (5, True), (None, False)]
    assert [savedRows(entry['output']) for entry in summary['statements'][:3]] == [
        [1, 2, 3, 4], [1, 2, 3, 4, 5], [1, 2, 3, 4, 5]]
    assert result.stdout.count('Only the first 5 rows were saved') == 1


def testWithoutTheLimitEveryRowIsSaved(luck, tmp_path):
    summaryPath = tmp_path / 'summary.json'

    luck('--silent', '--path', writeSql(tmp_path, numbers(12000)), '--dsn', 'LUCK_DEMO',
         '--output', tmp_path / 'out', '--summary', summaryPath)

    [entry] = readSummary(summaryPath)['statements']
    assert (entry['rows'], entry['truncated'], len(savedRows(entry['output']))) == (12000, False, 12000)


@pytest.mark.parametrize('condition, code', [('rows >= 12000', 0), ('rows >= 12001', 4), ('empty', 4)])
@pytest.mark.parametrize('limit', [(), ('--limit', 5), ('--limit', 12000)])
def testAnAssertionChecksEveryRowWithAndWithoutTheLimit(luck, tmp_path, condition, code, limit):
    sqlPath = writeSql(tmp_path, f'--#assert {condition}\n{numbers(12000)};')
    summaryPath = tmp_path / 'summary.json'

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--output', tmp_path / 'out',
                  '--summary', summaryPath, *limit)

    assert result.returncode == code
    [entry] = readSummary(summaryPath)['statements']
    if code:
        #Nothing is saved: the rows are the ones that did not meet the assertion
        assert (entry['rows'], entry['truncated'], entry['output']) == (12000, False, None)
        assert '(12000 rows)' in entry['error']
    else:
        assert (entry['rows'], entry['truncated']) == ((5, True) if limit == ('--limit', 5) else (12000, False))


def testAnInvalidLimitRunsNothing(luck, tmp_path):
    result = luck('--silent', '--path', writeSql(tmp_path, 'SELECT 1;'), '--dsn', 'LUCK_DEMO',
                  '--output', tmp_path / 'out', '--limit', 0)

    assert result.returncode == 2 and 'whole number from 1' in result.stderr
    assert not (tmp_path / 'out').exists()


def startRun(tmp_path, text, *options, stdin=subprocess.PIPE):
    """Start a silent run as another program does; return the process and its summary file."""
    summaryPath = tmp_path / 'summary.json'
    process = subprocess.Popen([sys.executable, str(commandLine), '--silent', '--path', str(writeSql(tmp_path, text)),
                                '--dsn', 'LUCK_DEMO', '--summary', str(summaryPath), *options],
                               stdin=stdin, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    return process, summaryPath


@pytest.mark.parametrize('line', [b'stop\n', b'stop\r\n', b'other\nstop\nstop\n'])
def testTheLineStopCancelsTheRun(tmp_path, line):
    process, summaryPath = startRun(tmp_path, 'SELECT 1;\nSELECT WAIT_FOR_STOP;\nSELECT 3;\n', '--stop-on-stdin')
    try:
        assert process.stderr.readline().strip() == b'waiting'
        process.stdin.write(line)
        process.stdin.flush()                    #the input stays open
        assert process.wait(processLimit) == 130
    finally:
        process.kill()
        process.communicate()

    summary = readSummary(summaryPath)
    assert summary['exitCode'] == 130
    assert [entry['status'] for entry in summary['statements']] == ['executed', 'stopped', 'not-run']
    assert 'cancelled' in summary['statements'][1]['error']


@pytest.mark.parametrize('options', [(), ('--stop-on-stdin',)])
@pytest.mark.parametrize('stdin', [subprocess.PIPE, subprocess.DEVNULL])
def testTheRunEndsNormallyWithoutARequest(tmp_path, options, stdin):
    """Also while the thread waits for an input that never comes, or without any input."""
    process, summaryPath = startRun(tmp_path, 'SELECT 1;\nSELECT 2;\n', *options, stdin=stdin)
    try:
        assert process.wait(processLimit) == 0
        assert process.stderr.read() == b''
    finally:
        process.kill()
        process.communicate()

    assert [entry['status'] for entry in readSummary(summaryPath)['statements']] == ['executed', 'executed']


def testTheEndOfTheInputDoesNotStopTheRun(tmp_path):
    process, summaryPath = startRun(tmp_path, 'SELECT WAIT_FOR_STOP;\n', '--stop-on-stdin')
    try:
        assert process.stderr.readline().strip() == b'waiting'
        process.stdin.close()
        with pytest.raises(subprocess.TimeoutExpired):
            process.wait(1.5)
    finally:
        process.kill()
        process.wait()
        process.stderr.close()

    assert not summaryPath.exists()


def testTheParametersOfAFileAreListed(luck, tmp_path):
    sqlPath = writeSql(tmp_path, "SELECT {name:str}, {n:num=1};\n")
    values = tmp_path / 'values.sqlp'
    values.write_text('{"name": "a private \U0001f600"}', encoding='utf-8')

    result = luck('--list-params', sqlPath, '--params-file', values, '--debug')

    assert (result.returncode, result.stderr) == (0, '')
    content = json.loads(result.stdout)
    assert set(content) == {'schemaVersion', 'file', 'paramsFile', 'parameters'}
    assert set(content['parameters'][0]) == {'key', 'name', 'type', 'default', 'value', 'origin', 'missing', 'problem'}
    assert [entry['value'] for entry in content['parameters']] == ['a private \U0001f600', '1']
    root = Path(os.environ['LOCALAPPDATA' if sys.platform == 'win32' else 'XDG_DATA_HOME'])
    assert 'private' not in (root / 'Luck' / 'Logs' / 'Luck-Debug.log').read_text(encoding='utf-8')


@pytest.mark.parametrize('stdin', [subprocess.PIPE, subprocess.DEVNULL])
def testAnotherProgramIsNeverAsked(tmp_path, stdin):
    process, summaryPath = startRun(tmp_path, 'SELECT {year};\n', stdin=stdin)
    try:
        assert process.wait(processLimit) == 2
        assert b'Parameters without a value: {year}; nothing was run' in process.stderr.read()
    finally:
        process.kill()
        process.communicate()

    assert readSummary(summaryPath)['statements'] == []


@pytest.mark.skipif(sys.platform == 'win32', reason='Windows has no pseudo-terminal in Python')
@pytest.mark.parametrize('typed, code, states', [
    (b'x\n5\n', 0, ['executed']), (b'\x04', 2, []), (b'\x03', 130, [])])
def testAPersonInATerminalIsAsked(tmp_path, typed, code, states):
    """A real terminal: a wrong answer and a right one, Ctrl+D and Ctrl+C."""
    import pty
    summaryPath = tmp_path / 'summary.json'
    arguments = ['--silent', '--path', str(writeSql(tmp_path, 'SELECT {n:num};')), '--dsn', 'LUCK_DEMO',
                 '--summary', str(summaryPath)]
    child, terminal = pty.fork()
    if child == 0:
        os.execv(sys.executable, [sys.executable, str(commandLine), *arguments])
    output = b''
    while b'(number): ' not in output:
        output += os.read(terminal, 1024)
    os.write(terminal, typed)
    try:
        while data := os.read(terminal, 1024):
            output += data
    except OSError:
        pass                                     #Linux closes the terminal with the process
    _, status = os.waitpid(child, 0)
    os.close(terminal)

    assert os.waitstatus_to_exitcode(status) == code
    assert b'{n:num}' in output and (b"'x' is not a number" in output) is (code == 0)
    summary = readSummary(summaryPath)
    assert (summary['exitCode'], [entry['status'] for entry in summary['statements']]) == (code, states)


#The statements of a file
#------------------------------------------------------------
def listStatements(luck, sqlPath, *arguments):
    result = luck('--list-statements', sqlPath, *arguments)
    assert (result.returncode, result.stderr) == (0, '')
    return json.loads(result.stdout)


def testTheStatementsOfAFileAreListedWithoutConnecting(luck, tmp_path):
    sqlPath = writeSql(tmp_path, '-- one\nSELECT 1;\nDELETE FROM t;\n')

    listed = listStatements(luck, sqlPath, '--dsn', 'NO_SUCH_DSN')

    assert set(listed) == {'schemaVersion', 'file', 'sha256', 'dsn', 'review', 'statements'}
    assert set(listed['review']) == {'askFindings', 'confirmChanges', 'dataSourceName'}
    assert all(set(entry) == {'number', 'rangeStart', 'rangeEnd', 'textStart', 'findings', 'changesData'}
               for entry in listed['statements'])
    assert (listed['schemaVersion'], listed['file'], listed['dsn']) == (1, str(sqlPath), 'NO_SUCH_DSN')
    assert [(entry['number'], entry['textStart']['line'], entry['changesData'], entry['findings'])
            for entry in listed['statements']] == [
        (1, 2, False, []), (2, 3, True, [{'rule': 'dml-without-where', 'risky': True}])]


def testOnlyTheChosenStatementsRun(luck, tmp_path):
    sqlPath = writeSql(tmp_path, "SELECT {missing};\nSELECT 'two' AS n;\nSELECT * FROM missing;\nSELECT 'four' AS n;\n")
    summaryPath = tmp_path / 'summary.json'
    fileHash = listStatements(luck, sqlPath)['sha256']

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--output', tmp_path / 'out', '--summary',
                  summaryPath, '--statements', '4,2', '--expect-sha256', fileHash)

    assert (result.returncode, result.stderr) == (0, '')
    assert [(entry['number'], entry['line'], entry['status']) for entry in readSummary(summaryPath)['statements']] == [
        (2, 2, 'executed'), (4, 4, 'executed')]
    assert sorted(path.name for path in (tmp_path / 'out').iterdir()) == ['report-02.csv', 'report-04.csv']


def testAFailureLeavesTheRestOfTheChosenOnesNotRun(luck, tmp_path):
    sqlPath = writeSql(tmp_path, 'SELECT 1;\nSELECT * FROM missing;\nSELECT 3;\nSELECT 4;\n')
    summaryPath = tmp_path / 'summary.json'

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--summary', summaryPath, '--statements', '2,4')

    assert result.returncode == 1 and 'The 1 following statements' in result.stderr
    assert [(entry['number'], entry['line'], entry['status']) for entry in readSummary(summaryPath)['statements']] == [
        (2, 2, 'failed'), (4, 4, 'not-run')]


def testAFileThatChangedRunsNothing(luck, tmp_path):
    sqlPath = writeSql(tmp_path, 'SELECT 1;\nSELECT 2;\n')
    summaryPath = tmp_path / 'summary.json'
    fileHash = listStatements(luck, sqlPath)['sha256']
    sqlPath.write_text('DROP TABLE t;\nSELECT 1;\nSELECT 2;\n', encoding='utf-8')

    result = luck('--silent', '--path', sqlPath, '--dsn', 'LUCK_DEMO', '--summary', summaryPath, '--statements', '1',
                  '--expect-sha256', fileHash)

    assert result.returncode == 2 and 'has changed' in result.stderr
    summary = readSummary(summaryPath)
    assert (summary['exitCode'], summary['statements']) == (2, [])


@pytest.mark.parametrize('numbers, usage', [('3', False), ('1,3', False), ('0', True), ('1,1', True), ('1;2', True),
                                            ('-1', True), ('', True), ('one', True), ('1, 2', True), ('99999999999', True)])
def testANumberThatIsNotOfTheFileRunsNothing(luck, tmp_path, numbers, usage):
    result = luck('--silent', '--path', writeSql(tmp_path, 'SELECT 1; SELECT 2;'), '--dsn', 'LUCK_DEMO', f'--statements={numbers}')

    assert (result.returncode, result.stdout) == (2, '')
    assert ('usage:' in result.stderr) == usage


@pytest.mark.parametrize('arguments', [
    ('--list-statements', 'report.sql', '--silent'), ('--list-statements', 'report.sql', '--params-file', 'a.sqlp'),
    ('--list-statements', 'report.sql', '--list-params', 'report.sql'), ('--list-statements', 'missing.sql'),
    ('--list-statements', 'report.sql', '--dsn', ' '), ('--list-statements', 'report.sql', '--check-pack', '.'),
    ('--statements', '1'), ('--list-params', 'report.sql', '--expect-sha256', 'abc')])
def testAWrongUseOfTheListIsRefused(luck, tmp_path, arguments):
    writeSql(tmp_path, 'SELECT 1;')

    result = luck(*arguments)

    assert (result.returncode, result.stdout) == (2, '') and 'error: ' in result.stderr


def testTheParametersOfTheChosenStatementsAreListed(luck, tmp_path):
    sqlPath = writeSql(tmp_path, 'SELECT {a};\nSELECT {b};\n')

    result = luck('--list-params', sqlPath, '--statements', '2')

    assert [entry['key'] for entry in json.loads(result.stdout)['parameters']] == ['{b}']
