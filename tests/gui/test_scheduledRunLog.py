# SPDX-License-Identifier: GPL-3.0-or-later
"""The log of each scheduled run, in the real window, with a fixed clock and a fake connection.

The runs are scheduled, started and ended as in test_scheduledRuns (``startTasks`` replaced,
nothing reaches a database). The downloads folder of LUCK is a temporary folder of the test.
"""
import re
from pathlib import Path

import polars as pl
import pytest
from PyQt6.QtWidgets import QMessageBox

from test_MainWindow import connectCalls, fakeDsn, mainWindow, userDataDir  # noqa: F401  (fixtures)
from test_scheduledRuns import answers, at, dropConnection, noon, schedule, window  # noqa: F401  (fixtures)
from MyPackages.ScheduleDialogs import ScheduledRunsDialog
from MyPackages.utils import schedule_methods


@pytest.fixture
def downloads(window, tmp_path):
    """The downloads folder of LUCK, in the temporary folder of the test."""
    folder = tmp_path / 'Downloads'
    folder.mkdir()
    window.cfg_app.index['dataPath'] = str(folder)
    return folder


def logText(run) -> str:
    return Path(run.logPath).read_text(encoding='utf-8')


def lastLine(text) -> str:
    """The line between the two borders that close a log."""
    return text.rstrip().split('\n')[-2]


def reportStatement(window, query, status='executed', error='', time='1 Sec'):
    """Tells the end of a query as the executor does."""
    window.asyncExecute.statementLogged.emit(query, window.i18nNes('execution', 'status', status), error, time)


def endAttempt(window, statuses, errors=None):
    """Ends the running attempt as the executor does, with the full status table."""
    count = len(statuses)
    window.asyncExecute.tasks = pl.DataFrame({
        'status': [window.i18nNes('execution', 'status', status) for status in statuses],
        'shape': ['(1, 1)'] * count, 'time': ['1 Sec'] * count,
        'error': errors or [''] * count})
    window.cursorIsWorking = False
    window.endAsyncExecute(statuses[-1])


def testAScheduledRunWritesItsLogInTheDownloadsFolder(window, monkeypatch, downloads):
    run = schedule(window, monkeypatch, 'script')

    assert Path(run.logPath).parent == downloads
    assert Path(run.logPath).name == f'Luck Schedule-2026-12-19 12-00-00-{run.runId}.log'
    text = logText(run)
    assert f'[DSN]: {fakeDsn}' in text and '[SCHEDULED FOR]: 2026-12-19 12:10' in text


def testAFinishedRunWritesEachQueryAsItEndsAndOneTime(window, monkeypatch, downloads):
    run = schedule(window, monkeypatch, 'script')
    at(window, 10)
    reportStatement(window, 'SELECT 1 AS a')
    #It is written before the run ends
    assert '    SELECT 1 AS a\n  [STATUS]: Executed' in logText(run)
    reportStatement(window, 'SELECT 2 AS b')
    reportStatement(window, 'SELECT 3 AS c')
    #A query that the user added to the block is not of the run
    reportStatement(window, 'SELECT 99')
    endAttempt(window, ['executed'] * 4)

    text = logText(run)
    entry = '  [QUERY]: \n    SELECT {} AS {}\n  [STATUS]: Executed\n  [EXECUTION TIME]: 1 Sec\n'
    end = '============\nRun finished\n============\n'
    assert text.endswith('\n\n[START]: 2026-12-19 12:10:00\n' + ''.join(entry.format(*query) for query in ('1a', '2b', '3c')) + end)
    assert re.findall(r'\d{2}:\d{2}:\d{2}', text) == ['12:10:00']
    assert run.logPath in window.lbl_status.text()


