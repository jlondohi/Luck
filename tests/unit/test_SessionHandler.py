# SPDX-License-Identifier: GPL-3.0-or-later
"""Persistence tests for MyPackages.SessionHandler.

The autouse fixture ``isolatedUserDirs`` points LOCALAPPDATA to a temporary
folder, so the real sessions of the developer are never touched. The fake
MainWindow receives ``UserDataDir`` computed as ``Luck.py`` does on Windows
(``LOCALAPPDATA/Luck``).

The session and the tree are JSON files and the DataFrames (the
result of each tab and the history) are Arrow IPC files: none of them runs code
when it is read. The previous ``.pkl`` files are not read.
"""
import json
import logging
import os
import sys
import threading
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import polars as pl
import pytest

from MyPackages.SessionHandler import SessionHandler
from helpers.fakes import FakeConfig, fakeI18n, makeFakeMain

#The module itself: the package MyPackages exports the class with the same name
sessionModule = sys.modules['MyPackages.SessionHandler']

tabInfoTemplate = {
      'text_editor'    : None
    , 'params_manager' : None
    , 'result'         : None
    , 'saved'          : True
    , 'savedFingerprint': '0:e3b0c44298fc1c149afbf4c8996fb924'
    , 'dict_paramsEtl' : {}
    , 'origin'         : ''
    , 'origin_param'   : ''
    , 'result_data'    : {}
    , 'rType'          : 'base'
    , 'fetched'        : False
    , 'dsn'            : None
}


class FakeTabWidget:
    """The tabs of the fake MainWindow: (object name, tab text) pairs."""

    def __init__(self, tabs):
        self.tabs = tabs

    def count(self):
        return len(self.tabs)

    def widget(self, index):
        name = self.tabs[index][0]
        return SimpleNamespace(objectName=lambda: name)

    def tabText(self, index):
        return self.tabs[index][1]


def makeParent(version: str = '1.2.0', userDataDir: Path | None = None, tabs=()):
    if userDataDir is None:
        userDataDir = Path(os.environ['LOCALAPPDATA']) / 'Luck'
    return makeFakeMain(version=FakeConfig({'version': version}), UserDataDir=userDataDir,
                        tabWidget=FakeTabWidget(list(tabs)), tabInfoTemplate=tabInfoTemplate)


def makeTab(text: str, **values) -> dict:
    """The tabInfo entry of a tab, as MainWindow keeps it."""
    tab = dict(tabInfoTemplate)
    tab['text_editor'] = MagicMock(toPlainText=MagicMock(return_value=text))
    tab['params_manager'] = MagicMock(name='params_manager')
    tab['result'] = MagicMock(name='result')
    tab.update(values)
    return tab


def history(*queries) -> pl.DataFrame:
    return pl.DataFrame({'type': ['console'] * len(queries), 'time': ['2026-12-06'] * len(queries),
                         'query': list(queries), 'parameters': ['{}'] * len(queries)})


@pytest.fixture
def sessionsDir() -> Path:
    folder = Path(os.environ['LOCALAPPDATA']) / 'Luck' / 'Sessions'
    folder.mkdir(parents=True)
    return folder


def testUsesTheIsolatedSessionsFolder(sessionsDir):
    handler = SessionHandler(makeParent())

    assert Path(handler.sessionPath).parent == sessionsDir
    assert handler.session is None
    assert handler.sessionExists is False


def testTreeAndHistoryRoundTrip(sessionsDir):
    tree = {'date': '2026-12-06', 'tree': {'db1': {'t1': [None, None]}, 'db2': {}}}
    handler = SessionHandler(makeParent())
    handler.saveSessionTree(tree)
    handler.saveSessionHistory(history('SELECT 1'))

    reloaded = SessionHandler(makeParent())

    assert reloaded.tree == tree
    assert reloaded.history.equals(history('SELECT 1'))
    assert reloaded.sessionTreeExists and reloaded.sessionHistoryExists


