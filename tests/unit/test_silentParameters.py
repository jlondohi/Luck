# SPDX-License-Identifier: GPL-3.0-or-later
"""The parameters of a .sql file in the command line: their list (``--list-params``), the JSON
parameter files, the questions of the console and the description of the saved files."""
import csv
import json
from decimal import Decimal

import pytest

from helpers.fakes import FakeConnection, FakeCursor
from MyPackages import SilentRun
from MyPackages.utils.file_methods import readParameterFile

script = '''-- {comment}
SELECT {region:str}, {n:num=5}, /* {other} */ {since:date=today-7}, {region}, '{quoted}';
SELECT {region:str}, {ids:numlist};
'''
texts = {'plain': '2026', 'quotes': 'it\'s "x" C:\\t\\', 'lines': 'año\n2\r\n.\t', 'emoji': '\U0001f600',
         'separators': '\u2028\x85', 'delete': '\x7f', 'yaml word': 'no', 'zeros': '007', 'empty': '', 'comment': 'a # b: c'}


def write(folder, name, content):
    path = folder / name
    path.write_text(content if isinstance(content, str) else json.dumps(content), encoding='utf-8')
    return path


def listed(capsys, *arguments):
    """The code and the object written by the list of parameters."""
    code = SilentRun.listParameters(*arguments)
    return code, json.loads(capsys.readouterr().out)


# --- The list -----------------------------------------------------------------------------

def testTheParametersAreDescribedInOrder(tmp_path, capsys):
    sqlPath = write(tmp_path, 'a.sql', script)
    values = write(tmp_path, 'a.sqlp', {'{region}': 'North', '{ids:numlist}': '1, x', '{unused}': '1'})

    code, content = listed(capsys, sqlPath, values)

    assert code == SilentRun.exitOk
    assert (content['schemaVersion'], content['file'], content['paramsFile']) == (1, str(sqlPath), str(values))
    fields = ('key', 'name', 'type', 'default', 'value', 'origin', 'missing')
    assert [tuple(entry[field] for field in fields) for entry in content['parameters']] == [
        ('{region:str}', 'region', 'str', None, 'North', 'file', False),
        ('{n:num=5}', 'n', 'num', '5', '5', 'default', False),
        ('{since:date=today-7}', 'since', 'date', 'today-7', 'today-7', 'default', False),
        ('{region}', 'region', None, None, 'North', 'file', False),
        ('{quoted}', 'quoted', None, None, None, None, True),
        ('{ids:numlist}', 'ids', 'numlist', None, '1, x', 'file', False)]
    problems = [entry['problem'] for entry in content['parameters']]
    assert problems[:5] == [None] * 5 and "'x' is not a number" in problems[5]


@pytest.mark.parametrize('text', ['SELECT 1;', '', '-- {only a comment}\n'])
def testAFileWithoutParametersGivesAnEmptyList(tmp_path, capsys, text):
    code, content = listed(capsys, write(tmp_path, 'a.sql', text))

    assert (code, content['parameters'], content['paramsFile']) == (SilentRun.exitOk, [], None)


@pytest.mark.parametrize('values', [
    {}, {'region': 'N'}, {'{region:str}': 'N', 'quoted': 'q', 'ids': '1,2'},
    {'region': 'N', 'quoted': 'q', 'ids': 'x'}, {'region': 'N', 'quoted': 'q', 'ids': '1', 'n': '', 'since': 'never'},
    {'region': '', 'quoted': None, 'ids': '1'}])
def testTheListAgreesWithARun(tmp_path, capsys, values):
    sqlPath, paramsFile = write(tmp_path, 'a.sql', script), write(tmp_path, 'a.sqlp', values)
    _, content = listed(capsys, sqlPath, paramsFile)
    cursor = FakeCursor(columns=['a'], rows=[(1,)])

    code = SilentRun.runSilent(sqlPath, 'X', paramsFile=paramsFile, connect=lambda *args, **options: FakeConnection(cursor, 'SQLite'))

    error = capsys.readouterr().err
    missing = [entry['key'] for entry in content['parameters'] if entry['missing']]
    problems = [entry['problem'] for entry in content['parameters'] if entry['problem']]
    assert (code == SilentRun.exitOk) is (not missing and not problems)
    if missing:
        assert ', '.join(sorted(missing)) in error
    else:
        assert all(problem in error for problem in problems)