def testAFailedRunWritesEachAttemptItsErrorAndTheQueryNotRun(window, monkeypatch, downloads):
    run = schedule(window, monkeypatch, 'script', attempts=2, wait=5)
    at(window, 10)
    reportStatement(window, 'SELECT 1 AS a')
    reportStatement(window, 'SELECT 2 AS b', 'failed', 'Table not found')
    endAttempt(window, ['executed', 'failed', 'waiting'], ['', 'Table not found', ''])
    at(window, 15)
    reportStatement(window, 'SELECT 2 AS b', 'failed', 'Table not found')
    endAttempt(window, ['failed', 'waiting'], ['Table not found', ''])

    text = logText(run)
    assert '[RETRIES]: up to 1, every 5 minutes' in text
    assert '[ATTEMPT 1 OF 2]: 2026-12-19 12:10:00' in text and '[ATTEMPT 2 OF 2]: 2026-12-19 12:15:00' in text
    assert text.count('  [ERROR]:\n    Table not found') == 2
    assert text.count('SELECT 1 AS a') == 1 and 'SELECT 3 AS c' not in text
    assert '\n[QUERIES NOT RUN]: 1 of 3\n' in text
    assert lastLine(text) == 'Run failed in every attempt'


def testAQueryThatTheExecutorDidNotReportIsTakenFromTheStatusTable(window, monkeypatch, downloads):
    """A stop before the query runs, or an unexpected error, ends it without an entry."""
    run = schedule(window, monkeypatch, 'script')
    at(window, 10)
    reportStatement(window, 'SELECT 1 AS a')
    endAttempt(window, ['executed', 'failed', 'waiting'], ['', 'Unexpected', ''])

    text = logText(run)
    assert text.count('SELECT 1 AS a') == 1
    assert '    SELECT 2 AS b\n  [STATUS]: Failed\n  [ERROR]:\n    Unexpected' in text
    assert lastLine(text) == 'Run failed'


def testAStoppedAndAnAbandonedRunSaySo(window, monkeypatch, downloads):
    stopped = schedule(window, monkeypatch)
    at(window, 10)
    window.stoppingQuery = True
    endAttempt(window, ['failed'])
    window.stoppingQuery = False
    abandoned = schedule(window, monkeypatch, minutes=20)
    at(window, 20)
    schedule_methods.scheduledRunEnded(window, abandoned=True)

    assert lastLine(logText(stopped)) == 'Run stopped by the user'
    text = logText(abandoned)
    assert '[STATUS]: Abandoned by the user: its result is not known' in text
    assert lastLine(text) == 'Run abandoned by the user'


def testTheLateEndOfAnAbandonedQueryIsNotWrittenInTheNextRun(window, monkeypatch, downloads):
    old = window.asyncExecute
    old.abandoned = True
    run = schedule(window, monkeypatch)
    at(window, 10)

    old.statementLogged.emit('SELECT late', 'Executed', '', '9 Sec')

    assert 'SELECT late' not in logText(run)


def testACancelledRunSaysWhyAndWhatItWouldRun(window, monkeypatch, downloads):
    byUser = schedule(window, monkeypatch, 'script')
    window.cancelScheduledRun(byUser.runId)
    withTab = schedule(window, monkeypatch, minutes=20)
    schedule_methods.cancelTabRuns(window, withTab.tabName)

    text = logText(byUser)
    assert text.endswith('Run cancelled by the user\n2026-12-19 12:00:00\n=========================\n')
    assert all(text.count(query) == 1 for query in ('SELECT 1 AS a', 'SELECT 2 AS b', 'SELECT 3 AS c'))
    assert 'Run cancelled: its tab was closed' in logText(withTab)


def testARunThatDidNotStartSaysWhy(window, monkeypatch, downloads, answers):
    other = schedule(window, monkeypatch)
    #Its data source has no connection when its time comes
    dropConnection(window)
    window.dsn, window.conn = 'OTHER_DSN', object()
    at(window, 10)
    window.dsn = fakeDsn
    missed = schedule(window, monkeypatch, minutes=20)
    answers['answers'] = [QMessageBox.StandardButton.No]
    at(window, 30)

    assert 'Run not started: there was no connection\n2026-12-19 12:10:00' in logText(other)
    assert 'Run cancelled: its time passed and the user chose not to run it\n2026-12-19 12:30:00' in logText(missed)