@pytest.mark.parametrize(('sessionVersion', 'expected'), [
    ('1.2.0', True),    # same major.minor
    ('1.2.9', True),    # patch is ignored
    ('1.3.0', False),   # session newer than the application
    ('1.1.0', True),    # older session from a compatible version (>= 0.63)
    ('0.62.0', False),  # older session from an incompatible version
    (None, False),
])
def testCheckVersion(sessionsDir, sessionVersion, expected):
    handler = SessionHandler(makeParent('1.2.0'))

    assert handler.checkVersion(sessionVersion) is expected


def testWindowsSessionsPathIsUnchanged(sessionsDir):
    """On Windows the sessions stay in LOCALAPPDATA/Luck/Sessions."""
    handler = SessionHandler(makeParent())

    assert handler.path == Path(os.environ['LOCALAPPDATA']) / 'Luck' / 'Sessions'


def testUsesTheUserDataDirOfTheApplication(tmp_path):
    """Sessions follow MainWindow.UserDataDir, e.g. ~/.local/share/Luck on Linux."""
    userDataDir = tmp_path / 'share' / 'Luck'
    (userDataDir / 'Sessions').mkdir(parents=True)
    handler = SessionHandler(makeParent(userDataDir=userDataDir))
    handler.saveSessionHistory(history('SELECT 1'))

    reloaded = SessionHandler(makeParent(userDataDir=userDataDir))

    assert Path(handler.sessionHistoryPath).parent == userDataDir / 'Sessions'
    assert reloaded.history['query'].to_list() == ['SELECT 1']


def testWorksWithoutLocalAppData(monkeypatch, tmp_path):
    """Linux has no LOCALAPPDATA: the handler must not depend on it."""
    monkeypatch.delenv('LOCALAPPDATA')

    handler = SessionHandler(makeParent(userDataDir=tmp_path / 'Luck'))

    assert handler.path == tmp_path / 'Luck' / 'Sessions'
    assert handler.session is None


#Session files that do not run code when they are read
#----------------------------------------------------------------

def makeParentOn(dsn):
    """The fake MainWindow of makeParent, whose default DSN is `dsn`."""
    parent = makeParent()
    parent.cfg_session = FakeConfig({'prede_dsn': dsn})
    return parent


today = {'date': '2026-12-22', 'tree': {'sales': {'orders': [None, None]}}}


def testEachDsnHasItsOwnTreeFile(sessionsDir):
    handler = SessionHandler(makeParentOn('DSN_A'))
    other = {'date': '2026-12-22', 'tree': {'dogs': {}}}

    handler.saveSessionTree(today)
    handler.saveSessionTree(other, 'Sales/EU: 1')

    #The tree in use is the one of the default DSN; the other one only went to its file
    assert handler.tree == today
    assert Path(handler.sessionTreePath) == sessionsDir / 'trees' / 'DSN_A.json'
    assert (sessionsDir / 'trees' / 'Sales%2FEU%3A%201.json').exists()
    handler.useTree('Sales/EU: 1')
    assert handler.sessionTreeExists and handler.tree == other
    handler.useTree('DSN_NEW')
    assert not handler.sessionTreeExists and handler.tree is None
    assert SessionHandler(makeParentOn('DSN_A')).tree == today


def testTheTreeOfAnEarlierVersionBecomesTheTreeOfTheDefaultDsn(sessionsDir):
    (sessionsDir / 'session_tree.json').write_text(json.dumps(today), encoding='utf-8')

    handler = SessionHandler(makeParentOn('DSN_A'))

    assert handler.sessionTreeExists and handler.tree == today
    assert not (sessionsDir / 'session_tree.json').exists()
    assert (sessionsDir / 'trees' / 'DSN_A.json').exists()


def testTheTreeOfAnEarlierVersionDoesNotReplaceATreeOfTheDsn(sessionsDir):
    (sessionsDir / 'trees').mkdir()
    own = {'date': '2026-12-21', 'tree': {'own': {}}}
    (sessionsDir / 'trees' / 'DSN_A.json').write_text(json.dumps(own), encoding='utf-8')
    (sessionsDir / 'session_tree.json').write_text(json.dumps(today), encoding='utf-8')

    handler = SessionHandler(makeParentOn('DSN_A'))

    assert handler.tree == own and (sessionsDir / 'session_tree.json').exists()


