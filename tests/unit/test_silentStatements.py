# SPDX-License-Identifier: GPL-3.0-or-later
"""The statements of a .sql file in the command line: their list (``--list-statements``), the choice of
some of them (``--statements``) and the check of the file (``--expect-sha256``).

The list is compared with the window: the statement that F9 runs at every position of the cursor of
a real editor, and the question that it asks before running."""
import hashlib
import json
from types import SimpleNamespace

import pytest
from PyQt6.QtWidgets import QMessageBox, QPlainTextEdit

from MyPackages import SilentRun
from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.QueryReviewOptions import resolveQueryReview
from MyPackages.core.settingPacks import writeInherited
from MyPackages.core.sqlText import cleanSql
from MyPackages.utils import execute_methods


def listOf(capsys, path, **options):
    """The object that ``--list-statements`` writes for the file ``path``."""
    options.setdefault('policy', AdminPolicy(path.parent / 'no-policy.yaml'))
    assert SilentRun.listStatements(path, **options) == SilentRun.exitOk
    return json.loads(capsys.readouterr().out)


def writeBytes(folder, data: bytes):
    path = folder / 'report.sql'
    path.write_bytes(data)
    return path


#The ';' inside texts and comments, blanks, several statements in one line, characters of two
##UTF-16 units and statements of only comments
scripts = [
    'SELECT 1; SELECT 2;SELECT 3',
    "-- first; not a separator\nSELECT ';' AS a, \";\" b;\n\n/* ; */ SELECT 2 /* ; */ ;\n-- end; here\n",
    "SELECT '\U0001F600\U0001F600\U0001F600' AS a;\nSELECT '\u00f1' AS b; -- \U0001F43A;\nSELECT '\U0001F43A';\n  \n",
    ';;\n; SELECT 1;\n;\n -- nothing\n;SELECT 2',
    '/*+ HINT */ SELECT 1;\n--#assert not empty\nSELECT 2;',
    '-- only comments;\n/* ; */\n',
    '',
]


@pytest.mark.parametrize('script', scripts)
@pytest.mark.parametrize('lineBreak', ['\n', '\r\n'])
@pytest.mark.parametrize('mark', [b'', b'\xef\xbb\xbf'])
def testEveryPositionOfTheCursorChoosesTheStatementOfTheWindow(qtbot, tmp_path, capsys, script, lineBreak, mark):
    path = writeBytes(tmp_path, mark + script.replace('\n', lineBreak).encode('utf-8'))
    listed = listOf(capsys, path)['statements']
    editor = QPlainTextEdit()
    qtbot.addWidget(editor)
    editor.setPlainText(script)
    window = SimpleNamespace(tabWidget=True, current_etlEditor=editor)
    expected = [cleanSql(text) for text in SilentRun.readScriptDetails(path)[0]] if listed else []
    seen = set()

    cursor = editor.textCursor()
    for position in range(editor.document().characterCount()):
        cursor.setPosition(position)
        if cursor.position() != position:
            continue   #Between the two halves of a character
        editor.setTextCursor(cursor)
        place = (cursor.blockNumber() + 1, cursor.positionInBlock() + 1)
        chosen = [entry['number'] for entry in listed
                  if tuple(entry['rangeStart'].values()) <= place <= tuple(entry['rangeEnd'].values())]
        query = cleanSql(execute_methods.identifyQuery(window)[0])
        assert [expected[number - 1] for number in chosen] == ([query] if query else [])
        seen.update(chosen)
    assert seen == {entry['number'] for entry in listed}


def testTheListHasThePlacesAndTheHashOfTheFile(tmp_path, capsys):
    data = "-- \U0001F43A\r\nSELECT 1; /* a */ SELECT '\U0001F43A', 2;\r\n".encode('utf-8')

    listed = listOf(capsys, writeBytes(tmp_path, data), dsn='SALES')

    assert (listed['schemaVersion'], listed['dsn'], listed['sha256']) == (1, 'SALES', hashlib.sha256(data).hexdigest())
    at = lambda line, column: {'line': line, 'column': column}
    assert [(entry['rangeStart'], entry['textStart'], entry['rangeEnd']) for entry in listed['statements']] == [
        (at(1, 1), at(2, 1), at(2, 9)), (at(2, 10), at(2, 19), at(2, 33))]


def testAFileThatCannotBeReadIsNotListed(tmp_path, capsys):
    assert SilentRun.listStatements(tmp_path / 'missing.sql') == SilentRun.exitInvalid
    assert SilentRun.listStatements(writeBytes(tmp_path, b'SELECT \xff')) == SilentRun.exitInvalid
    assert capsys.readouterr().out == ''


reviewed = "SELECT 1; DELETE FROM t; SELECT * FROM a JOIN b; DROP TABLE t; INSERT INTO t VALUES (1); CALL p()"


