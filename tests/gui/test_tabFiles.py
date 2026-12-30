# SPDX-License-Identifier: GPL-3.0-or-later
"""The file of a tab: reading it again, saving a tab that is not shown, the files of the
exports and of the query log, and the Ecosystem tab, which has none. The window is the real one."""
import polars as pl
import pytest
from PyQt6.QtWidgets import QMessageBox, QTabBar

from test_MainWindow import userDataDir  # noqa: F401  (fixture)
from test_dsnPerTab import driver, keptConnections, showTab, window  # noqa: F401  (fixtures)
from MyPackages.utils import execute_methods


@pytest.fixture
def answer(monkeypatch):
    """The answer of every message box, and the texts shown."""
    state = {'button': QMessageBox.StandardButton.No, 'texts': []}

    def show(box):
        state['texts'].append(box.text())
        return state['button']

    monkeypatch.setattr(QMessageBox, 'exec', show)
    return state


@pytest.fixture
def script(window, tmp_path):
    """A script open in the tab shown."""
    path = tmp_path / 'sales.sql'
    path.write_text('SELECT 1', encoding='utf-8')
    window.openFile(False, [path.as_posix()])
    return path


def testReloadAsksBeforeLosingChanges(window, script, answer):
    editor = window.current_etlEditor
    editor.setPlainText('hours of work')

    window.reloadETL()

    assert editor.toPlainText() == 'hours of work'
    assert answer['texts'] == [window.i18nNes('open-file', 'reload-changes').format('sales.sql')]

    answer['button'] = QMessageBox.StandardButton.Yes
    window.reloadETL()
    assert editor.toPlainText() == 'SELECT 1'


def testReloadDoesNotAskWhenOnlyTheFileChanged(window, script, answer):
    script.write_text('SELECT 2', encoding='utf-8')

    window.reloadETL()

    assert window.current_etlEditor.toPlainText() == 'SELECT 2'
    assert answer['texts'] == []


def testReloadOfAFileThatNoLongerExistsKeepsTheText(window, script, answer):
    script.unlink()

    window.reloadETL()

    assert window.current_etlEditor.toPlainText() == 'SELECT 1'
    assert len(answer['texts']) == 1


def testReloadDoesNothingOnTheEcosystemTab(window, answer):
    showTab(window, 'ecosystemTab')

    window.reloadETL()

    assert answer['texts'] == []


def testSavingATabThatIsNotShownDoesNotRenameTheOneShown(window, tmp_path, monkeypatch):
    first = window.current_tabName
    window.current_etlEditor.setPlainText('SELECT 1')
    window.newScriptTab()
    window.current_etlEditor.setPlainText('SELECT 2')
    shown = window.tabWidget.currentIndex()
    title = window.tabWidget.tabText(shown)
    monkeypatch.setattr(window, 'saveFileAs', lambda: (tmp_path / 'first.sql').as_posix())

    assert window.savingChanges(first) is True

    assert window.tabWidget.tabText(shown) == title
    index = next(index for index in range(window.tabWidget.count())
                 if window.tabWidget.widget(index).objectName() == first)
    assert window.tabWidget.tabText(index) == 'first.sql'


def testTwoExportsInTheSameSecondWriteTwoFiles(qtbot, window, tmp_path, monkeypatch):
    window.cfg_app.index['dataPath'] = str(tmp_path)
    monkeypatch.setattr(execute_methods, 'openExportedFile', lambda path: None)

    for number in range(3):
        window.toFile(pl.DataFrame({'n': [number]}))
    qtbot.waitUntil(lambda: not window.exportWorkers, timeout=5000)

    values = [path.read_text(encoding='utf-8').split()[1] for path in tmp_path.glob('*.csv')]
    assert sorted(values) == ['0', '1', '2']


def testALogThatCannotBeCreatedStartsNoRecording(window, tmp_path, monkeypatch, answer):
    monkeypatch.setattr(execute_methods, 'askSaveFileName', lambda *args: (str(tmp_path / 'missing' / 'x.log'), ''))

    window.recLog()

    assert not window.recordingLog and not window.timerRec.isActive()
    assert len(answer['texts']) == 1


def testOnlyTheEcosystemTabHasNoCloseButton(window):
    bar = window.tabWidget.tabBar()
    sides = (QTabBar.ButtonPosition.LeftSide, QTabBar.ButtonPosition.RightSide)
    withButton = {window.tabWidget.widget(index).objectName(): any(bar.tabButton(index, side) for side in sides)
                  for index in range(bar.count())}

    assert withButton == {'ecosystemTab': False, window.current_tabName: True}
