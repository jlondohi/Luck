# SPDX-License-Identifier: GPL-3.0-or-later
"""Scheduled runs in the real window, with a fixed clock and a fake connection.

The window starts with a temporary user folder; the connection is a fake object with the DSN
of the session, the clock of the window is replaced, the dialog of a new run is answered by the
tests and ``startTasks`` is replaced, so nothing reaches a database.
"""
from datetime import datetime, timedelta

import pytest
import yaml
from PyQt6.QtCore import QDateTime, QPoint, QPointF, Qt
from PyQt6.QtGui import QTextCursor, QWheelEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDateTimeEdit, QMessageBox

from test_MainWindow import connectCalls, fakeDsn, mainWindow, userDataDir  # noqa: F401  (fixtures)
from MyPackages.ScheduleDialogs import ScheduleRunDialog, ScheduledRunsDialog, timeLeft
from MyPackages.YamlHandler import YamlHandler
from MyPackages.utils import execute_methods

noon = datetime(2026, 12, 19, 12, 0)


class Clock:
    """A clock that the tests move."""

    def __init__(self):
        self.now = noon

    def __call__(self):
        return self.now


@pytest.fixture
def answers(monkeypatch):
    """Answers every message box with the next answer given and keeps what each one said."""
    state = {'answers': [], 'shown': []}

    def exec_(box):
        state['shown'].append(box.text())
        return state['answers'].pop(0) if state['answers'] else QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, 'exec', exec_)
    return state


@pytest.fixture
def window(mainWindow, monkeypatch, answers):
    """The window connected to the fake DSN, with a fixed clock and the started runs kept."""
    clock = Clock()
    mainWindow.scheduleClock = clock
    mainWindow.clock = clock
    mainWindow.conn = object()
    mainWindow.dsn = fakeDsn
    mainWindow.connections.put(fakeDsn, mainWindow.conn)
    mainWindow.tabInfo[mainWindow.current_tabName]['dsn'] = fakeDsn
    started = []
    #The DSN each run is started on
    mainWindow.startedDsns = []
    monkeypatch.setattr(mainWindow, 'startTasks', lambda tasks, tabName, dsn=None: (
        started.append((tasks, tabName)), mainWindow.startedDsns.append(dsn)))
    mainWindow.started = started
    mainWindow.current_etlEditor.setPlainText('SELECT 1 AS a;\nSELECT 2 AS b;\nSELECT 3 AS c;')
    yield mainWindow
    mainWindow.scheduleTimer.stop()
    #Without runs, the close of the window is not refused (a message box would answer No):
    ##a window left open keeps its threads running until it is garbage collected, which
    ##aborts Python
    mainWindow.scheduledRuns.clear()


def dropConnection(window):
    """Leaves the DSN of the window without a connection, shared or kept in the registry."""
    window.conn = None
    window.connections.take(fakeDsn)


def schedule(window, monkeypatch, scope='query', minutes=10, attempts=1, wait=5):
    """Schedules a run of `scope` at noon plus `minutes`, as if the dialog was answered."""
    monkeypatch.setattr(window, 'askScheduleRun',
                        lambda hasSelection: (scope, noon + timedelta(minutes=minutes), attempts, wait))
    return window.scheduleRun()


def at(window, minutes):
    """Moves the clock and checks the runs, as the timer does."""
    window.clock.now = noon + timedelta(minutes=minutes)
    window.checkScheduledRuns()


def queries(tasks):
    return tasks['query'].to_list()


def testTheMenuHasTheScheduledRuns(window):
    actions = window.menuSQL.actions()

    assert window.actionScheduleRun in actions and window.actionScheduledRuns in actions
    assert window.actionScheduleRun.isVisible()
    assert window.actionScheduleRun.text() == 'Schedule run...'


