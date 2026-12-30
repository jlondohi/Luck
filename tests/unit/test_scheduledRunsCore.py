# SPDX-License-Identifier: GPL-3.0-or-later
"""Which scheduled runs are due at a time, and the policy that allows them, without Qt."""
from datetime import datetime, timedelta

import polars as pl

from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.core.scheduledRuns import ScheduledRun, dueRuns, endAttempt, failedRow, missedAfter, openRuns
from MyPackages.utils.schedule_methods import resolveScheduleEnabled, resolveScheduleMaxAttempts

noon = datetime(2026, 12, 19, 12, 0)


def run(runId, minutes, state='pending', tabName='tab'):
    return ScheduledRun(runId, noon + timedelta(minutes=minutes), tabName, 'q.sql', 'query', 'DSN', None, state)


def testARunWaitsForItsTime():
    runs = [run(1, 5)]

    assert dueRuns(runs, noon, busy=False) == ([], [])
    assert runs[0].state == 'pending'


def testARunStartsAtItsTime():
    runs = [run(1, 5)]

    assert dueRuns(runs, noon + timedelta(minutes=5), busy=False) == ([runs[0]], [])


def testOnlyTheOldestDueRunStartsAtATime():
    runs = [run(2, 1), run(1, 0)]

    start, _ = dueRuns(runs, noon + timedelta(minutes=1), busy=False)

    assert [item.runId for item in start] == [1]


def testADueRunWaitsWhileAnotherBlockRunsAndStartsWhenFree():
    runs = [run(1, 0)]

    assert dueRuns(runs, noon, busy=True) == ([], [])
    assert runs[0].state == 'waiting'
    #However long it waited, it is not missed
    assert dueRuns(runs, noon + timedelta(hours=1), busy=False) == ([runs[0]], [])


def testARunWhoseTimePassedLongAgoIsMissed():
    runs = [run(1, 0)]

    assert dueRuns(runs, noon + missedAfter + timedelta(seconds=1), busy=False) == ([], [runs[0]])
    assert dueRuns(runs, noon + missedAfter, busy=False) == ([runs[0]], [])


def testClosedRunsAreNotStarted():
    runs = [run(1, 0, 'cancelled'), run(2, 0, 'started'), run(3, 0, 'not-run')]

    assert dueRuns(runs, noon, busy=False) == ([], [])


def testOpenRunsOfATab():
    runs = [run(1, 0), run(2, 0, 'waiting', 'other'), run(3, 0, 'cancelled')]

    assert [item.runId for item in openRuns(runs)] == [1, 2]
    assert [item.runId for item in openRuns(runs, 'other')] == [2]


def testTheScheduledRunsAreAllowedByDefault(tmp_path):
    assert resolveScheduleEnabled({}, AdminPolicy(tmp_path / 'none.yaml')) == (True, [])
    assert resolveScheduleEnabled({'schedule-enabled': False}, AdminPolicy(tmp_path / 'none.yaml')) == (False, [])


def testTheAdministratorCanTurnThemOff(tmp_path):
    path = tmp_path / 'policy.yaml'
    path.write_text('locked:\n  schedule-enabled: false\n', encoding='utf-8')

    assert resolveScheduleEnabled({'schedule-enabled': True}, AdminPolicy(path)) == (False, [])


def testTheDistributedSettingsAllowThem(srcPath):
    import yaml
    from MyPackages.AppPaths import AppPaths
    settings = yaml.safe_load((AppPaths(srcPath).settingsDir / 'config_app.yaml').read_text(encoding='utf-8'))

    assert settings['schedule-enabled'] is True
    assert settings['schedule-max-attempts'] == 3


def testTheMostAttemptsAreThreeByDefault(tmp_path):
    policy = lambda: AdminPolicy(tmp_path / 'none.yaml')

    assert resolveScheduleMaxAttempts({}, policy()) == (3, [])
    assert resolveScheduleMaxAttempts({'schedule-max-attempts': 1}, policy()) == (1, [])
    attempts, warnings = resolveScheduleMaxAttempts({'schedule-max-attempts': 50}, policy())
    assert attempts != 50 and warnings


def testTheAdministratorCanLockTheMostAttempts(tmp_path):
    path = tmp_path / 'policy.yaml'
    path.write_text('locked:\n  schedule-max-attempts: 1\n', encoding='utf-8')

    assert resolveScheduleMaxAttempts({'schedule-max-attempts': 5}, AdminPolicy(path)) == (1, [])


def testTheFirstFailedRow():
    assert failedRow(['Executed', 'Failed', 'Waiting'], 'Failed') == 1
    assert failedRow(['Executed', 'Executed'], 'Failed') is None
    assert failedRow([], 'Failed') is None


def retryRun(attempts=3, wait=5, queries=4):
    item = run(1, 0, state='started')
    item.attempts, item.waitMinutes = attempts, wait
    item.tasks = pl.DataFrame({'query': [f'SELECT {i}' for i in range(queries)]})
    return item


def testAnAttemptWithoutFailureFinishesTheRun():
    item = retryRun()

    endAttempt(item, None, noon)

    assert item.state == 'finished' and item.retryAt is None


def testAFailedAttemptSetsARetryFromTheFailedQuery():
    item = retryRun(queries=4)

    endAttempt(item, 2, noon)

    assert item.state == 'retrying' and item.attempt == 2
    assert item.retryAt == noon + timedelta(minutes=5)
    assert item.retryRows == [2, 3]
    assert item.isOpen


def testTheLastFailedAttemptFailsTheRun():
    item = retryRun(attempts=2)
    item.attempt = 2

    endAttempt(item, 0, noon)

    assert item.state == 'failed' and item.reason == 'query-failed'


def testAStoppedAttemptIsNotRetried():
    item = retryRun()

    endAttempt(item, 0, noon, stopped=True)

    assert item.state == 'failed' and item.reason == 'stopped' and item.attempt == 1


def testAStoppedAttemptWithoutAFailedQueryIsNotFinished():
    item = retryRun()

    endAttempt(item, None, noon, stopped=True)

    assert item.state == 'failed' and item.reason == 'stopped'


def testARetryIsDueAtItsTimeWhenLuckIsFree():
    item = retryRun()
    endAttempt(item, 1, noon)

    assert dueRuns([item], noon + timedelta(minutes=4), busy=False) == ([], [])
    assert dueRuns([item], noon + timedelta(minutes=5), busy=True) == ([], [])
    assert item.state == 'retrying'
    assert dueRuns([item], noon + timedelta(minutes=30), busy=False) == ([item], [])
