# SPDX-License-Identifier: GPL-3.0-or-later
"""
Scheduling the run of a query, of the selection or of the whole script for a later time
(SQL > Schedule run...), and the list where the scheduled runs are seen and cancelled (SQL >
Scheduled runs). Everything is prepared when the run is scheduled (``prepareTasks``: the
review, the parameters, the ``--#assert`` conditions), so later edits of the tab do not change
it; a timer of the window starts it at its time in its tab. A run whose query fails is tried
again, up to the attempts chosen, from the failed query on (``scheduledRunEnded``). The runs
live in the session of LUCK: closing LUCK, or the tab of a run, asks first. An administrator
can turn the feature off (``schedule-enabled``) and limit the attempts
(``schedule-max-attempts``). Each run keeps its own log from the moment it is scheduled
(``core.scheduledRunLog``), in the downloads folder of LUCK or, when it cannot be written, in
the temporary folder of the system. Its functions are bound to ``MainWindow`` as methods, so
they take the window as ``self``.
"""
import logging
import tempfile
#Importing PyQt6 packages
from PyQt6.QtWidgets import QDialog, QMessageBox
from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.ScheduleDialogs import ScheduleRunDialog, ScheduledRunsDialog
from MyPackages.SessionHandler import checkBackupFolder
from MyPackages.core.scheduledRunLog import (appendLines, attemptLine, closingLines, entryLines,
    field, freeLogPath, headerLines, indented, noticeLines, resultColumns)
from MyPackages.core.sqlText import utf16Length
from MyPackages.core.scheduledRuns import (ScheduledRun, cancelledState, dueRuns, endAttempt,
    failedRow, notRunState, openRuns, retryingState, startedState, waitingState)

#Setting of config_app.yaml that turns the scheduled runs on or off
scheduleEnabledSetting = 'schedule-enabled'
#Setting of config_app.yaml with the most attempts of a scheduled run, its default and range
scheduleMaxAttemptsSetting = 'schedule-max-attempts'
scheduleMaxAttemptsDefault = 3
scheduleMaxAttemptsRange = (1, 10)
#Milliseconds between two checks of the scheduled runs
scheduleCheckInterval = 5 * 1000


#Function to know whether the scheduled runs are allowed
def resolveScheduleEnabled(userSettings: dict | None, policy: AdminPolicy | None = None) -> tuple[bool, list]:
    """
    Return whether the scheduled runs are allowed (``schedule-enabled``, true by default; an
    administrator can lock it), and the problems found.

    Args:
        userSettings (dict | None): The user's ``config_app.yaml``.
        policy (AdminPolicy | None): The administrator's policy; read from the system when None.

    Returns:
        tuple[bool, list[str]]: The setting and the warnings, to be logged by the caller.
    """
    if policy is None:
        policy = AdminPolicy()
    enabled, _ = policy.resolveBool(scheduleEnabledSetting, userSettings, True)
    return enabled, list(policy.warnings)


#Function to know the most attempts of a scheduled run
def resolveScheduleMaxAttempts(userSettings: dict | None, policy: AdminPolicy | None = None) -> tuple[int, list]:
    """
    Return the most attempts that a scheduled run may have (``schedule-max-attempts``, 3 by
    default, from 1 = no retry to 10; an administrator can lock it), and the problems found.

    Args:
        userSettings (dict | None): The user's ``config_app.yaml``.
        policy (AdminPolicy | None): The administrator's policy; read from the system when None.

    Returns:
        tuple[int, list[str]]: The setting and the warnings, to be logged by the caller.
    """
    if policy is None:
        policy = AdminPolicy()
    attempts, _ = policy.resolveInt(scheduleMaxAttemptsSetting, userSettings, scheduleMaxAttemptsDefault,
                                    *scheduleMaxAttemptsRange)
    return attempts, list(policy.warnings)


