# SPDX-License-Identifier: GPL-3.0-or-later
"""
The scheduled runs of the window, without Qt: what each one holds and which of them are due.

A scheduled run keeps everything it needs from the moment it was scheduled (the prepared
tasks, the tab, the data source), so later edits of the tab do not change it. The window
checks the runs with a timer (``utils.schedule_methods``); this module only decides, for a
given time, which runs start, which wait and which time passed too long ago to run without
asking (the computer slept, or LUCK was busy with a question), and, when an attempt ends, whether
the run is tried again (``endAttempt``).
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

#States of a scheduled run
pendingState = 'pending'        #Its time has not come
waitingState = 'waiting'        #Its time came while another block was running
startedState = 'started'        #Sent to the executor
retryingState = 'retrying'      #An attempt failed; the next one starts at ``retryAt``
finishedState = 'finished'      #Its queries ran without a failure
failedState = 'failed'          #Its last attempt failed, or it was stopped (see the reason)
cancelledState = 'cancelled'    #Cancelled by the user, or its tab was closed
notRunState = 'not-run'         #Its time came but it could not run (see the reason)
#States that still hold a run that will start
openStates = (pendingState, waitingState, retryingState)
#Time after which a run whose time passed is not started without asking
missedAfter = timedelta(minutes=2)


@dataclass
class ScheduledRun:
    """
    A run scheduled for a time.

    Attributes:
        runId (int): The number of the run, unique in the session of LUCK.
        when (datetime): The time it starts.
        tabName (str): Key of its tab in ``tabInfo``; the results go there.
        tabTitle (str): The title of the tab when it was scheduled, shown in the list.
        scope (str): What runs: 'query', 'selection' or 'script'.
        dsn (str): The data source connected when it was scheduled; it runs only on it.
        tasks (Any): The prepared status table of its queries (``prepareTasks``).
        state (str): One of the states of this module.
        reason (str): Why it did not run ('not-run') or failed ('failed'), as a key of the texts.
        startedAt (datetime | None): When it was sent to the executor.
        attempts (int): The attempts chosen when it was scheduled (1 = no retry).
        waitMinutes (int): The minutes between two attempts.
        attempt (int): The number of the current or last attempt.
        retryAt (datetime | None): When the next attempt starts ('retrying').
        retryRows (list[int]): The rows of its status table that the next attempt runs: the
            failed query and the ones after it.
        logPath (str): The log of the run (``core.scheduledRunLog``); empty when it could not
            be written.
        loggedRows (set[int]): The rows of its status table already written in its log.
        attemptLogged (int): How many queries of the current attempt are written in its log.
    """
    runId: int
    when: datetime
    tabName: str
    tabTitle: str
    scope: str
    dsn: str
    tasks: Any = field(repr=False)
    state: str = pendingState
    reason: str = ''
    startedAt: datetime | None = None
    attempts: int = 1
    waitMinutes: int = 5
    attempt: int = 1
    retryAt: datetime | None = None
    retryRows: list = field(default_factory=list)
    logPath: str = ''
    loggedRows: set = field(default_factory=set)
    attemptLogged: int = 0

    @property
    def isOpen(self) -> bool:
        """True while the run will still start."""
        return self.state in openStates

    @property
    def queryCount(self) -> int:
        """The number of queries of the run."""
        return getattr(self.tasks, 'height', 0)


def dueRuns(runs, now: datetime, busy: bool) -> tuple[list, list]:
    """
    Return the runs to start now and the runs whose time passed too long ago.

    A pending run is due when its time came. When LUCK is running another block (`busy`),
    the due runs wait (their state becomes 'waiting') and none starts; a waiting run starts
    as soon as LUCK is free, however long it waited. A run waiting for a retry starts at its
    ``retryAt`` when LUCK is free, also late: its first attempt already ran. A pending run
    whose time passed more than ``missedAfter`` ago is missed instead: the user decides
    whether it still runs. At most one run starts at a time, the oldest first; the others
    start when it ends.

    Args:
        runs (iterable[ScheduledRun]): The scheduled runs.
        now (datetime): The current time.
        busy (bool): Whether another block is running.

    Returns:
        tuple[list[ScheduledRun], list[ScheduledRun]]: The run to start (one or none) and the
        missed runs.
    """
    missed = []
    due = []
    for run in sorted(runs, key=lambda run: (run.when, run.runId)):
        if run.state == pendingState and run.when <= now:
            if now - run.when > missedAfter:
                missed.append(run)
                continue
            if busy:
                run.state = waitingState
                continue
            due.append(run)
        elif run.state == waitingState and not busy:
            due.append(run)
        elif run.state == retryingState and run.retryAt <= now and not busy:
            due.append(run)
    return due[:1], missed


def failedRow(statuses, failedStatus: str):
    """
    Return the first row of `statuses` with the status `failedStatus`, or None.

    Args:
        statuses (list[str]): The status of each query of the run, in order.
        failedStatus (str): The status of a failed query, as the executor writes it.
    """
    return next((row for row, status in enumerate(statuses) if status == failedStatus), None)


def endAttempt(run, failed, now: datetime, stopped: bool = False) -> None:
    """
    Decide what follows the end of an attempt of `run`.

    When the user stopped it, it failed and is not tried again. Without a failed query the run
    is finished. Otherwise, while attempts are left, the next one is set for ``waitMinutes``
    later and runs the failed query and the ones after it; after the last one, it failed.

    Args:
        run (ScheduledRun): The run whose attempt ended.
        failed (int | None): The first failed row of its status table (``failedRow``), or
            None when every query ran.
        now (datetime): The current time.
        stopped (bool): Whether the user stopped or abandoned it.
    """
    run.retryAt = None
    if stopped:
        run.state, run.reason = failedState, 'stopped'
    elif failed is None:
        run.state, run.reason = finishedState, ''
    elif run.attempt < run.attempts:
        run.attempt += 1
        run.state, run.reason = retryingState, ''
        run.retryAt = now + timedelta(minutes=run.waitMinutes)
        run.retryRows = list(range(failed, run.queryCount))
    else:
        run.state, run.reason = failedState, 'query-failed'


def openRuns(runs, tabName=None) -> list:
    """
    Return the runs that will still start, of the tab `tabName` or of every tab.

    Args:
        runs (iterable[ScheduledRun]): The scheduled runs.
        tabName (str | None): Key of a tab in ``tabInfo``; None for every tab.
    """
    return [run for run in runs if run.isOpen and (tabName is None or run.tabName == tabName)]
