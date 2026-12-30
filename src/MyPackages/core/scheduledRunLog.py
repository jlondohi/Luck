# SPDX-License-Identifier: GPL-3.0-or-later
"""
The log file of a scheduled run, without Qt: its name, its lines and how they are written.

Every scheduled run keeps its own log (``Luck Schedule-<time>-<run>.log``) from the moment it is
scheduled, so a run that never starts (cancelled, missed, without connection) also leaves one.
It follows the pattern of the log recorded from the window (``core.sqlText.formatLogEntry``): a
header, each attempt with its queries and a closing. Each attempt has one time, the one of its
start, and each query is written once, where it ran; the closing says how many did not run, or
writes them all when the run never started. ``utils.schedule_methods``
chooses the folder and calls these functions; the texts come from the interface (``text``,
the ``i18nNes`` of the window), so the log is written in the language of LUCK.

The lines are appended as the run goes (``appendLines`` opens, writes and closes the file each
time): a LUCK that closes or stops unexpectedly still leaves what had happened.
"""
from datetime import datetime
from pathlib import Path

from MyPackages.core.scheduledRuns import failedState, notRunState
from MyPackages.core.sqlText import formatLogFields

#Format of the times written in the log
logTimeFormat = '%Y-%m-%d %H:%M:%S'
#Columns of the status table read for a query that the executor did not report
resultColumns = ('status', 'time', 'error')


def logFileName(runId: int, now: datetime) -> str:
    """
    Return the name of the log of the run `runId`, scheduled at `now`.

    Args:
        runId (int): The number of the run.
        now (datetime): When it was scheduled.
    """
    return f'Luck Schedule-{now:%Y-%m-%d %H-%M-%S}-{runId}.log'


def freeLogPath(folder, runId: int, now: datetime) -> Path:
    """
    Return a path for a new log in `folder`: a name already used (another LUCK scheduled a run
    with the same number in the same second) gets a counter, so two runs never share a file.

    Args:
        folder (str | Path): The folder of the log.
        runId (int): The number of the run.
        now (datetime): When it was scheduled.
    """
    path = Path(folder) / logFileName(runId, now)
    count = 1
    while path.exists():
        count += 1
        path = path.with_name(f'{Path(logFileName(runId, now)).stem} ({count}).log')
    return path


def indented(text: str, prefix: str = '    ') -> list[str]:
    """Return the lines of `text`, each one after `prefix` (a query or an error of several lines)."""
    return [prefix + line for line in str(text).strip().splitlines()]


def banner(*lines: str) -> list[str]:
    """Return `lines` between two rows of ``=``, as the titles of the recorded log."""
    border = '=' * max(len(line) for line in lines)
    return [border, *lines, border]


def field(label: str, value='') -> str:
    """Return a field as the recorded log writes it: its label in capitals and its value."""
    return f'[{label.upper()}]: {value}'


def headerLines(text, run, user: str, fullName: str) -> list[str]:
    """
    Return the header of the log: the run, the user, the data source, its tab, what runs and
    when. The retries are named only when there are some. No password is written: the data source
    is its name.

    Args:
        text (callable): The texts of the interface (``i18nNes``).
        run (ScheduledRun): The run.
        user (str): The user of the system.
        fullName (str | None): The full name of the user (None when the system gives none).
    """
    log = lambda *keys: text('schedule', 'log', *keys)
    lines = banner(log('title').format(run.runId))
    lines += [field(text('log-messages', 'user'), f"({user}) {fullName or ''}".rstrip()),
              field('DSN', run.dsn),
              field(log('tab'), run.tabTitle),
              field(log('scope'), text('schedule', 'scopes', run.scope)),
              field(log('scheduled'), f'{run.when:%Y-%m-%d %H:%M}')]
    if run.attempts > 1:
        value = log('every-minute' if run.waitMinutes == 1 else 'every-minutes')
        lines.append(field(log('retries'), value.format(run.attempts - 1, run.waitMinutes)))
    return lines