#Function to show the actions of the scheduled runs only when they are allowed
def applySchedulePolicy(self, *args):
    """Shows the actions of the scheduled runs in the SQL menu only when they are allowed."""
    for action in (self.actionScheduleRun, self.actionScheduledRuns):
        action.setVisible(self.scheduleEnabled)
        action.setEnabled(self.scheduleEnabled)


#Function to ask what runs and when
def askScheduleRun(self, hasSelection, *args):
    """
    Shows the dialog of a new scheduled run.

    Args:
        hasSelection (bool): Whether the editor has a selection.

    Returns:
        tuple[str, datetime, int, int] | None: The scope, the time, the attempts and the
        minutes between them, or None when cancelled.
    """
    dialog = ScheduleRunDialog(self.i18nNes, self.scheduleClock(), hasSelection, self.scheduleMaxAttempts, self,
                               clock=self.scheduleClock)
    dialog.setStyleSheet(self.dict_styledSheets.get('QMessageBox', ''))
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return None
    return dialog.scope(), dialog.when(), dialog.attempts(), dialog.waitMinutes()


#Function to take the queries of a scope from the editor
def scheduledQueries(self, scope, *args):
    """
    Returns the queries of `scope` from the editor of the current tab, without comments, with
    their origin for the ``--#assert`` conditions and "Go to query".

    Args:
        scope (str): 'query', 'selection' or 'script'.

    Returns:
        tuple[str, tuple]: The queries and their origin (editor, text, offset).
    """
    editor = self.current_etlEditor
    if scope == 'query':
        rawQuery, leftIndex, _ = self.identifyQuery()
        #The offset is a position of Qt, which counts an emoji as two characters
        return self.cleanQ(rawQuery), (editor, rawQuery, utf16Length(editor.toPlainText()[:leftIndex]))
    if scope == 'selection':
        cursor = editor.textCursor()
        selected = cursor.selectedText()
        #selectedText ends lines with U+2029, one character as '\n'
        return self.cleanQ(selected), (editor, selected, cursor.selectionStart())
    text = editor.toPlainText()
    return self.cleanQ(text), (editor, text, 0)


#Function to schedule a run
def scheduleRun(self, *args):
    """
    Schedules the run of the query of the cursor, of the selection or of the whole script of
    the current tab, at a time chosen by the user. It needs the connection (the run keeps its
    data source). The queries are prepared now, with every question of a normal run (the
    review, the parameters).
    """
    if not self.scheduleEnabled or not self.tabWidget or self.isSettingsTabShown():
        return None
    if not self.verifyConn():
        return None
    tabName = self.current_tabName
    if tabName not in self.tabInfo:
        return None
    answer = self.askScheduleRun(self.current_etlEditor.textCursor().hasSelection())
    if answer is None:
        return None
    scope, when, attempts, waitMinutes = answer
    queries, origin = self.scheduledQueries(scope)
    if not queries:
        return None
    tasks = self.prepareTasks(queries, 'console', False, origin)
    if tasks is None:
        return None
    index = next(index for index in range(self.tabWidget.count())
                 if self.tabWidget.widget(index).objectName() == tabName)
    #The run keeps the DSN of its tab: it runs there even if the tab changes its DSN later
    dsn = self.tabInfo[tabName].get('dsn') or getattr(self, 'dsn', None)
    run = ScheduledRun(self.nextScheduledRunId, when, tabName, self.tabWidget.tabText(index), scope,
                       dsn, tasks, attempts=min(max(attempts, 1), self.scheduleMaxAttempts),
                       waitMinutes=waitMinutes)
    self.nextScheduledRunId += 1
    self.scheduledRuns.append(run)
    if not self.scheduleTimer.isActive():
        self.scheduleTimer.start()
    logging.info(f'Run {run.runId} scheduled for {when:%Y-%m-%d %H:%M} ({run.queryCount} queries, '
                 f'{run.attempts} attempts)')
    self.lbl_status.setText(self.i18nNes('schedule', 'scheduled').format(f'{when:%Y-%m-%d %H:%M}'))
    openRunLog(self, run)
    return run