def testTheSessionFilesAreJsonAndArrow(sessionsDir):
    handler = SessionHandler(makeParent())

    assert handler.sessionPath.endswith('session.json')
    assert handler.sessionTreePath.endswith('session_tree.json')
    assert handler.sessionHistoryPath.endswith('session_history.arrow')
    assert not hasattr(sessionModule, 'pickle')


def testSessionRoundTripKeepsTabsParametersAndResults(sessionsDir):
    result = pl.DataFrame({'id': [1, 2, None], 'day': [date(2026, 12, 6), None, date(2024, 3, 13)],
                           'amount': [Decimal('1.50'), Decimal('2.25'), None], 'name': ['a', 'ñ', None]})
    tabInfo = {
        'tab_1': makeTab('SELECT * FROM t\nWHERE y = {year}', saved=False, result_data=result,
                         rType='result', fetched=True, dict_paramsEtl={'{year}': '2026'},
                         origin='C:/sql/q.sql', origin_param='C:/sql/q.sqlp', dsn='DSN_SALES'),
        'tab_2': makeTab('-- empty'),
    }
    parent = makeParent(tabs=[('tab_eco', fakeI18n('tab-eco', 'eco')), ('tab_1', 'q.sql'),
                              ('tab_log', 'Log 1'), ('tab_2', 'Script 2')])
    SessionHandler(parent).saveSession(tabInfo)

    session = SessionHandler(makeParent()).session

    assert sorted(session, key=str) == [0, 1, 'version']
    assert session['version'] == '1.2.0'
    first, second = session[0], session[1]
    assert first['text_editor'] == 'SELECT * FROM t\nWHERE y = {year}'
    assert first['dict_paramsEtl'] == {'{year}': '2026'}
    assert (first['saved'], first['rType'], first['fetched']) == (False, 'result', True)
    assert first['savedFingerprint'] == tabInfoTemplate['savedFingerprint']
    assert (first['origin'], first['origin_param']) == ('C:/sql/q.sql', 'C:/sql/q.sqlp')
    #Each tab keeps its data source
    assert (first['dsn'], second['dsn']) == ('DSN_SALES', None)
    assert first['result_data'].equals(result)
    assert first['result_data'].schema == result.schema
    assert second['text_editor'] == '-- empty'
    assert second['result_data'] == {}
    assert set(first) == set(tabInfoTemplate)


def testASessionWithoutFingerprintsIsLoadedWithoutThem(sessionsDir):
    """A session of an earlier version has no fingerprint of the saved text: it is unknown."""
    import json
    handler = SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')]))
    handler.saveSession({'tab_1': makeTab('SELECT 1')})
    path = Path(handler.sessionPath)
    stored = json.loads(path.read_text(encoding='utf-8'))
    del stored['tabs'][0]['savedFingerprint']
    path.write_text(json.dumps(stored), encoding='utf-8')

    session = SessionHandler(makeParent()).session

    assert session[0]['savedFingerprint'] is None


def testASessionWithoutDataSourcesIsLoadedWithoutThem(sessionsDir):
    """A session saved before each tab had its own DSN: the window gives its tabs the default."""
    handler = SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')]))
    handler.saveSession({'tab_1': makeTab('SELECT 1', dsn='DSN_A')})
    path = Path(handler.sessionPath)
    stored = json.loads(path.read_text(encoding='utf-8'))
    del stored['tabs'][0]['dsn']
    path.write_text(json.dumps(stored), encoding='utf-8')

    session = SessionHandler(makeParent()).session

    assert session[0]['dsn'] is None


def testSavingAgainRemovesThePreviousResults(sessionsDir):
    tabInfo = {'tab_1': makeTab('SELECT 1', result_data=pl.DataFrame({'n': [1]}), rType='result')}
    handler = SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')]))
    handler.saveSession(tabInfo)
    tabInfo['tab_1']['result_data'] = pl.DataFrame({'n': [2]})
    handler.saveSession(tabInfo)

    [resultFile] = list((sessionsDir / 'results').glob('*.arrow'))
    stored = json.loads((sessionsDir / 'session.json').read_text(encoding='utf-8'))
    assert stored['tabs'][0]['resultFile'] == resultFile.name
    assert SessionHandler(makeParent()).session[0]['result_data']['n'].to_list() == [2]