def testAFileThatCannotBeReadEndsWithCode2AndLogsNoValue(tmp_path, capsys, caplog):
    sqlPath = write(tmp_path, 'a.sql', script)
    (tmp_path / 'bad.sql').write_bytes(b"SELECT '\xf1'")
    broken = write(tmp_path, 'a.sqlp', "'{region}': [a private value")

    assert SilentRun.listParameters(tmp_path / 'bad.sql') == SilentRun.exitInvalid
    assert SilentRun.listParameters(sqlPath, broken) == SilentRun.exitInvalid
    output = capsys.readouterr()
    assert output.out == '' and output.err.count('Error: ') == 2
    assert 'private' not in caplog.text


# --- JSON parameter files -------------------------------------------------------------------

@pytest.mark.parametrize('options', [{'ensure_ascii': False}, {}, {'ensure_ascii': False, 'indent': '\t'}, {'indent': 2}])
@pytest.mark.parametrize('name', texts)
def testAJsonParameterFileKeepsEveryText(tmp_path, name, options):
    path = write(tmp_path, 'a.sqlp', json.dumps({'{x:str}': texts[name]}, **options))

    assert SilentRun.readParamsFile(path) == {'{x:str}': texts[name]}
    #The window reads the same file the same way
    assert readParameterFile(path) == {'{x:str}': texts[name]}


@pytest.mark.parametrize('content, expected', [
    ('{"n": 1.50, "big": 12345678901234567890.10, "none": null}', {'{n}': '1.50', '{big}': '12345678901234567890.10', '{none}': ''}),
    ('{year: 2026, name: x}', {'{year}': '2026', '{name}': 'x'}),          #YAML between braces
    ("'{year}': '2026'\n", {'{year}': '2026'}), ('\ufeff{"a": "1"}', {'{a}': '1'}), ('{}', {}),
])
def testTheNumbersAndTheYamlFilesKeepTheirValues(tmp_path, content, expected):
    assert SilentRun.readParamsFile(write(tmp_path, 'a.sqlp', content)) == expected


# --- Questions in the console ---------------------------------------------------------------

class Answers:
    """Answers the questions of the console with fixed lines, and keeps the questions."""

    def __init__(self, *lines):
        self.lines = list(lines)
        self.questions = []

    def __call__(self, question):
        self.questions.append(question)
        return self.lines.pop(0) if self.lines else None


def runAsking(tmp_path, ask, params=None, text='SELECT {region:str}, {n:num}, {d:date=today}, {t};'):
    cursor = FakeCursor(columns=['a'], rows=[(1,)])
    code = SilentRun.runSilent(write(tmp_path, 'a.sql', text), 'X', params, ask=ask,
                               connect=lambda *args, **options: FakeConnection(cursor, 'SQLite'))
    return code, cursor.executed


def testEachMissingParameterIsAskedByItsName(tmp_path, capsys):
    ask = Answers("O'Brien", '5', 'dogs')

    code, executed = runAsking(tmp_path, ask, text='SELECT {region:str}, {n:num} FROM {t};')

    assert code == SilentRun.exitOk and executed == ["SELECT 'O''Brien', 5 FROM dogs"]
    assert ask.questions == ['  {region:str} (text): ', '  {n:num} (number): ',
                             '  {t} (written in the query as it is typed): ']
    assert 'Parameters without a value: 3' in capsys.readouterr().err


def testOnlyTheOnesWithoutAValueAreAsked(tmp_path):
    ask = Answers('7')

    code, _ = runAsking(tmp_path, ask, '{"region": "N", "t": "x", "n": ""}')

    assert code == SilentRun.exitOk and [question.split()[0] for question in ask.questions] == ['{n:num}']