#Function to choose the folder of the logs of the scheduled runs
def scheduleLogFolder(self, *args) -> str | None:
    """
    Returns the folder of the logs of the scheduled runs: the downloads folder of LUCK
    (``dataPath``) when a file can be written there, otherwise the temporary folder of the
    system. Each folder that cannot be used is logged.

    Returns:
        str | None: The folder, or None when neither can be written.
    """
    preferred = str(self.cfg_app.index.get('dataPath') or '')
    for folder in (preferred, tempfile.gettempdir()):
        problem = checkBackupFolder(folder)
        if problem is None:
            if folder != preferred:
                logging.warning(f'The logs of the scheduled runs are written to the temporary folder: {folder}')
            return folder
        logging.warning(f'A folder for the logs of the scheduled runs cannot be used: {problem}')
    return None


#Function to start the log of a scheduled run
def openRunLog(self, run, *args):
    """
    Creates the log of the run `run` with its header (``headerLines``). When no folder can be
    written, the run has no log (``logPath`` stays empty), the failure is logged and the user is
    told in the status bar; the run itself is not changed.
    """
    now = self.scheduleClock()
    folder = scheduleLogFolder(self)
    if folder is None:
        logging.error(f'Scheduled run {run.runId} has no log: no folder can be written')
        self.lbl_status.setText(self.i18nNes('schedule', 'log-failed'))
        return None
    run.logPath = str(freeLogPath(folder, run.runId, now))
    if writeRunLog(self, run, headerLines(self.i18nNes, run, self.user, self.getFullUsername())):
        logging.info(f'Log of scheduled run {run.runId}: {run.logPath}')


#Function to add lines to the log of a scheduled run
def writeRunLog(self, run, lines, *args) -> bool:
    """
    Appends `lines` to the log of the run `run`. A log that cannot be written is left (the run
    goes on without it): the failure is logged and the user is told in the status bar.

    Returns:
        bool: True when the lines were written.
    """
    if not run.logPath:
        return False
    try:
        appendLines(run.logPath, lines)
    except OSError as exc:
        logging.error(f'The log of scheduled run {run.runId} could not be written ({exc}): {run.logPath}')
        run.logPath = ''
        self.lbl_status.setText(self.i18nNes('schedule', 'log-failed'))
        return False
    return True


#Function to write the final state of a scheduled run in its log
def endRunLog(self, run, reasonKey='', *args):
    """
    Writes the end of the run `run` in its log (``closingLines``) and tells the user in the
    status bar where the log is.

    Args:
        reasonKey (str): A key of ``schedule.log.ends`` for the ends that the state does not
            tell (cancelled, missed, abandoned).
    """
    if writeRunLog(self, run, closingLines(self.i18nNes, run, self.scheduleClock(), reasonKey)):
        state = self.i18nNes('schedule', 'states', run.state)
        self.lbl_status.setText(self.i18nNes('schedule', 'log-saved').format(state, run.logPath))


#Function to close the logs of the runs when LUCK closes
def closeScheduledRunLogs(self, *args):
    """
    Writes in the log of each run that did not start, and of the run that is running, that LUCK
    closed: the runs live in LUCK and end with it.
    """
    closing = [(run, 'luck-closed' if run.startedAt is None else 'luck-closed-waiting')
               for run in openRuns(getattr(self, 'scheduledRuns', ()))]
    active = getattr(self, 'activeScheduledRun', None)
    if active is not None:
        logUnknownResult(self, active, 'unknown-closed')
        closing.append((active, 'luck-closed-running'))
    if not closing:
        return None
    now = self.scheduleClock()
    for run, reasonKey in closing:
        writeRunLog(self, run, closingLines(self.i18nNes, run, now, reasonKey))