@pytest.mark.parametrize('rules', [None, ['select-star', 'drop-or-truncate'], []])
@pytest.mark.parametrize('confirm', [True, False])
@pytest.mark.parametrize('confirmChanges', [True, False])
def testTheListAsksWhatTheWindowAsks(tmp_path, capsys, monkeypatch, rules, confirm, confirmChanges):
    """The same file, settings, pack and data source, in the list and in the question of the window."""
    settings = {'query-review-confirm': confirm, **({} if rules is None else {'query-review-rules': rules})}
    (tmp_path / 'config_app.yaml').write_text(json.dumps(settings), encoding='utf-8')
    state = {'pack': 'acme', 'files': {}, 'data-sources': {'sales': {'name': 'Sales - live', 'confirm-changes': confirmChanges}}}
    writeInherited(tmp_path, state)
    listed = listOf(capsys, writeBytes(tmp_path, reviewed.encode()), dsn='SALES', settingsDir=tmp_path)
    policy = AdminPolicy(tmp_path / 'no-policy.yaml')
    windowRules, windowConfirm, _ = resolveQueryReview(settings, policy)
    asked = []

    class Box:
        """The question of the window, whose text is kept."""
        Icon, StandardButton = QMessageBox.Icon, QMessageBox.StandardButton

        def __init__(self, parent):
            pass

        def __getattr__(self, name):
            return lambda *args: None

        def setText(self, text):
            asked.append(text)

        def exec(self):
            return QMessageBox.StandardButton.No
    monkeypatch.setattr(execute_methods, 'QMessageBox', Box)
    texts = {('execution', 'review', 'finding'): '<{} {}>', ('execution', 'review', 'confirm-changes'): '[{}|{}]'}
    i18nNes = lambda *keys: texts.get(keys, keys[-1])

    for number, entry in enumerate(listed['statements'], start=1):
        asked.clear()
        window = SimpleNamespace(queryReviewRules=windowRules, queryReviewConfirm=windowConfirm, dsn='SALES',
                                 appContext=SimpleNamespace(inheritedSettings=state), i18nNes=i18nNes, icon=None,
                                 dict_styledSheets={'QMessageBox': ''})
        runs = execute_methods.confirmQueryReview(window, [SilentRun.readScriptDetails(tmp_path / 'report.sql')[0][number - 1]])
        review = listed['review']
        findings = [f"<1 {finding['rule']}>" for finding in entry['findings']] if review['askFindings'] else []
        changes = review['confirmChanges'] and entry['changesData']

        assert runs == (not findings and not changes)
        if not runs:
            assert ('[Sales - live (SALES)|1]' in asked[0]) == changes
            assert [rule for rule in findings if rule in asked[0]] == findings and asked[0].count('<') == len(findings)
    assert listed['review']['dataSourceName'] == 'Sales - live'


def testWithoutASourceNothingHasToBeConfirmed(tmp_path, capsys):
    listed = listOf(capsys, writeBytes(tmp_path, b'DELETE FROM t'))

    assert listed['review'] == {'askFindings': True, 'confirmChanges': False, 'dataSourceName': None}
    assert listed['statements'][0]['findings'] == [{'rule': 'dml-without-where', 'risky': True}]
    assert listed['statements'][0]['changesData']


def testTheChosenStatementsKeepTheirPlaceAndTheirAssertions(tmp_path):
    path = writeBytes(tmp_path, b"--#assert nonsense\nSELECT {a};\n--#assert rows = 1\nSELECT 2;\nSELECT 3;")

    statements, assertions, lines = SilentRun.readScriptDetails(path, [3, 2])

    assert (statements, lines) == (['SELECT 2', 'SELECT 3'], [4, 5])
    assert [[entry.text for entry in group] for group in assertions] == [['rows = 1'], []]
    #The whole file still refuses the assertion that is not known
    with pytest.raises(SilentRun.SilentRunError):
        SilentRun.readScriptDetails(path)


def testANumberOutOfTheFileOrAnotherFileIsRefused(tmp_path, capsys):
    path = writeBytes(tmp_path, b'SELECT 1;SELECT {b};')
    fileHash = hashlib.sha256(path.read_bytes()).hexdigest()

    assert SilentRun.listParameters(path, numbers=[1], expectedHash=fileHash.upper()) == SilentRun.exitOk
    assert json.loads(capsys.readouterr().out)['parameters'] == []
    assert SilentRun.listParameters(path, numbers=[2, 3]) == SilentRun.exitInvalid
    path.write_bytes(b'SELECT 1; SELECT {b};')
    assert SilentRun.listParameters(path, numbers=[1], expectedHash=fileHash) == SilentRun.exitInvalid
    output = capsys.readouterr()
    assert output.out == '' and '--statements has 3' in output.err and 'has changed' in output.err


def testALongFileIsListedSoon(tmp_path, capsys):
    import time
    path = writeBytes(tmp_path, "SELECT '\u00f1', 1 FROM a;\n".encode() * 5000)
    start = time.perf_counter()

    assert len(listOf(capsys, path)['statements']) == 5000
    assert time.perf_counter() - start < 10