def testAnAnswerThatDoesNotFitIsAskedAgain(tmp_path, capsys):
    ask = Answers('five', '', '  ', '5')

    code, executed = runAsking(tmp_path, ask, text='SELECT {n:num};')

    assert code == SilentRun.exitOk and executed == ['SELECT 5'] and len(ask.questions) == 4
    error = capsys.readouterr().err
    assert "'five' is not a number" in error and error.count('A value is needed') == 2


def testAnAnswerAlsoFillsTheTypedParameterOfItsName(tmp_path):
    ask = Answers('N')

    assert runAsking(tmp_path, ask, text='SELECT {region}, {region:str};') == (SilentRun.exitOk, ["SELECT N, 'N'"])


def testTheEndOfTheInputRunsNothing(tmp_path, capsys):
    code, executed = runAsking(tmp_path, Answers('N'))

    assert (code, executed) == (SilentRun.exitInvalid, [])
    assert 'Parameters without a value: {n:num}, {t}; nothing was run' in capsys.readouterr().err


def testNothingIsAskedWhenNothingIsMissing(tmp_path):
    assert runAsking(tmp_path, Answers(), text='SELECT {n:num=1};') == (SilentRun.exitOk, ['SELECT 1'])


@pytest.mark.parametrize('stdin, stderr, expected', [(True, True, True), (False, True, False), (True, False, False), (None, True, False)])
def testAQuestionNeedsAConsoleOnBothSides(monkeypatch, stdin, stderr, expected):
    class Stream:
        def __init__(self, console):
            self.isatty = lambda: console

    monkeypatch.setattr('sys.stdin', None if stdin is None else Stream(stdin))
    monkeypatch.setattr('sys.stderr', Stream(stderr))

    assert SilentRun.hasConsole() is expected


# --- Saved files ----------------------------------------------------------------------------

@pytest.mark.parametrize('separator', [',', ';'])
def testTheSummaryDescribesTheSavedCsv(tmp_path, monkeypatch, separator):
    monkeypatch.setattr(SilentRun, 'defaultCsvSeparator', lambda: separator)
    names = ['id', 'id', 'a;b,c', 'say "x"', 'two\nlines', 'big', 'empty']
    cursor = FakeCursor(columns=names, rows=[(1, 'x', 1.5, 'y', Decimal('1.25'), Decimal('1' * 45), None)])
    records = []

    SilentRun.runStatements(FakeConnection(cursor), ['SELECT 1'], {}, tmp_path / 'a.sql', tmp_path, None,
                            SilentRun.defaultLabels, records=records)

    [record] = records
    assert record['separator'] == separator
    assert record['columns'] == [{'name': name, 'numeric': numeric} for name, numeric in (
        ('id', True), ('id_2', False), ('a;b,c', True), ('say "x"', False), ('two\nlines', True), ('big', False), ('empty', False))]
    #The names are the ones of the file, read with that separator
    with open(record['output'], encoding='utf-8', newline='') as file:
        assert next(csv.reader(file, delimiter=separator)) == [column['name'] for column in record['columns']]


@pytest.mark.parametrize('outputFormat', ['parquet', 'ndjson'])
def testTheOtherFormatsHaveColumnsAndNoSeparator(tmp_path, outputFormat):
    records = []

    SilentRun.runStatements(FakeConnection(FakeCursor(columns=['n'], rows=[])), ['SELECT 1'], {}, tmp_path / 'a.sql',
                            tmp_path, None, SilentRun.defaultLabels, records=records, outputFormat=outputFormat)

    #A result without rows has columns, whose type is not known
    assert (records[0]['separator'], records[0]['columns']) == (None, [{'name': 'n', 'numeric': False}])


def testAStatementWithoutASavedFileHasNone(tmp_path):
    records = []

    SilentRun.runStatements(FakeConnection(FakeCursor(columns=['n'], rows=[(1,)])), ['SELECT 1'], {}, tmp_path / 'a.sql',
                            None, None, SilentRun.defaultLabels, records=records)

    assert (records[0]['separator'], records[0]['columns']) == (None, None)