def testDatesInParametersAreSavedAsText(sessionsDir):
    """YAML parameter files may hold dates, which JSON cannot store."""
    tabInfo = {'tab_1': makeTab('SELECT 1', dict_paramsEtl={'{day}': date(2026, 12, 6)})}
    SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')])).saveSession(tabInfo)

    session = SessionHandler(makeParent()).session

    assert session[0]['dict_paramsEtl'] == {'{day}': '2026-12-06'}


def testAResultThatCannotBeSavedIsLeftOut(sessionsDir, caplog):
    unsupported = pl.DataFrame({'value': [object()]}, schema={'value': pl.Object})
    tabInfo = {'tab_1': makeTab('SELECT 1', result_data=unsupported, rType='result')}

    with caplog.at_level(logging.WARNING):
        SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')])).saveSession(tabInfo)

    session = SessionHandler(makeParent()).session
    assert session[0]['text_editor'] == 'SELECT 1'
    assert session[0]['result_data'] == {}
    assert session[0]['rType'] == 'base'
    assert 'was not saved in the session' in caplog.text
    assert not list((sessionsDir / 'results').glob('*'))


def testAFailedWriteKeepsThePreviousFile(sessionsDir, monkeypatch):
    handler = SessionHandler(makeParent())
    handler.saveSessionHistory(history('SELECT 1'))

    def failingWrite(self, file, *args, **kwargs):
        file.write(b'partial')
        raise OSError('disk full')
    #A nested context: undo() would also undo the isolation of the user folders
    with monkeypatch.context() as patch:
        patch.setattr(pl.DataFrame, 'write_ipc', failingWrite)
        handler.saveSessionHistory(history('SELECT 2'))

    assert handler.sessionHistoryExists is False
    assert sorted(path.name for path in sessionsDir.iterdir()) == ['session_history.arrow']
    assert SessionHandler(makeParent()).history['query'].to_list() == ['SELECT 1']


def testAFileCanBeReplacedAfterItWasRead(sessionsDir):
    """The Arrow files are read into memory: on Windows a memory-mapped file cannot
    be replaced, so the next save would fail."""
    SessionHandler(makeParent()).saveSessionHistory(history('SELECT 1'))
    handler = SessionHandler(makeParent())

    handler.saveSessionHistory(history('SELECT 1', 'SELECT 2'))

    assert handler.sessionHistoryExists is True
    assert SessionHandler(makeParent()).history.height == 2


@pytest.mark.parametrize(('fileName', 'content'), [
    ('session.json', b'{not json'),
    ('session.json', b'{"version": "1.2.0", "tabs": "x"}'),
    ('session_tree.json', b'\xff\xfe broken'),
    ('session_history.arrow', b'not an arrow file'),
])
def testACorruptFileIsLoggedAndIgnored(sessionsDir, caplog, fileName, content):
    (sessionsDir / fileName).write_bytes(content)

    with caplog.at_level(logging.ERROR):
        handler = SessionHandler(makeParent())

    assert (handler.session, handler.tree, handler.history) == (None, None, None)
    assert (handler.sessionExists, handler.sessionTreeExists, handler.sessionHistoryExists) == (False, False, False)
    assert fakeI18n('log-messages', 'error-load') in caplog.text
    assert fileName in caplog.text


def testAMissingResultFileRestoresTheTabWithoutResult(sessionsDir, caplog):
    tabInfo = {'tab_1': makeTab('SELECT 1', result_data=pl.DataFrame({'n': [1]}), rType='result')}
    SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')])).saveSession(tabInfo)
    for path in (sessionsDir / 'results').iterdir():
        path.unlink()

    with caplog.at_level(logging.ERROR):
        session = SessionHandler(makeParent()).session

    assert session[0]['text_editor'] == 'SELECT 1'
    assert session[0]['result_data'] == {}
    assert session[0]['rType'] == 'base'


def testAnIncompatibleSessionIsNotRestored(sessionsDir):
    tabInfo = {'tab_1': makeTab('SELECT 1')}
    SessionHandler(makeParent('1.3.0', tabs=[('tab_1', 'Script 1')])).saveSession(tabInfo)

    handler = SessionHandler(makeParent('1.2.0'))

    assert handler.session is None
    assert handler.sessionExists is False