#Function to check the scheduled runs at each tick of the timer
def checkScheduledRuns(self, *args):
    """
    Starts the scheduled run whose time came (``dueRuns``), when LUCK is not running another
    block; the runs whose tab was closed are cancelled. A run whose time passed long ago (the
    computer slept) runs only if the user says so. The timer stops when no run is left.
    While a question of this function is shown, the next ticks do nothing.
    """
    if self.scheduleAsking:
        return None
    for run in openRuns(self.scheduledRuns):
        if run.tabName not in self.tabInfo:
            run.state = cancelledState
            endRunLog(self, run, 'tab-closed')
    start, missed = dueRuns(openRuns(self.scheduledRuns), self.scheduleClock(), self.cursorIsWorking)
    self.scheduleAsking = True
    try:
        for run in missed:
            if self.askMissedRun(run):
                run.state = waitingState
                writeRunLog(self, run, [field(self.i18nNes('schedule', 'log', 'note'),
                                              self.i18nNes('schedule', 'log', 'missed-run'))])
            else:
                run.state = cancelledState
                logging.info(f'Scheduled run {run.runId} cancelled: its time passed')
                endRunLog(self, run, 'missed')
        for run in start:
            self.startScheduledRun(run)
    finally:
        self.scheduleAsking = False
    if not openRuns(self.scheduledRuns):
        self.scheduleTimer.stop()