def testARunStartsAtItsTimeWithTheQueriesOfWhenItWasScheduled(window, monkeypatch):
    run = schedule(window, monkeypatch, 'script')
    tabName = window.current_tabName
    window.current_etlEditor.setPlainText('DROP TABLE changed_later;')

    assert window.scheduleTimer.isActive()
    at(window, 9)
    assert window.started == []

    at(window, 10)

    assert len(window.started) == 1
    tasks, startedTab = window.started[0]
    assert startedTab == tabName
    assert [query.strip() for query in queries(tasks)] == ['SELECT 1 AS a', 'SELECT 2 AS b', 'SELECT 3 AS c']
    assert run.state == 'started' and run.startedAt == noon + timedelta(minutes=10)
    assert not window.scheduleTimer.isActive()


def testTheScopesTakeTheQueryTheSelectionOrTheScript(window, monkeypatch):
    editor = window.current_etlEditor
    cursor = editor.textCursor()
    cursor.setPosition(0)
    editor.setTextCursor(cursor)
    query = schedule(window, monkeypatch, 'query')
    cursor.setPosition(0)
    cursor.movePosition(QTextCursor.MoveOperation.Down, QTextCursor.MoveMode.KeepAnchor, 2)
    cursor.movePosition(QTextCursor.MoveOperation.EndOfLine, QTextCursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)
    selection = schedule(window, monkeypatch, 'selection')
    script = schedule(window, monkeypatch, 'script')

    assert (query.queryCount, selection.queryCount, script.queryCount) == (1, 3, 3)
    assert [run.runId for run in window.scheduledRuns] == [1, 2, 3]


def testARunWaitsWhileAnotherBlockRuns(window, monkeypatch):
    run = schedule(window, monkeypatch)
    window.cursorIsWorking = True

    at(window, 10)
    assert window.started == [] and run.state == 'waiting'

    window.cursorIsWorking = False
    at(window, 40)

    assert len(window.started) == 1 and run.state == 'started'


def testARunKeepsTheDataSourceOfItsTabAndRunsOnItsConnection(window, monkeypatch):
    run = schedule(window, monkeypatch)
    ownConnection = window.conn
    #The tab and the window move to another data source; the run keeps its own, still connected
    window.connections.put(fakeDsn, ownConnection)
    window.tabInfo[window.current_tabName]['dsn'] = 'OTHER_DSN'
    window.dsn, window.conn = 'OTHER_DSN', object()

    assert fakeDsn in execute_methods.dsnsInUse(window)
    at(window, 10)

    assert run.dsn == fakeDsn and run.state == 'started'
    assert window.startedDsns == [fakeDsn]


def testARunWhoseDataSourceHasNoConnectionIsNotRun(window, monkeypatch, answers):
    run = schedule(window, monkeypatch)
    dropConnection(window)
    window.dsn, window.conn = 'OTHER_DSN', object()

    at(window, 10)

    assert window.started == []
    assert run.state == 'not-run' and run.reason == 'no-connection'
    assert 'there was no connection' in answers['shown'][-1]


def testWithoutAConnectionItIsNotRun(window, monkeypatch):
    run = schedule(window, monkeypatch)
    dropConnection(window)

    at(window, 10)

    assert window.started == [] and run.reason == 'no-connection'


def testACancelledRunDoesNotStart(window, monkeypatch):
    run = schedule(window, monkeypatch)

    assert window.cancelScheduledRun(run.runId) is True

    assert not window.scheduleTimer.isActive()
    at(window, 10)
    assert window.started == [] and run.state == 'cancelled'
    assert window.cancelScheduledRun(run.runId) is False


def testTheListShowsAndCancelsTheRuns(window, monkeypatch):
    first = schedule(window, monkeypatch, minutes=20)
    second = schedule(window, monkeypatch, minutes=10)
    dialog = ScheduledRunsDialog(window)

    assert dialog.table.rowCount() == 2
    assert dialog.table.item(0, 0).text() == '2026-12-19 12:10'
    assert dialog.table.item(0, 4).text() == '1/1'
    assert dialog.table.item(0, 5).text() == 'Pending'
    assert not dialog.cancelButton.isEnabled()

    dialog.table.selectRow(0)
    assert dialog.cancelButton.isEnabled()
    dialog.cancelSelected()

    assert second.state == 'cancelled' and first.state == 'pending'
    assert dialog.table.item(1, 5).text() == 'Cancelled'
    dialog.deleteLater()


