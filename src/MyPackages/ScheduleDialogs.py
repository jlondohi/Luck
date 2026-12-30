# SPDX-License-Identifier: GPL-3.0-or-later
"""
The dialogs of the scheduled runs: choosing what runs and when (``ScheduleRunDialog``), and the
list of the scheduled runs, where they are cancelled (``ScheduledRunsDialog``).
"""
import math
from datetime import datetime, timedelta
#Importing PyQt6 packages
from PyQt6.QtCore import QDateTime, Qt, QTimer
from PyQt6.QtWidgets import (QAbstractItemView, QButtonGroup, QDateTimeEdit, QDialog,
    QDialogButtonBox, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QPushButton, QRadioButton,
    QMessageBox, QSpinBox, QTableWidget, QTableWidgetItem, QVBoxLayout)

#What a scheduled run can hold, in the order of the dialog
scheduleScopes = ('query', 'selection', 'script')
#Format of the times of the scheduled runs
timeFormat = 'yyyy-MM-dd HH:mm'
#Seconds of a step of each part of a time
stepSeconds = {QDateTimeEdit.Section.MinuteSection: 60, QDateTimeEdit.Section.HourSection: 3600,
               QDateTimeEdit.Section.DaySection: 86400}


def timeLeft(i18nNes, now: datetime, when: datetime) -> str:
    """
    Return how long is left until a run, for the user, with its two largest parts: "Starts in 1
    hour 15 minutes". The minutes are rounded up, and a past time is told.

    Args:
        i18nNes (callable): The texts of the interface.
        now (datetime): The current time.
        when (datetime): The time of the run.
    """
    if when <= now:
        return i18nNes('schedule', 'left', 'past')
    minutes = math.ceil((when - now).total_seconds() / 60)
    amounts = {'day': minutes // 1440, 'hour': minutes // 60 % 24, 'minute': minutes % 60}
    parts = [f"{amount} {i18nNes('schedule', 'left', unit if amount == 1 else unit + 's')}"
             for unit, amount in amounts.items() if amount]
    return i18nNes('schedule', 'left', 'starts').format(' '.join(parts[:2]))


class RunTimeEdit(QDateTimeEdit):
    """
    A date and time whose arrows go on past the end of a part: one minute before 12:00 is 11:59.
    It starts on the minutes and keeps its part when it takes the focus: Qt would go to the year,
    and an arrow or the wheel would change it unnoticed.

    Methods:
        stepBy(self, steps): Moves the time by steps of the part of the cursor.
        stepEnabled(self): Both arrows work at any time.
        focusInEvent(self, event): Keeps the part that was chosen.
    """
    def __init__(self, when: datetime):
        """Builds the field with the time `when` and its minutes chosen."""
        super().__init__(QDateTime(when))
        self.setDisplayFormat(timeFormat)
        self.setCalendarPopup(True)
        #After the format, which chooses the first part
        self.setCurrentSection(QDateTimeEdit.Section.MinuteSection)

    def focusInEvent(self, event):
        """Takes the focus on the part that was chosen."""
        section = self.currentSection()
        super().focusInEvent(event)
        self.setSelectedSection(section)

    def stepBy(self, steps: int):
        """Moves the time `steps` minutes, hours or days, by the part of the cursor."""
        section = self.currentSection()
        if section not in stepSeconds:
            super().stepBy(steps)
            return
        self.setDateTime(self.dateTime().addSecs(steps * stepSeconds[section]))
        self.setSelectedSection(section)

    def stepEnabled(self):
        """Returns that the time can go up and down."""
        return QDateTimeEdit.StepEnabledFlag.StepUpEnabled | QDateTimeEdit.StepEnabledFlag.StepDownEnabled


class ScheduleRunDialog(QDialog):
    """
    Asks what runs (the query of the cursor, the selection or the whole script), when, and how
    many times a failed run is tried.

    Attributes:
        scopeButtons (QButtonGroup): The choice of what runs, by the index of ``scheduleScopes``.
        timeEdit (QDateTimeEdit): The time of the run. Any can be written; a past one is refused at the end.
        leftLabel (QLabel): How long is left until the time chosen (``timeLeft``).
        attemptsEdit (QSpinBox): The attempts, from 1 (no retry) to the maximum of the policy.
        waitEdit (QSpinBox): The minutes between two attempts.

    Methods:
        __init__(self, i18nNes, now, hasSelection, maxAttempts=1, parent=None, clock=None): Builds the dialog.
        showTimeLeft(self): Writes how long is left until the time chosen.
        accept(self): Closes the dialog when the time has not passed.
        done(self, result): Ends the dialog and its clock.
        scope(self): Returns the chosen scope.
        when(self): Returns the chosen time.
        attempts(self): Returns the chosen attempts.
        waitMinutes(self): Returns the chosen minutes between attempts.
    """
    def __init__(self, i18nNes, now: datetime, hasSelection: bool, maxAttempts: int = 1, parent=None,
                 clock=None):
        """
        Builds the dialog, with the query of the cursor chosen (the selection when there is
        one), a time a quarter of an hour ahead and one attempt.

        Args:
            i18nNes (callable): The texts of the interface.
            now (datetime): The current time.
            hasSelection (bool): Whether the editor has a selection; without one, the selection
                cannot be chosen.
            maxAttempts (int): The most attempts allowed (``schedule-max-attempts``); with 1,
                the attempts and the wait cannot be changed.
            parent (QWidget, optional): The window.
            clock (callable, optional): Gives the time when the user accepts; `now` without it.
        """
        super().__init__(parent)
        self.i18nNes = i18nNes
        self.clock = clock or (lambda: now)
        self.setWindowTitle(i18nNes('schedule', 'title'))
        layout = QVBoxLayout(self)
        form = QFormLayout()
        scopes = QVBoxLayout()
        self.scopeButtons = QButtonGroup(self)
        for index, scope in enumerate(scheduleScopes):
            button = QRadioButton(i18nNes('schedule', 'scopes', scope))
            button.setObjectName(f'scope_{scope}')
            self.scopeButtons.addButton(button, index)
            scopes.addWidget(button)
        self.scopeButtons.button(1).setEnabled(hasSelection)
        self.scopeButtons.button(1 if hasSelection else 0).setChecked(True)
        form.addRow(i18nNes('schedule', 'what'), scopes)
        self.timeEdit = RunTimeEdit(now.replace(second=0, microsecond=0) + timedelta(minutes=15))
        form.addRow(i18nNes('schedule', 'when'), self.timeEdit)
        self.leftLabel = QLabel()
        form.addRow('', self.leftLabel)
        self.timeEdit.dateTimeChanged.connect(self.showTimeLeft)
        self.showTimeLeft()
        #The time passes while the dialog is open
        self.leftTimer = QTimer(self)
        self.leftTimer.timeout.connect(self.showTimeLeft)
        self.leftTimer.start(1000)
        self.attemptsEdit = QSpinBox()
        self.attemptsEdit.setRange(1, max(1, maxAttempts))
        self.attemptsEdit.setEnabled(maxAttempts > 1)
        form.addRow(i18nNes('schedule', 'attempts'), self.attemptsEdit)
        self.waitEdit = QSpinBox()
        self.waitEdit.setRange(1, 24 * 60)
        self.waitEdit.setValue(5)
        self.waitEdit.setEnabled(False)
        self.attemptsEdit.valueChanged.connect(lambda value: self.waitEdit.setEnabled(value > 1))
        form.addRow(i18nNes('schedule', 'wait'), self.waitEdit)
        layout.addLayout(form)
        note = QLabel(i18nNes('schedule', 'note') + '\n' + i18nNes('schedule', 'retry-note'))
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def showTimeLeft(self, *args):
        """Writes how long is left until the time chosen."""
        self.leftLabel.setText(timeLeft(self.i18nNes, self.clock(), self.when()))

    def done(self, result: int):
        """Ends the dialog, and stops its clock."""
        self.leftTimer.stop()
        super().done(result)

    def accept(self):
        """Closes the dialog; with a time that has passed, it says so and stays open."""
        if self.when() <= self.clock():
            QMessageBox.warning(self, self.i18nNes('schedule', 'title'),
                                self.i18nNes('schedule', 'past').format(f'{self.when():%Y-%m-%d %H:%M}'))
            self.timeEdit.setFocus()
            return
        super().accept()

    def scope(self) -> str:
        """Returns the chosen scope, one of ``scheduleScopes``."""
        return scheduleScopes[self.scopeButtons.checkedId()]

    def when(self) -> datetime:
        """Returns the chosen time, without seconds."""
        return self.timeEdit.dateTime().toPyDateTime().replace(second=0, microsecond=0)

    def attempts(self) -> int:
        """Returns the chosen attempts (1 = no retry)."""
        return self.attemptsEdit.value()

    def waitMinutes(self) -> int:
        """Returns the chosen minutes between two attempts."""
        return self.waitEdit.value()


class ScheduledRunsDialog(QDialog):
    """
    The list of the scheduled runs of the session: time, tab, what runs, queries, attempt and
    state. A run that will still start, also a retry, can be cancelled.

    Attributes:
        window (MainWindow): The window that holds the runs (``scheduledRuns``).
        table (QTableWidget): The list, one row per run.
        cancelButton (QPushButton): Cancels the selected run.

    Methods:
        __init__(self, window): Builds the dialog with the runs of the window.
        refresh(self): Writes the list again.
        selectedRun(self): Returns the run of the selected row, or None.
        cancelSelected(self): Cancels the selected run.
    """
    def __init__(self, window):
        """
        Builds the dialog with the runs of `window`.

        Args:
            window (MainWindow): The window that holds the runs.
        """
        super().__init__(window)
        self.window = window
        i18nNes = window.i18nNes
        self.setWindowTitle(i18nNes('schedule', 'list-title'))
        self.resize(720, 320)
        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([i18nNes('schedule', 'columns', name)
                                              for name in ('time', 'tab', 'what', 'queries', 'attempt', 'state')])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self.updateCancelButton)
        #The list is a table of results, so it takes their colors of the profile; rows are
        #selected whole, so the current cell keeps the text color of the others
        self.table.verticalHeader().hide()
        textColor = getattr(window, 'profile', {}).get('result-color_text')
        currentCell = f'\nQAbstractItemView::item:focus {{ color: {textColor}; }}' if textColor else ''
        self.table.setStyleSheet(window.dict_styledSheets.get('MyResultTable', '') + currentCell)
        layout.addWidget(self.table)
        buttons = QHBoxLayout()
        self.cancelButton = QPushButton(i18nNes('schedule', 'cancel-run'))
        self.cancelButton.clicked.connect(self.cancelSelected)
        closeButton = QPushButton(i18nNes('schedule', 'close'))
        closeButton.clicked.connect(self.accept)
        buttons.addWidget(self.cancelButton)
        buttons.addStretch(1)
        buttons.addWidget(closeButton)
        layout.addLayout(buttons)
        self.refresh()

    def refresh(self):
        """Writes the list again, the next run first."""
        i18nNes = self.window.i18nNes
        runs = sorted(self.window.scheduledRuns, key=lambda run: (not run.isOpen, run.when, run.runId))
        self.table.setRowCount(len(runs))
        for row, run in enumerate(runs):
            state = i18nNes('schedule', 'states', run.state)
            if run.retryAt is not None:
                state = state.format(run.retryAt.strftime('%H:%M'))
            if run.reason:
                state = f"{state}: {i18nNes('schedule', 'reasons', run.reason)}"
            values = (run.when.strftime('%Y-%m-%d %H:%M'), run.tabTitle,
                      i18nNes('schedule', 'scopes', run.scope), str(run.queryCount),
                      f'{run.attempt}/{run.attempts}', state)
            #The log of the run, where the user finds what happened
            logTip = i18nNes('schedule', 'log-path').format(run.logPath) if run.logPath else i18nNes('schedule', 'log-none')
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, run.runId)
                item.setToolTip(logTip)
                self.table.setItem(row, column, item)
        self.table.resizeColumnsToContents()
        self.updateCancelButton()

    def selectedRun(self):
        """Returns the run of the selected row, or None."""
        items = self.table.selectedItems()
        if not items:
            return None
        runId = items[0].data(Qt.ItemDataRole.UserRole)
        return next((run for run in self.window.scheduledRuns if run.runId == runId), None)

    def updateCancelButton(self):
        """Enables Cancel only for a selected run that will still start."""
        run = self.selectedRun()
        self.cancelButton.setEnabled(run is not None and run.isOpen)

    def cancelSelected(self):
        """Cancels the selected run and writes the list again."""
        run = self.selectedRun()
        if run is not None:
            self.window.cancelScheduledRun(run.runId)
            self.refresh()