def attemptLine(text, run, now: datetime) -> list[str]:
    """
    Return the line that starts an attempt, the only one with its time. With a single attempt it
    is only the start; with several, it says which one it is.

    Args:
        text (callable): The texts of the interface.
        run (ScheduledRun): The run, with its ``attempt`` set.
        now (datetime): When the attempt starts.
    """
    label = (text('schedule', 'log', 'start') if run.attempts == 1 else
             text('schedule', 'log', 'attempt').format(run.attempt, run.attempts))
    return ['', field(label, f'{now:{logTimeFormat}}')]


def entryLines(text, query: str, status: str, error: str, time: str) -> list[str]:
    """
    Return the entry of a query that ran, with the fields of the recorded log (``formatLogFields``).

    Args:
        text (callable): The texts of the interface.
        query (str): The query, with the values of its parameters.
        status (str): Its translated status.
        error (str): Its error, written when it failed.
        time (str): How long it took.
    """
    header = lambda key: text('execution', 'header', key)
    labels = {'query': header('query'), 'status': header('status'), 'error': header('error'),
              'time': text('execution', 'msgs', 'msgT')}
    return formatLogFields(labels, query, status, error, time, text('execution', 'status', 'failed')).split('\n')


def noticeLines(text, key: str) -> list[str]:
    """Return the state of an attempt, or of a query, whose result is not known: ``schedule.log`` `key`."""
    return ['  ' + field(text('execution', 'header', 'status'), text('schedule', 'log', key))]


def queryLines(text, run, row: int) -> list[str]:
    """
    Return the query of `row` of a run that never started, with its parameters.

    Args:
        text (callable): The texts of the interface.
        run (ScheduledRun): The run.
        row (int): The row of its status table.
    """
    task = run.tasks.row(row, named=True)
    lines = [field(text('execution', 'header', 'query')), *indented(task['query'])]
    params = str(task.get('params') or '').strip()
    if params and params != '{}':
        lines += ['  ' + field(text('execution', 'header', 'params')), *indented(params)]
    return lines


def closingLines(text, run, now: datetime, reasonKey: str = '') -> list[str]:
    """
    Return the end of the log: the queries that did not run and how the run ended. When an attempt
    started, they are only counted: they are the ones after the last query written. When none did,
    their text is written, and the time, because no other line has them.

    Args:
        text (callable): The texts of the interface.
        run (ScheduledRun): The run, with its final state.
        now (datetime): When it ended.
        reasonKey (str): How it ended (a key of ``schedule.log.ends``), when its state does not
            tell it: cancelled by the user or with its tab, missed, abandoned, LUCK closed.
    """
    started = run.startedAt is not None
    notRun = [row for row in range(run.queryCount) if row not in run.loggedRows]
    lines = []
    if started and notRun:
        count = text('schedule', 'log', 'count').format(len(notRun), run.queryCount)
        lines = ['', field(text('schedule', 'log', 'not-reached'), count)]
    elif not started:
        for row in notRun:
            lines += ['', *queryLines(text, run, row)]
    end = text('schedule', 'log', 'ends', reasonKey or endKey(run))
    return lines + (banner(end) if started else banner(end, f'{now:{logTimeFormat}}'))


def endKey(run) -> str:
    """Return the key of ``schedule.log.ends`` of the final state of `run`."""
    if run.state == failedState and run.reason == 'query-failed':
        return 'failed' if run.attempts == 1 else 'failed-every-attempt'
    if run.state == notRunState:
        return 'not-run' if run.startedAt is None else 'not-retried'
    return 'stopped' if run.state == failedState else run.state


def appendLines(path, lines: list[str]) -> None:
    """
    Append `lines` to the log at `path`, creating it when needed.

    Args:
        path (str | Path): The log.
        lines (list[str]): The lines, without their line ends.

    Raises:
        OSError: When the file cannot be written.
    """
    with open(path, 'a', encoding='utf-8') as file:
        file.write('\n'.join(lines) + '\n')