@pytest.mark.parametrize('version', ['abc', '1.2', '1.2.0.1', '1.x.0', 120, ['1', '2', '0']])
def testASessionWithAMalformedVersionIsNotRestored(sessionsDir, caplog, version):
    #A session file edited by hand or damaged: LUCK starts with an empty session
    (sessionsDir / 'session.json').write_text(json.dumps({'version': version, 'tabs': []}), encoding='utf-8')

    with caplog.at_level(logging.WARNING):
        handler = SessionHandler(makeParent('1.2.0'))

    assert handler.session is None
    assert handler.sessionExists is False
    assert f'The version {version!r} of the saved session is not valid' in caplog.text


def testPreviousPickleFilesAreNotRead(sessionsDir):
    for name in ('session_ppl.pkl', 'session_tree.pkl', 'session_history.pkl'):
        (sessionsDir / name).write_bytes(b'previous format')

    handler = SessionHandler(makeParent())

    assert (handler.session, handler.tree, handler.history) == (None, None, None)
    assert (sessionsDir / 'session_ppl.pkl').exists()     #not removed


#saveSessionHistory(object) with a DataFrame
#-----------------------------------------------------

def testSaveSessionHistorySavesTheGivenDataFrame(sessionsDir):
    handler = SessionHandler(makeParent())
    handler.history = history('SELECT old')

    handler.saveSessionHistory(history('SELECT given'))

    assert handler.sessionHistoryExists is True
    assert SessionHandler(makeParent()).history['query'].to_list() == ['SELECT given']


def testSaveSessionHistoryWithoutHistoryWritesNothing(sessionsDir):
    handler = SessionHandler(makeParent())

    handler.saveSessionHistory()

    assert not (sessionsDir / 'session_history.arrow').exists()


#Shape of the session tree
#------------------------------------
@pytest.mark.parametrize('content', [
    '[]',
    'null',
    '"text"',
    '{}',
    '{"tree": {}}',
    '{"date": 20261206, "tree": {}}',
    '{"date": "not-a-date", "tree": {}}',
    '{"date": "06/12/2026", "tree": {}}',
    '{"date": "2026-12-06"}',
    '{"date": "2026-12-06", "tree": [1, 2]}',
    '{"date": "2026-12-06", "tree": {"db1": ["t1", "t2"]}}',
])
def testATreeWithAnUnexpectedShapeIsLoggedAndTreatedAsMissing(sessionsDir, caplog, content):
    """Before the shape of the tree was checked, these files were loaded, and MainWindow failed while building the tree."""
    (sessionsDir / 'session_tree.json').write_text(content, encoding='utf-8')

    with caplog.at_level(logging.ERROR):
        handler = SessionHandler(makeParent())

    assert handler.tree is None
    assert handler.sessionTreeExists is False
    assert fakeI18n('log-messages', 'error-load') in caplog.text
    assert 'session_tree.json' in caplog.text


@pytest.mark.parametrize('tree', [
    {'date': '2026-12-06', 'tree': {}},
    {'date': '2026-12-06', 'tree': {'db1': {'t1': [None, None], 't2': [10, 2048]}, 'db2': {}}},
])
def testATreeWithTheExpectedShapeIsLoaded(sessionsDir, tree):
    (sessionsDir / 'session_tree.json').write_text(json.dumps(tree), encoding='utf-8')

    handler = SessionHandler(makeParent())

    assert handler.tree == tree
    assert handler.sessionTreeExists is True


#Saves that can run often: a result that did not change keeps its file, and a
##session equal to the last one written is not written again
def resultFiles(sessionsDir):
    return sorted(path.name for path in (sessionsDir / 'results').glob('*.arrow'))


def countWrites(monkeypatch, handler):
    """Count the files the handler writes, by name."""
    writes = []
    original = handler.writeAtomically
    monkeypatch.setattr(handler, 'writeAtomically',
                        lambda path, writer: (writes.append(Path(path).name), original(path, writer))[1])
    return writes