def testAPassedTimeAsksBeforeRunning(window, monkeypatch, answers):
    runNow = schedule(window, monkeypatch, minutes=10)
    dropped = schedule(window, monkeypatch, minutes=11)
    answers['answers'] = [QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.No]

    at(window, 60)

    assert 'did not start at its time' in answers['shown'][0]
    assert dropped.state == 'cancelled'
    assert runNow.state == 'waiting'
    at(window, 60)
    assert runNow.state == 'started' and len(window.started) == 1


def testClosingTheTabOfAPendingRunAsks(window, monkeypatch, answers):
    run = schedule(window, monkeypatch)
    tabName = window.current_tabName
    index = window.tabWidget.currentIndex()

    answers['answers'] = [QMessageBox.StandardButton.No]
    window.closeTab(index)
    assert tabName in window.tabInfo and run.state == 'pending'

    answers['answers'] = [QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.Discard]
    window.closeTab(index)
    assert tabName not in window.tabInfo and run.state == 'cancelled'
    assert 'scheduled run(s) that did not start' in answers['shown'][0]


def testClosingLuckWithAPendingRunAsks(window, monkeypatch, answers):
    schedule(window, monkeypatch)

    answers['answers'] = [QMessageBox.StandardButton.No]
    window.close()
    assert window.isVisible()
    assert 'lost when LUCK closes' in answers['shown'][-1]

    answers['answers'] = [QMessageBox.StandardButton.Yes]
    window.close()
    assert not window.isVisible()


def testTheReviewAndTheParametersAreAskedWhenScheduling(window, monkeypatch, answers):
    window.current_etlEditor.setPlainText('DELETE FROM dogs')
    answers['answers'] = [QMessageBox.StandardButton.No]

    assert schedule(window, monkeypatch) is None

    assert window.scheduledRuns == []
    assert any('DELETE' in text or 'WHERE' in text for text in answers['shown'])


def testWithoutAConnectionNothingIsScheduled(window, monkeypatch, answers):
    window.conn = None

    assert schedule(window, monkeypatch) is None
    assert window.scheduledRuns == []


def testTheDialogOffersTheSelectionOnlyWithOne(qapp):
    texts = lambda *keys: '/'.join(keys)
    without = ScheduleRunDialog(texts, noon.replace(second=30), hasSelection=False)
    withSelection = ScheduleRunDialog(texts, noon, hasSelection=True)

    assert without.scope() == 'query'
    assert not without.scopeButtons.button(1).isEnabled()
    assert withSelection.scope() == 'selection'
    assert without.when() == noon + timedelta(minutes=15)
    assert without.attempts() == 1 and not without.attemptsEdit.isEnabled()


def testATimeBeforeTheNextHourCanBeWritten(qtbot):
    """At 11:51 the dialog proposes 12:06: the hour goes back while its minutes are still 06."""
    dialog = ScheduleRunDialog(lambda *keys: '/'.join(keys), noon.replace(hour=11, minute=51), hasSelection=False)
    qtbot.addWidget(dialog)
    edit, section = dialog.timeEdit, QDateTimeEdit.Section
    assert dialog.when() == noon.replace(minute=6)

    for part, text in ((section.HourSection, '11'), (section.MinuteSection, '53')):
        edit.setSelectedSection(part)
        QTest.keyClicks(edit, text)

    assert dialog.when() == noon.replace(hour=11, minute=53)


def testTheArrowsGoOnToTheOtherHourAndDay(qtbot):
    dialog = ScheduleRunDialog(lambda *keys: '/'.join(keys), noon.replace(hour=23, minute=40), hasSelection=False)
    qtbot.addWidget(dialog)
    edit, section = dialog.timeEdit, QDateTimeEdit.Section

    edit.setCurrentSection(section.MinuteSection)
    edit.stepBy(5)
    assert dialog.when() == noon.replace(hour=0, minute=0) + timedelta(days=1)
    edit.stepBy(-1)
    assert dialog.when() == noon.replace(hour=23, minute=59)
    assert edit.currentSection() == section.MinuteSection