#Function to ask whether a missed run still runs
def askMissedRun(self, run, *args) -> bool:
    """
    Asks whether the run `run`, whose time passed long ago, runs now.

    Returns:
        bool: True to run it now.
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Question)
    msg.setWindowTitle(self.i18nNes('schedule', 'title'))
    msg.setText(self.i18nNes('schedule', 'missed').format(f'{run.when:%Y-%m-%d %H:%M}', run.tabTitle))
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    return msg.exec() == QMessageBox.StandardButton.Yes


#Function to tell the connection of a scheduled run
def runConnection(self, run, *args):
    """Return the open connection of the DSN of the scheduled run `run`, or None."""
    registry = getattr(self, 'connections', None)
    conn = registry.connection(run.dsn) if registry is not None else None
    if conn is None and run.dsn == getattr(self, 'dsn', None):
        conn = self.conn
    return conn


#Function to start a scheduled run
def startScheduledRun(self, run, *args):
    """
    Sends the run `run` to the executor, in its tab: all its queries, or on a retry the failed
    query and the ones after it (``retryRows``), in a new status table, on the connection of the
    DSN of the run (kept connected while the run is waiting, see ``dsnsInUse``). It does not
    run, and the user is told, when that DSN has no connection; on a retry that attempt counts
    as failed, and the next one is set while attempts are left.
    """
    retry = run.state == retryingState
    conn = runConnection(self, run)
    if retry and not conn:
        logging.warning(f'Scheduled run {run.runId}: attempt {run.attempt} not run (no connection or another data source)')
        writeRunLog(self, run, attemptLine(self.i18nNes, run, self.scheduleClock())
                    + noticeLines(self.i18nNes, 'attempt-not-run'))
        endAttempt(run, run.retryRows[0], self.scheduleClock())
        if run.state == retryingState:
            return None
    if not conn:
        run.state = notRunState
        run.reason = 'no-connection'
        logging.warning(f'Scheduled run {run.runId} not run: {run.reason}')
        endRunLog(self, run)
        msg = QMessageBox(self)
        msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
        msg.setWindowIcon(self.icon)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setWindowTitle(self.i18nNes('schedule', 'title'))
        msg.setText(self.i18nNes('schedule', 'not-run').format(
            f'{run.when:%Y-%m-%d %H:%M}', run.tabTitle, self.i18nNes('schedule', 'reasons', run.reason)))
        msg.exec()
        return None
    rows = run.retryRows if retry else list(range(run.queryCount))
    run.state = startedState
    run.retryRows = rows
    run.startedAt = self.scheduleClock()
    run.attemptLogged = 0
    self.activeScheduledRun = run
    writeRunLog(self, run, attemptLine(self.i18nNes, run, run.startedAt))
    logging.info(f'Scheduled run {run.runId} started, attempt {run.attempt} of {run.attempts} ({len(rows)} queries)')
    self.startTasks(run.tasks[rows] if retry else run.tasks, run.tabName, run.dsn)
    self.lbl_status.setText(self.i18nNes('schedule', 'started').format(run.tabTitle))


#Function to write a query of a scheduled run in its log
def logScheduledStatement(self, query, status, error, time, *args):
    """
    Writes in the log of the scheduled run that is running the entry of the query that just
    ended, with the fields of the recorded log. The queries of the user that joined the block are
    not of the run, and a block that is not of a scheduled run writes nothing.

    Args:
        query (str): The query, with the values of its parameters.
        status (str): Its translated status.
        error (str): Its error.
        time (str): How long it took.
    """
    run = getattr(self, 'activeScheduledRun', None)
    if run is None or run.attemptLogged >= len(run.retryRows):
        return None
    run.loggedRows.add(run.retryRows[run.attemptLogged])
    run.attemptLogged += 1
    writeRunLog(self, run, entryLines(self.i18nNes, query, status, error, time))


#Function to write the queries of an attempt that the executor did not report
def logRestOfAttempt(self, run, tasks, *args):
    """
    Writes the queries of the attempt that ended without an entry of the executor: stopped
    before they ran, or ended by an unexpected error. The ones that never ran are left for the
    closing of the log.

    Args:
        tasks (pl.DataFrame | None): The status table of the attempt.
    """
    if tasks is None or not set(resultColumns) <= set(tasks.columns):
        return None
    ended = [self.i18nNes('execution', 'status', state) for state in ('executed', 'failed')]
    results = tasks.select(resultColumns).to_dicts()[:len(run.retryRows)]
    for row, result in list(zip(run.retryRows, results))[run.attemptLogged:]:
        if result['status'] in ended:
            run.loggedRows.add(row)
            writeRunLog(self, run, entryLines(self.i18nNes, run.tasks['query'][row], result['status'],
                                              result['error'] or '', result['time'] or ''))


#Function to write the query whose end was not seen
def logUnknownResult(self, run, key, *args):
    """
    Writes the query that was running when the user abandoned the run, or closed LUCK: its result
    is not known.

    Args:
        key (str): The text of ``schedule.log`` that says it.
    """
    if run.attemptLogged >= len(run.retryRows):
        return None
    row = run.retryRows[run.attemptLogged]
    run.loggedRows.add(row)
    header = field(self.i18nNes('execution', 'header', 'query'))
    writeRunLog(self, run, ['  ' + header, *indented(run.tasks['query'][row]), *noticeLines(self.i18nNes, key)])


#Function to follow the end of a scheduled run
def scheduledRunEnded(self, stopped=False, abandoned=False, *args):
    """
    Decides what follows the end of the scheduled run that was running (``endAttempt``): it
    finished, it failed, or a retry is set from its first failed query. A run stopped or
    abandoned by the user is not tried again. The result of each query of the attempt and what
    follows are written in the log of the run. Nothing is done when the block that ended was
    not a scheduled run.

    Args:
        stopped (bool): Whether the user stopped the run.
        abandoned (bool): Whether the user abandoned it (its status table is not read).
    """
    run = getattr(self, 'activeScheduledRun', None)
    if run is None:
        return None
    self.activeScheduledRun = None
    rows = run.retryRows
    now = self.scheduleClock()
    if abandoned:
        failed = rows[0]
        logUnknownResult(self, run, 'unknown')
    else:
        tasks = getattr(self.asyncExecute, 'tasks', None)
        statuses = tasks['status'].to_list()[:len(rows)] if tasks is not None else []
        index = failedRow(statuses, self.i18nNes('execution', 'status', 'failed'))
        failed = None if index is None else rows[index]
        logRestOfAttempt(self, run, tasks)
    endAttempt(run, failed, now, stopped or abandoned)
    logging.info(f'Scheduled run {run.runId}, attempt {run.attempt}: {run.state} {run.reason}'.rstrip())
    if run.state != retryingState:
        endRunLog(self, run, 'abandoned' if abandoned else '')
    else:
        self.lbl_status.setText(self.i18nNes('schedule', 'retrying').format(
            run.tabTitle, f'{run.retryAt:%H:%M}'))
        if not self.scheduleTimer.isActive():
            self.scheduleTimer.start()


#Function to cancel a scheduled run
def cancelScheduledRun(self, runId, reasonKey='by-user', *args) -> bool:
    """
    Cancels the run `runId` when it will still start, and writes why in its log.

    Args:
        runId (int): The number of the run.
        reasonKey (str): Why, as a key of ``schedule.log.ends``: by the user, or its tab
            was closed.

    Returns:
        bool: True when it was cancelled.
    """
    run = next((run for run in self.scheduledRuns if run.runId == runId), None)
    if run is None or not run.isOpen:
        return False
    run.state = cancelledState
    logging.info(f'Scheduled run {runId} cancelled')
    endRunLog(self, run, reasonKey)
    if not openRuns(self.scheduledRuns):
        self.scheduleTimer.stop()
    return True


#Function to show the list of the scheduled runs
def showScheduledRuns(self, *args):
    """Shows the list of the scheduled runs of the session (``ScheduledRunsDialog``)."""
    if not self.scheduleEnabled:
        return None
    dialog = ScheduledRunsDialog(self)
    dialog.setStyleSheet(self.dict_styledSheets.get('QMessageBox', ''))
    dialog.exec()


#Function to ask before a tab with scheduled runs closes
def confirmScheduledRunsTab(self, tabName, *args) -> bool:
    """
    Asks, when the tab `tabName` has runs that will still start, whether to close it: its
    runs are cancelled only when the tab is removed (``cancelTabRuns``), so a close refused
    later (Cancel when asked to save the script) keeps them.

    Returns:
        bool: True when the tab can close.
    """
    runs = openRuns(self.scheduledRuns, tabName)
    if not runs:
        return True
    return askAboutOpenRuns(self, self.i18nNes('schedule', 'close-tab').format(len(runs)))


#Function to cancel the runs of a removed tab
def cancelTabRuns(self, tabName, *args):
    """
    Cancels the runs of the tab `tabName` that will still start, when the tab is removed.

    Args:
        tabName (str): Key of the tab in ``tabInfo``.
    """
    for run in openRuns(getattr(self, 'scheduledRuns', ()), tabName):
        cancelScheduledRun(self, run.runId, 'tab-closed')


#Function to ask before LUCK closes with scheduled runs
def confirmScheduledRunsClose(self, *args) -> bool:
    """
    Asks, when runs will still start, whether to close LUCK anyway: the runs live in LUCK and
    are lost.

    Returns:
        bool: True when LUCK can close.
    """
    runs = openRuns(self.scheduledRuns)
    if not runs:
        return True
    return askAboutOpenRuns(self, self.i18nNes('schedule', 'close-luck').format(len(runs)))


#Function to ask a question about the runs that will still start
def askAboutOpenRuns(self, text, *args) -> bool:
    """
    Asks `text` with Yes and No, No by default.

    Returns:
        bool: True for Yes.
    """
    msg = QMessageBox(self)
    msg.setStyleSheet(self.dict_styledSheets['QMessageBox'])
    msg.setWindowIcon(self.icon)
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle(self.i18nNes('schedule', 'list-title'))
    msg.setText(text)
    msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    msg.setDefaultButton(QMessageBox.StandardButton.No)
    return msg.exec() == QMessageBox.StandardButton.Yes