def testAResultThatDidNotChangeKeepsItsFile(sessionsDir, monkeypatch):
    tabInfo = {'tab_1': makeTab('SELECT 1', result_data=pl.DataFrame({'n': [1]}), rType='result')}
    handler = SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')]))
    handler.saveSession(tabInfo)
    [firstFile] = resultFiles(sessionsDir)
    writes = countWrites(monkeypatch, handler)

    tabInfo['tab_1']['text_editor'].toPlainText.return_value = 'SELECT 1 -- edited'
    handler.saveSession(tabInfo)

    assert writes == ['session.json']
    assert resultFiles(sessionsDir) == [firstFile]
    assert SessionHandler(makeParent()).session[0]['text_editor'] == 'SELECT 1 -- edited'


def testANewResultGetsANewFileAndTheOldOneIsRemoved(sessionsDir):
    tabInfo = {'tab_1': makeTab('SELECT 1', result_data=pl.DataFrame({'n': [1]}), rType='result')}
    handler = SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')]))
    handler.saveSession(tabInfo)
    [firstFile] = resultFiles(sessionsDir)

    #An execution replaces the DataFrame of the tab, even with the same values
    tabInfo['tab_1']['result_data'] = pl.DataFrame({'n': [1]})
    handler.saveSession(tabInfo)

    [secondFile] = resultFiles(sessionsDir)
    assert secondFile != firstFile


def testTheFirstSaveAfterLoadingKeepsTheResultFiles(sessionsDir, monkeypatch):
    tabInfo = {'tab_1': makeTab('SELECT 1', result_data=pl.DataFrame({'n': [1]}), rType='result')}
    SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')])).saveSession(tabInfo)
    [savedFile] = resultFiles(sessionsDir)
    handler = SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')]))
    restored = {'tab_1': makeTab('SELECT 1 -- edited', rType='result',
                                 result_data=handler.session[0]['result_data'])}
    writes = countWrites(monkeypatch, handler)

    handler.saveSession(restored)

    assert writes == ['session.json']
    assert resultFiles(sessionsDir) == [savedFile]


def testASessionEqualToTheLastOneIsNotWrittenAgain(sessionsDir, monkeypatch):
    tabInfo = {'tab_1': makeTab('SELECT 1', dict_paramsEtl={'{year}': '2026'})}
    handler = SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')]))
    handler.saveSession(tabInfo)
    writes = countWrites(monkeypatch, handler)

    handler.saveSession(tabInfo)
    assert writes == []

    #A value changed in place is written: the comparison uses the JSON written, not the data
    tabInfo['tab_1']['dict_paramsEtl']['{year}'] = '2027'
    handler.saveSession(tabInfo)
    assert writes == ['session.json']
    assert SessionHandler(makeParent()).session[0]['dict_paramsEtl'] == {'{year}': '2027'}


def testASessionFileRemovedIsWrittenAgain(sessionsDir):
    tabInfo = {'tab_1': makeTab('SELECT 1')}
    handler = SessionHandler(makeParent(tabs=[('tab_1', 'Script 1')]))
    handler.saveSession(tabInfo)
    (sessionsDir / 'session.json').unlink()

    handler.saveSession(tabInfo)

    assert SessionHandler(makeParent()).session[0]['text_editor'] == 'SELECT 1'


#Backup copy of the session in a folder chosen by the user

def backupParent(folder, **attributes):
    """A fake MainWindow whose config_app names `folder` as the backup folder."""
    parent = makeParent(tabs=[('tab_1', 'Script 1')])
    parent.cfg_app = FakeConfig({sessionModule.backupSetting: str(folder) if folder else ''})
    parent.sessionBackupFailed = MagicMock(name='sessionBackupFailed')
    for name, value in attributes.items():
        setattr(parent, name, value)
    return parent


def savedWithBackup(folder, text='SELECT 1'):
    """Saves a session with `folder` as the backup folder and waits for its copy."""
    parent = backupParent(folder)
    handler = SessionHandler(parent)
    handler.saveSession({'tab_1': makeTab(text)})
    assert handler.waitForBackup(5)
    return handler, parent