def testALateRunSaysWhyItStartedLater(window, monkeypatch, downloads, answers):
    run = schedule(window, monkeypatch)
    answers['answers'] = [QMessageBox.StandardButton.Yes]
    at(window, 30)
    at(window, 31)

    text = logText(run)
    assert '[NOTE]: Its time passed while LUCK could not start it; the user chose to run it' in text
    assert len(re.findall(r'\d{2}:\d{2}:\d{2}', text)) == 1


def testARetryWithoutConnectionIsWritten(window, monkeypatch, downloads):
    run = schedule(window, monkeypatch, attempts=2)
    at(window, 10)
    endAttempt(window, ['failed'])
    dropConnection(window)
    at(window, 15)

    text = logText(run)
    assert '[ATTEMPT 2 OF 2]: 2026-12-19 12:15:00\n  [STATUS]: Not run: there was no connection' in text
    assert lastLine(text) == 'Run failed: there was no connection for the last attempt'


def testClosingLuckIsWrittenInTheLogs(window, monkeypatch, downloads):
    running = schedule(window, monkeypatch)
    waiting = schedule(window, monkeypatch, minutes=60)
    at(window, 10)

    window.closeScheduledRunLogs()

    text = logText(running)
    assert '[STATUS]: LUCK was closed while it was running: its result is not known' in text
    assert lastLine(text) == 'Run interrupted: LUCK was closed'
    text = logText(waiting)
    assert 'Run not started: LUCK was closed before its time' in text and '[QUERY]: \n    SELECT' in text


def testTheEntryOfTheExecutorHasTheFieldsOfTheRecordedLog(window, monkeypatch, downloads):
    """The same query, written by the executor in both logs."""
    recorded = []
    window.asyncExecute.recInLog.connect(recorded.append)
    run = schedule(window, monkeypatch)
    at(window, 10)

    window.asyncExecute.toLog((None, '2026-12-19 12:10:01', "SELECT 'x'", 'console', 'Failed', 'No table', '3 Sec'))

    lines = recorded[0].strip().split('\n')
    kind = next(line for line in lines if line.startswith('  [TYPE]'))
    lines.remove(kind)
    assert logText(run).endswith('\n'.join(lines[1:]) + '\n')


def testWithoutTheDownloadsFolderTheLogGoesToTheTemporaryFolder(window, monkeypatch, tmp_path, caplog):
    temporary = tmp_path / 'Temp'
    temporary.mkdir()
    window.cfg_app.index['dataPath'] = str(tmp_path / 'missing')
    monkeypatch.setattr(schedule_methods.tempfile, 'gettempdir', lambda: str(temporary))

    run = schedule(window, monkeypatch)

    assert Path(run.logPath).parent == temporary
    assert 'temporary folder' in caplog.text


def testWithoutAnyFolderTheRunGoesOnWithoutALog(window, monkeypatch, tmp_path, caplog):
    window.cfg_app.index['dataPath'] = str(tmp_path / 'missing')
    monkeypatch.setattr(schedule_methods.tempfile, 'gettempdir', lambda: str(tmp_path / 'missing too'))

    run = schedule(window, monkeypatch)
    at(window, 10)

    assert run.logPath == '' and run.state == 'started'
    assert 'has no log' in caplog.text


def testTheListShowsWhereTheLogOfEachRunIs(window, monkeypatch, downloads):
    run = schedule(window, monkeypatch)
    window.cfg_app.index['dataPath'] = str(downloads / 'missing')
    monkeypatch.setattr(schedule_methods.tempfile, 'gettempdir', lambda: str(downloads / 'missing too'))
    schedule(window, monkeypatch, minutes=20)

    dialog = ScheduledRunsDialog(window)
    tips = [dialog.table.item(row, 0).toolTip() for row in range(2)]
    dialog.close()

    assert tips == [f'Log of the run: {run.logPath}', 'This run has no log: it could not be written.']
