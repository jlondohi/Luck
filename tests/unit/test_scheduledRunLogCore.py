# SPDX-License-Identifier: GPL-3.0-or-later
"""The log of a scheduled run, without Qt: its name, its lines and how they are written.

The texts are the real English texts of LUCK, read from its i18n file.
"""
from datetime import datetime
from pathlib import Path

import polars as pl
import yaml

from MyPackages.core.scheduledRunLog import (appendLines, attemptLine, closingLines, entryLines,
    freeLogPath, headerLines, logFileName)
from MyPackages.core.scheduledRuns import ScheduledRun
from MyPackages.core.sqlText import formatLogEntry

i18nFile = Path(__file__).resolve().parents[2] / 'src' / 'resources' / 'i18n' / 'en-US.yaml'
texts = yaml.safe_load(i18nFile.read_text(encoding='utf-8'))
noon = datetime(2026, 12, 21, 12, 0, 5)


def text(*keys):
    value = texts
    for key in keys:
        value = value[key]
    return value


def makeRun(**changes):
    tasks = pl.DataFrame({'query': ['SELECT 1 AS a', 'SELECT *\nFROM sales\nWHERE day = :day'],
                          'params': ['{}', 'day: 2026-12-21']})
    values = dict(runId=4, when=datetime(2026, 12, 21, 18, 30), tabName='tab1', tabTitle='Sales',
                  scope='script', dsn='DSN_SALES', tasks=tasks, attempts=3, waitMinutes=5)
    values.update(changes)
    return ScheduledRun(**values)


def testTheNameHasTheTimeAndTheNumberOfTheRun():
    assert logFileName(4, noon) == 'Luck Schedule-2026-12-21 12-00-05-4.log'


def testANameAlreadyUsedGetsACounter(tmp_path):
    first = freeLogPath(tmp_path, 4, noon)
    first.write_text('another LUCK', encoding='utf-8')

    second = freeLogPath(tmp_path, 4, noon)

    assert first.parent == second.parent == tmp_path
    assert second.name == 'Luck Schedule-2026-12-21 12-00-05-4 (2).log'


def testTheHeaderHasOneFieldForEachPart():
    assert headerLines(text, makeRun(), 'jdoe', 'Jane Doe') == [
        '====================', 'LUCK scheduled run 4', '====================',
        '[USER]: (jdoe) Jane Doe', '[DSN]: DSN_SALES', '[TAB]: Sales', '[RUNS]: Whole script',
        '[SCHEDULED FOR]: 2026-12-21 18:30', '[RETRIES]: up to 2, every 5 minutes']


def testTheHeaderNamesTheRetriesOnlyWhenThereAreSome():
    single = headerLines(text, makeRun(attempts=1), 'jdoe', None)

    assert not any('RETRIES' in line for line in single)
    #Without a full name from the system, only the user; the data source is only its name
    assert '[USER]: (jdoe)' in single and 'PWD' not in ' '.join(single)
    assert '[RETRIES]: up to 1, every minute' in headerLines(text, makeRun(attempts=2, waitMinutes=1), 'jdoe', None)


def testAnAttemptSaysWhichOneOnlyWhenThereAreSeveral():
    assert attemptLine(text, makeRun(attempts=1), noon) == ['', '[START]: 2026-12-21 12:00:05']
    assert attemptLine(text, makeRun(attempt=2), noon) == ['', '[ATTEMPT 2 OF 3]: 2026-12-21 12:00:05']


def testAQueryHasTheFieldsOfTheRecordedLog():
    """The entry is the one of the recorded log, without the time and the kind."""
    header, msgs = texts['execution']['header'], texts['execution']['msgs']
    labels = {'query': header['query'], 'type': texts['tab-eco']['history']['type'], 'status': header['status'],
              'error': header['error'], 'time': msgs['msgT']}
    failed = texts['execution']['status']['failed']
    for status, error in (('Executed', ''), (failed, 'Table not found\nline 2')):
        recorded = formatLogEntry(labels, '2026-12-21 12:00:05', 'SELECT *\nFROM sales', msgs['msgI'], status, error,
                                  '2 Sec', failed).strip().split('\n')
        shared = [line for line in recorded[1:] if not line.startswith(f"  [{labels['type'].upper()}]")]

        assert len(shared) == len(recorded) - 2
        assert entryLines(text, 'SELECT *\nFROM sales', status, error, '2 Sec') == shared


def testARunThatNeverStartedWritesItsQueriesAndTheTime():
    lines = closingLines(text, makeRun(state='cancelled'), noon, 'by-user')

    assert lines == ['', '[QUERY]: ', '    SELECT 1 AS a',
                     '', '[QUERY]: ', '    SELECT *', '    FROM sales', '    WHERE day = :day',
                     '  [PARAMETERS]: ', '    day: 2026-12-21',
                     '=========================', 'Run cancelled by the user', '2026-12-21 12:00:05',
                     '=========================']


def testARunThatStartedEndsWithoutAnotherTime():
    ended = closingLines(text, makeRun(state='finished', startedAt=noon, loggedRows={0, 1}), noon)
    failed = closingLines(text, makeRun(state='failed', reason='query-failed', startedAt=noon, loggedRows={0}), noon)

    assert ended == ['============', 'Run finished', '============']
    #The queries that were never reached are only counted
    assert failed[:2] == ['', '[QUERIES NOT RUN]: 1 of 2'] and len(failed) == 5
    assert failed[-2] == 'Run failed in every attempt' and not any('12:00:05' in line for line in failed)


def testManyQueriesNotRunTakeOneLine():
    tasks = pl.DataFrame({'query': [f'SELECT {n}' for n in range(22)], 'params': ['{}'] * 22})
    run = makeRun(tasks=tasks, state='failed', reason='query-failed', startedAt=noon, loggedRows={0, 1})

    assert closingLines(text, run, noon)[:2] == ['', '[QUERIES NOT RUN]: 20 of 22']
    #A run that never started writes them: nothing else says what it would run
    assert '\n'.join(closingLines(text, makeRun(tasks=tasks, state='cancelled'), noon, 'by-user')).count('[QUERY]') == 22


def testEveryEndHasItsText():
    ends = [(dict(state='failed', reason='query-failed', attempts=1), '', 'Run failed'),
            (dict(state='failed', reason='stopped'), '', 'Run stopped by the user'),
            (dict(state='failed', reason='stopped'), 'abandoned', 'Run abandoned by the user'),
            (dict(state='not-run', reason='no-connection'), '', 'Run failed: there was no connection for the last attempt')]
    for values, reasonKey, end in ends:
        run = makeRun(startedAt=noon, loggedRows={0, 1}, **values)
        assert closingLines(text, run, noon, reasonKey)[1] == end
    notStarted = closingLines(text, makeRun(state='not-run', reason='no-connection'), noon)
    assert 'Run not started: there was no connection' in notStarted


def testTheLinesAreAppended(tmp_path):
    path = tmp_path / 'run.log'

    appendLines(path, ['one', 'two'])
    appendLines(path, ['three'])

    assert path.read_text(encoding='utf-8').splitlines() == ['one', 'two', 'three']