def testAWritableFolderCanKeepTheBackup(tmp_path):
    assert sessionModule.checkBackupFolder(tmp_path) is None
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize('name', ['missing', 'file.txt', ''])
def testAFolderThatDoesNotExistIsRefused(tmp_path, name):
    (tmp_path / 'file.txt').write_text('x')
    folder = str(tmp_path / name) if name else ''

    assert sessionModule.checkBackupFolder(folder)


def testAFolderWhereLuckCannotWriteIsRefused(tmp_path, monkeypatch):
    def refused(*args, **kwargs):
        raise PermissionError(13, 'Permission denied', str(tmp_path))
    monkeypatch.setattr(sessionModule.tempfile, 'NamedTemporaryFile', refused)

    assert 'Permission denied' in sessionModule.checkBackupFolder(tmp_path)


def testTheSessionIsCopiedToTheBackupFolder(sessionsDir, tmp_path):
    backupDir = tmp_path / 'backup'
    backupDir.mkdir()

    savedWithBackup(backupDir)

    copy = backupDir / sessionModule.backupFileName
    assert copy.read_bytes() == (sessionsDir / 'session.json').read_bytes()
    assert [path.name for path in backupDir.iterdir()] == [sessionModule.backupFileName]


def testWithoutABackupFolderNothingIsCopied(sessionsDir, tmp_path, monkeypatch):
    submitted = []
    handler = SessionHandler(backupParent(''))
    monkeypatch.setattr(handler.backupWriter, 'submit', lambda *args: submitted.append(args))

    handler.saveSession({'tab_1': makeTab('SELECT 1')})

    assert submitted == []
    assert handler.backupPath() is None


def testAMissingBackupFolderIsReportedAndNotCreated(sessionsDir, tmp_path, caplog):
    missing = tmp_path / 'disconnected-drive'

    with caplog.at_level(logging.WARNING):
        handler, parent = savedWithBackup(missing)

    assert not missing.exists()
    assert (sessionsDir / 'session.json').is_file()
    assert 'The backup copy of the session was not written' in caplog.text
    parent.sessionBackupFailed.emit.assert_called_once()
    assert str(missing) in parent.sessionBackupFailed.emit.call_args.args[0]


def testAFailedCopyIsTriedAgainAtTheNextSave(sessionsDir, tmp_path):
    backupDir = tmp_path / 'backup'
    handler, parent = savedWithBackup(backupDir)
    backupDir.mkdir()

    handler.saveSession({'tab_1': makeTab('SELECT 1')})
    assert handler.waitForBackup(5)

    assert (backupDir / sessionModule.backupFileName).is_file()


def testACopyEqualToTheLastOneIsNotWrittenAgain(sessionsDir, tmp_path, monkeypatch):
    backupDir = tmp_path / 'backup'
    backupDir.mkdir()
    handler, _ = savedWithBackup(backupDir)
    writes = []
    original = sessionModule.writeAtomically
    #The local session is written with the same function: only the copies are counted
    def countedWrite(path, writer):
        if Path(path).name == sessionModule.backupFileName:
            writes.append(Path(path).name)
        original(path, writer)
    monkeypatch.setattr(sessionModule, 'writeAtomically', countedWrite)

    handler.saveSession({'tab_1': makeTab('SELECT 1')})
    assert handler.waitForBackup(5)
    assert writes == []

    handler.saveSession({'tab_1': makeTab('SELECT 2')})
    assert handler.waitForBackup(5)
    assert writes == [sessionModule.backupFileName]


def testASlowFolderDoesNotHoldTheSaveAndOnlyTheNewestCopyWaits(sessionsDir, tmp_path, monkeypatch):
    backupDir = tmp_path / 'backup'
    backupDir.mkdir()
    release = threading.Event()
    written = []
    original = sessionModule.writeAtomically

    #Only the copy is slow: the local session is written with the same function
    def slowWrite(path, writer):
        if Path(path).name != sessionModule.backupFileName:
            return original(path, writer)
        release.wait(5)
        original(path, writer)
        written.append(Path(path).read_bytes())
    monkeypatch.setattr(sessionModule, 'writeAtomically', slowWrite)
    handler = SessionHandler(backupParent(backupDir))

    for text in ('SELECT 1', 'SELECT 2', 'SELECT 3'):
        handler.saveSession({'tab_1': makeTab(text)})
    assert handler.waitForBackup(0.2) is False
    release.set()
    assert handler.waitForBackup(5)

    assert len(written) <= 2
    assert written[-1] == (sessionsDir / 'session.json').read_bytes()