def testAPastTimeIsToldAndTheDialogStaysOpen(qtbot, monkeypatch):
    told, clock = [], [noon]
    monkeypatch.setattr(QMessageBox, 'warning', lambda parent, title, text: told.append(text))
    dialog = ScheduleRunDialog(lambda *keys: '{}' if keys[-1] == 'past' else '/'.join(keys), noon,
                               hasSelection=False, clock=lambda: clock[0])
    qtbot.addWidget(dialog)
    dialog.show()

    #The time was right when the dialog opened, and passed while it was open
    clock[0] = noon + timedelta(minutes=15, seconds=1)
    dialog.accept()
    assert told == [f'{noon + timedelta(minutes=15):%Y-%m-%d %H:%M}'] and dialog.isVisible()

    clock[0] = noon + timedelta(minutes=14, seconds=59)
    dialog.accept()
    assert len(told) == 1 and dialog.result() == dialog.DialogCode.Accepted


def wheelUp(widget):
    """Turns the wheel of the mouse one step up over `widget`."""
    point = QPoint(20, widget.height() // 2)
    QApplication.sendEvent(widget, QWheelEvent(
        QPointF(point), QPointF(widget.mapToGlobal(point)), QPoint(), QPoint(0, 120), Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))


@pytest.mark.parametrize('step', [lambda edit: QTest.keyClick(edit, Qt.Key.Key_Up), wheelUp])
@pytest.mark.parametrize('reason', [Qt.FocusReason.OtherFocusReason, Qt.FocusReason.TabFocusReason,
                                    Qt.FocusReason.MouseFocusReason, None])
def testAnArrowOrTheWheelChangesTheMinutesAndNotTheYear(qtbot, step, reason):
    """The part chosen at first was the year, and a run was scheduled a year later."""
    dialog = ScheduleRunDialog(lambda *keys: '/'.join(keys), noon, hasSelection=False)
    qtbot.addWidget(dialog)
    dialog.show()
    if reason is not None:
        dialog.timeEdit.setFocus(reason)

    step(dialog.timeEdit)

    assert dialog.when() == noon + timedelta(minutes=16)


@pytest.mark.parametrize('part, later', [('MinuteSection', timedelta(minutes=1)), ('HourSection', timedelta(hours=1)),
                                         ('DaySection', timedelta(days=1))])
def testTheWarningOfAPastTimeKeepsThePartChosen(qtbot, monkeypatch, part, later):
    monkeypatch.setattr(QMessageBox, 'warning', lambda *args: None)
    dialog = ScheduleRunDialog(lambda *keys: '{}' if keys[-1] == 'past' else '/'.join(keys), noon,
                               hasSelection=False)
    qtbot.addWidget(dialog)
    dialog.show()
    edit = dialog.timeEdit
    edit.setDateTime(QDateTime(noon - timedelta(minutes=5)))
    edit.setSelectedSection(getattr(QDateTimeEdit.Section, part))
    dialog.scopeButtons.button(0).setFocus()

    dialog.accept()
    QTest.keyClick(edit, Qt.Key.Key_Up)

    assert dialog.when() == noon - timedelta(minutes=5) + later


@pytest.mark.parametrize('left, text', [
    (timedelta(seconds=1), '1 minuto'), (timedelta(seconds=61), '2 minutos'), (timedelta(minutes=60), '1 hora'),
    (timedelta(minutes=75), '1 hora 15 minutos'), (timedelta(days=1, hours=2, minutes=3), '1 día 2 horas'),
    (timedelta(days=365), '365 días'), (timedelta(days=2, minutes=5), '2 días 5 minutos')])
def testTheTimeLeftIsWritten(spanish, left, text):
    assert timeLeft(spanish, noon, noon + left) == f'Empieza en {text}'
    assert timeLeft(spanish, noon, noon) == 'Esa hora ya pasó'


@pytest.fixture
def spanish(srcPath):
    """The texts of LUCK in Spanish."""
    return YamlHandler(str(srcPath / 'resources' / 'i18n' / 'es-CO.yaml')).getNested


def testTheDialogShowsTheTimeLeftAsItChanges(qtbot, spanish):
    clock = [noon]
    dialog = ScheduleRunDialog(spanish, noon, hasSelection=False, clock=lambda: clock[0])
    qtbot.addWidget(dialog)
    assert dialog.leftLabel.text() == 'Empieza en 15 minutos'

    dialog.timeEdit.setDateTime(QDateTime(noon.replace(year=noon.year + 1)))
    assert dialog.leftLabel.text() == 'Empieza en 365 días'

    #The time passes while the dialog is open, until it ends
    dialog.timeEdit.setDateTime(QDateTime(noon + timedelta(minutes=2)))
    clock[0] = noon + timedelta(minutes=2)
    dialog.leftTimer.timeout.emit()
    assert dialog.leftLabel.text() == 'Esa hora ya pasó'
    dialog.reject()
    assert not dialog.leftTimer.isActive()


def testTheDialogOffersTheAttemptsOfThePolicy(qapp):
    texts = lambda *keys: '/'.join(keys)
    dialog = ScheduleRunDialog(texts, noon, hasSelection=False, maxAttempts=3)

    assert dialog.attemptsEdit.isEnabled() and dialog.attemptsEdit.maximum() == 3
    assert not dialog.waitEdit.isEnabled()
    dialog.attemptsEdit.setValue(3)
    dialog.waitEdit.setValue(15)
    assert (dialog.attempts(), dialog.waitMinutes()) == (3, 15)
    assert dialog.waitEdit.isEnabled()


@pytest.fixture
def disabledWindow(qtbot, srcPath, userDataDir, connectCalls):
    from MyPackages.MainWindow import MainWindow
    path = userDataDir / 'Settings' / 'config_app.yaml'
    settings = yaml.safe_load(path.read_text(encoding='utf-8'))
    settings['schedule-enabled'] = False
    path.write_text(yaml.safe_dump(settings, allow_unicode=True), encoding='utf-8')
    window = MainWindow(srcPath, userDataDir)
    qtbot.waitUntil(lambda: bool(connectCalls) and window.asyncConnMan.isFinished(), timeout=5000)
    yield window
    if window.isVisible():
        window.close()


def testThePolicyHidesTheScheduledRuns(disabledWindow, monkeypatch):
    monkeypatch.setattr(disabledWindow, 'askScheduleRun', lambda hasSelection: pytest.fail('asked'))

    assert not disabledWindow.scheduleEnabled
    assert not disabledWindow.actionScheduleRun.isVisible()
    assert not disabledWindow.actionScheduledRuns.isVisible()
    assert disabledWindow.scheduleRun() is None


def testARefusedCloseOfTheScriptKeepsTheRuns(window, monkeypatch, answers):
    run = schedule(window, monkeypatch)
    tabName = window.current_tabName
    window.current_etlEditor.insertPlainText('-- changed\n')
    #Yes to closing the tab with its runs, then Cancel when asked to save the script
    answers['answers'] = [QMessageBox.StandardButton.Yes, QMessageBox.StandardButton.Cancel]

    window.closeTab(window.tabWidget.currentIndex())

    assert tabName in window.tabInfo
    assert run.state == 'pending'


# --- Retries --------------------------------------------------------------------------------

def endAttempt(window, statuses):
    """Ends the running attempt as the executor does, with the status of each query."""
    import polars as pl
    failed = window.i18nNes('execution', 'status', 'failed')
    executed = window.i18nNes('execution', 'status', 'executed')
    window.asyncExecute.tasks = pl.DataFrame({'status': [failed if status == 'failed' else executed
                                                         for status in statuses]})
    window.cursorIsWorking = False
    window.endAsyncExecute(statuses[-1])


def testTheMostAttemptsComeFromThePolicy(window):
    assert window.scheduleMaxAttempts == 3


def testAFailedRunIsTriedAgainFromTheFailedQuery(window, monkeypatch):
    run = schedule(window, monkeypatch, 'script', attempts=3, wait=5)
    at(window, 10)
    endAttempt(window, ['executed', 'failed', 'waiting'])

    assert run.state == 'retrying' and run.attempt == 2
    assert run.retryAt == noon + timedelta(minutes=15)
    assert 'tried again at 12:15' in window.lbl_status.text()
    at(window, 14)
    assert len(window.started) == 1

    at(window, 15)

    assert len(window.started) == 2
    tasks, _ = window.started[1]
    assert [query.strip() for query in queries(tasks)] == ['SELECT 2 AS b', 'SELECT 3 AS c']
    assert run.state == 'started'
    endAttempt(window, ['executed', 'executed'])
    assert run.state == 'finished' and run.attempt == 2
    assert not window.scheduleTimer.isActive()


def testTheRetriesStopAfterTheAttemptsChosen(window, monkeypatch):
    run = schedule(window, monkeypatch, attempts=2, wait=1)
    at(window, 10)
    endAttempt(window, ['failed'])
    at(window, 11)
    endAttempt(window, ['failed'])

    assert run.state == 'failed' and run.reason == 'query-failed' and run.attempt == 2
    at(window, 30)
    assert len(window.started) == 2


def testTheAttemptsCannotPassThePolicy(window, monkeypatch):
    run = schedule(window, monkeypatch, attempts=8)

    assert run.attempts == 3


def testWithoutRetriesAFailedRunFails(window, monkeypatch):
    run = schedule(window, monkeypatch)
    at(window, 10)
    endAttempt(window, ['failed'])

    assert run.state == 'failed' and run.attempt == 1


def testAStoppedRunIsNotTriedAgain(window, monkeypatch):
    run = schedule(window, monkeypatch, attempts=3)
    at(window, 10)
    window.stoppingQuery = True
    endAttempt(window, ['failed'])

    assert run.state == 'failed' and run.reason == 'stopped'


def testAnAbandonedRunIsNotTriedAgain(window, monkeypatch):
    from MyPackages.utils.schedule_methods import scheduledRunEnded
    run = schedule(window, monkeypatch, attempts=3)
    at(window, 10)

    scheduledRunEnded(window, abandoned=True)

    assert run.state == 'failed' and run.reason == 'stopped'
    assert window.activeScheduledRun is None


def testAQueryRunWithoutScheduleChangesNoRun(window, monkeypatch):
    run = schedule(window, monkeypatch, attempts=3)

    endAttempt(window, ['failed'])

    assert run.state == 'pending'


def testARetryWithoutConnectionCountsAsAnAttempt(window, monkeypatch):
    run = schedule(window, monkeypatch, attempts=3, wait=5)
    at(window, 10)
    endAttempt(window, ['failed'])
    dropConnection(window)

    at(window, 15)

    assert run.state == 'retrying' and run.attempt == 3
    assert run.retryAt == noon + timedelta(minutes=20)
    assert len(window.started) == 1


def testARetryCanBeCancelled(window, monkeypatch):
    run = schedule(window, monkeypatch, attempts=2)
    at(window, 10)
    endAttempt(window, ['failed'])

    assert window.cancelScheduledRun(run.runId) is True
    at(window, 20)
    assert len(window.started) == 1 and run.state == 'cancelled'


def testTheListShowsTheAttemptAndTheRetry(window, monkeypatch):
    run = schedule(window, monkeypatch, attempts=3, wait=5)
    at(window, 10)
    endAttempt(window, ['failed'])
    dialog = ScheduledRunsDialog(window)

    assert dialog.table.item(0, 4).text() == '2/3'
    assert dialog.table.item(0, 5).text() == 'Retry at 12:15'
    dialog.table.selectRow(0)
    assert dialog.cancelButton.isEnabled()
    dialog.deleteLater()
    assert run.isOpen