def testTheBackupIsReadWithTheTimeOfTheCopy(sessionsDir, tmp_path):
    backupDir = tmp_path / 'backup'
    backupDir.mkdir()
    handler, _ = savedWithBackup(backupDir)

    content, modified = handler.readBackup()

    copy = backupDir / sessionModule.backupFileName
    assert content == copy.read_bytes()
    assert modified == copy.stat().st_mtime


@pytest.mark.parametrize('content', [b'{not json', b'[1, 2]', b'{"version": "1.2.0", "tabs": {}}',
                                     b'{"version": "1.2.0", "tabs": [1]}', b'\xff\xfe',
                                     b'{"version": "0.0.1", "tabs": []}'])
def testABackupThatCannotBeRestoredIsRefused(sessionsDir, tmp_path, content):
    (tmp_path / sessionModule.backupFileName).write_bytes(content)
    handler = SessionHandler(backupParent(tmp_path))

    with pytest.raises(ValueError):
        handler.readBackup()


@pytest.mark.parametrize('folder', ['', 'missing'])
def testWithoutABackupThereIsNothingToRestore(sessionsDir, tmp_path, folder):
    handler = SessionHandler(backupParent(tmp_path / folder if folder else ''))

    with pytest.raises(ValueError):
        handler.readBackup()


def testARestoreReplacesTheSessionAtTheNextStartAndKeepsThePreviousOne(sessionsDir, tmp_path):
    backupDir = tmp_path / 'backup'
    backupDir.mkdir()
    savedWithBackup(backupDir, 'SELECT backup')
    handler, _ = savedWithBackup(None, 'SELECT local')
    localContent = (sessionsDir / 'session.json').read_bytes()
    handler = SessionHandler(backupParent(backupDir))

    handler.prepareRestore()
    restored = SessionHandler(backupParent(backupDir))

    assert restored.session[0]['text_editor'] == 'SELECT backup'
    assert (sessionsDir / sessionModule.previousSessionName).read_bytes() == localContent
    assert not (sessionsDir / sessionModule.pendingRestoreName).exists()


def testACancelledRestoreKeepsTheSession(sessionsDir, tmp_path):
    backupDir = tmp_path / 'backup'
    backupDir.mkdir()
    savedWithBackup(backupDir, 'SELECT backup')
    savedWithBackup(None, 'SELECT local')
    handler = SessionHandler(backupParent(backupDir))

    handler.prepareRestore()
    handler.cancelRestore()

    assert SessionHandler(makeParent()).session[0]['text_editor'] == 'SELECT local'
    assert not (sessionsDir / sessionModule.previousSessionName).exists()


def testTheCopyBeingRestoredIsNotReplacedByTheCloseBeforeTheRestart(sessionsDir, tmp_path):
    backupDir = tmp_path / 'backup'
    backupDir.mkdir()
    handler, _ = savedWithBackup(backupDir, 'SELECT backup')
    copy = (backupDir / sessionModule.backupFileName).read_bytes()
    handler.prepareRestore()

    handler.saveSession({'tab_1': makeTab('SELECT local')})
    assert handler.waitForBackup(5)

    assert (backupDir / sessionModule.backupFileName).read_bytes() == copy


def testAScriptWhoseTitleStartsWithLogIsSaved(sessionsDir):
    """Tabs titled 'Log...' were left out of the session, a rule of an old Log tab."""
    tabInfo = {'tab_1': makeTab('SELECT 1'), 'tab_2': makeTab('SELECT 2')}
    parent = makeParent(tabs=[('ecosystemTab', fakeI18n('tab-eco', 'eco')),
                              ('tab_1', 'Logistics.sql'), ('tab_2', 'Log')])
    SessionHandler(parent).saveSession(tabInfo)

    session = SessionHandler(makeParent()).session

    assert [session[0]['text_editor'], session[1]['text_editor']] == ['SELECT 1', 'SELECT 2']
    assert sorted(session, key=str) == [0, 1, 'version']
