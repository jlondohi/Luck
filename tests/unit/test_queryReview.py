# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of MyPackages.core.queryReview: deterministic rules that point out common mistakes
in a query before it runs, and of the review in the window (``confirmQueryReview``) with
its settings. No AI, nothing is sent."""
from unittest.mock import MagicMock

import pytest
from PyQt6.QtWidgets import QMessageBox

from MyPackages.AdminPolicy import AdminPolicy
from MyPackages.QueryReviewOptions import resolveQueryReview
from MyPackages.core.queryReview import changesData, ReviewFinding, defaultReviewRules, reviewRules, reviewStatements
from MyPackages.utils import execute_methods
from helpers.fakes import fakeI18n


def rulesOf(statement, rules=reviewRules):
    return [finding.rule for finding in reviewStatements([statement], rules)]


@pytest.mark.parametrize('statement, expected', [
    ('SELECT * FROM t', ['select-star']),
    ('select distinct * from t', ['select-star']),
    ('SELECT id, * FROM t', ['select-star']),
    ('SELECT a.* FROM t a', []),
    ('SELECT count(*) FROM t', []),
    ("SELECT '*' AS star FROM t", []),
    ('SELECT x FROM (SELECT * FROM t) s', ['select-star']),
    ('UPDATE t SET a = 1', ['dml-without-where']),
    ('delete from t', ['dml-without-where']),
    ('DELETE FROM t WHERE id = 1', []),
    ('UPDATE t SET a = (SELECT max(b) FROM u WHERE u.id = 1)', ['dml-without-where']),
    ("UPDATE t SET note = 'where' ", ['dml-without-where']),
    ('SELECT 1 FROM a JOIN b', ['join-without-condition']),
    ('SELECT 1 FROM a JOIN b ON a.id = b.id', []),
    ('SELECT 1 FROM a LEFT JOIN b USING (id)', []),
    ('SELECT 1 FROM a JOIN b ON a.id = b.id JOIN c WHERE c.x = 1', ['join-without-condition']),
    ('SELECT 1 FROM a CROSS JOIN b', []),
    ('SELECT 1 FROM a NATURAL JOIN b', []),
    ('SELECT 1 FROM a JOIN (SELECT id FROM b) s ON s.id = a.id', []),
    ('DROP TABLE t', ['drop-or-truncate']),
    ('truncate table t', ['drop-or-truncate']),
    ('SELECT 1 AS drop_count', []),
    ('INSERT INTO t SELECT a FROM u', []),
])
def testEachRuleFindsItsMistake(statement, expected):
    assert rulesOf(statement) == expected


def testTheFindingsNameTheirStatementAndRisk():
    findings = reviewStatements(['SELECT 1', 'DELETE FROM t', 'SELECT * FROM a JOIN b'])

    assert findings == [ReviewFinding('dml-without-where', 2, True), ReviewFinding('select-star', 3, False),
                        ReviewFinding('join-without-condition', 3, False)]


def testOnlyTheChosenRulesAreChecked():
    assert rulesOf('SELECT * FROM a JOIN b', ['join-without-condition']) == ['join-without-condition']
    assert rulesOf('DROP TABLE t', []) == []
    #SELECT * is only checked when chosen
    assert 'select-star' not in defaultReviewRules
    assert rulesOf('SELECT * FROM t', defaultReviewRules) == []


def testAnUnclosedQuoteDoesNotFail():
    assert rulesOf("SELECT 'open FROM t WHERE") == []


# --- Settings -----------------------------------------------------------------------------

def testTheSettingsHaveTheirDefaults(tmp_path):
    policy = AdminPolicy(tmp_path / 'none.yaml')

    assert resolveQueryReview({}, policy) == (list(defaultReviewRules), True, [])


def testTheAdministratorCanLockTheReview(tmp_path):
    path = tmp_path / 'policy.yaml'
    path.write_text('locked:\n  query-review-rules: [drop-or-truncate]\n  query-review-confirm: true\n', encoding='utf-8')
    user = {'query-review-rules': [], 'query-review-confirm': False}

    assert resolveQueryReview(user, AdminPolicy(path)) == (['drop-or-truncate'], True, [])


def testAnUnknownRuleIsIgnoredWithAWarning(tmp_path):
    rules, confirm, problems = resolveQueryReview(
        {'query-review-rules': ['no-such-rule']}, AdminPolicy(tmp_path / 'none.yaml'))

    assert rules == list(defaultReviewRules) and len(problems) == 1


def testTheDistributedSettingsHoldTheDefaults(srcPath):
    import yaml
    from MyPackages.AppPaths import AppPaths
    settings = yaml.safe_load((AppPaths(srcPath).settingsDir / 'config_app.yaml').read_text(encoding='utf-8'))

    assert settings['query-review-rules'] == list(defaultReviewRules)
    assert settings['query-review-confirm'] is True


# --- Review in the window -----------------------------------------------------------------

@pytest.fixture
def window(monkeypatch):
    box = MagicMock(name='QMessageBox')
    box.Icon, box.StandardButton = QMessageBox.Icon, QMessageBox.StandardButton
    monkeypatch.setattr(execute_methods, 'QMessageBox', box)
    fake = MagicMock(name='MainWindow')
    fake.i18nNes = fakeI18n
    fake.queryReviewRules = list(defaultReviewRules)
    fake.queryReviewConfirm = True
    return fake, box


def testWithoutFindingsNothingIsAsked(window):
    fake, box = window

    assert execute_methods.confirmQueryReview(fake, ['SELECT * FROM t', 'DELETE FROM t WHERE id = 1']) is True
    box.assert_not_called()


@pytest.mark.parametrize('answer, expected', [(QMessageBox.StandardButton.Yes, True),
                                              (QMessageBox.StandardButton.No, False)])
def testAFindingAsksBeforeRunning(window, answer, expected):
    fake, box = window
    box.return_value.exec.return_value = answer

    assert execute_methods.confirmQueryReview(fake, ['SELECT 1', 'DELETE FROM t']) is expected

    box.return_value.setIcon.assert_called_once_with(QMessageBox.Icon.Warning)
    [text] = box.return_value.setText.call_args.args
    assert fakeI18n('execution', 'review', 'finding') in text
    box.return_value.setDefaultButton.assert_called_once_with(QMessageBox.StandardButton.No)


def testWithoutConfirmationTheFindingsAreOnlyLogged(window, caplog):
    fake, box = window
    fake.queryReviewConfirm = False

    with caplog.at_level('INFO'):
        assert execute_methods.confirmQueryReview(fake, ['DROP TABLE t']) is True

    box.assert_not_called()
    assert 'drop-or-truncate in statement 1' in caplog.text


def testRunQueriesStopsWhenTheUserDoesNotConfirm(window):
    fake, box = window
    box.return_value.exec.return_value = QMessageBox.StandardButton.No
    fake.cursorIsWorking = False
    fake.verifyConn.return_value = True

    assert execute_methods.runQueries(fake, 'UPDATE t SET a = 1') is None

    fake.verifyFilterParams.assert_not_called()
    fake.asyncExecute.prepareTask.assert_not_called()


# --- Data sources where the changes are confirmed --------------------------------------------

@pytest.mark.parametrize('statement, expected', [
    ('SELECT * FROM t', False), ('(SELECT 1) UNION (SELECT 2)', False), ("SELECT 'drop' FROM t", False),
    ('SHOW TABLES', False), ('REFRESH t', False), ('COMPUTE STATS t', False), ('EXPLAIN DELETE FROM t', False),
    ('WITH a AS (SELECT 1) SELECT * FROM a', False), ('-- only a comment', False),
    ('INSERT INTO t SELECT 1', True), ('/* note */ UPDATE t SET a = 1 WHERE b = 2', True), ('CREATE TABLE t (a INT)', True),
    ('ALTER TABLE t ADD c INT', True), ('CALL clean()', True), ('{ACTION} TABLE t', True),
    ('SELECT a INTO t2 FROM t', True), ('WITH a AS (SELECT 1) INSERT INTO t SELECT * FROM a', True),
    ('WITH gone AS (DELETE FROM t RETURNING *) SELECT * FROM gone', True), ('EXPLAIN ANALYZE DELETE FROM t', True)])
def testAStatementThatMayChangeDataIsKnown(statement, expected):
    assert changesData(statement) is expected


@pytest.fixture
def confirmed(window):
    """The window on a DSN whose changes are confirmed, without the review of the user."""
    fake, box = window
    fake.queryReviewRules, fake.queryReviewConfirm = [], False
    fake.dsn, fake.current_tabName, fake.tabInfo = 'DW_Pro', 'tab', {'tab': {'dsn': 'DW_Pro'}}
    fake.appContext.inheritedSettings = {'data-sources': {'dw_pro': {'name': 'Warehouse', 'confirm-changes': True}}}
    fake.i18nNes = lambda *keys: 'CONFIRM {}: {}' if keys[-1] == 'confirm-changes' else '.'.join(keys)
    return fake, box


@pytest.mark.parametrize('answer, expected', [(QMessageBox.StandardButton.Yes, True),
                                              (QMessageBox.StandardButton.No, False)])
def testAChangeIsAlwaysAskedWhereItIsConfirmed(confirmed, answer, expected):
    fake, box = confirmed
    box.return_value.exec.return_value = answer
    assert execute_methods.confirmQueryReview(fake, ['SELECT 1', 'INSERT INTO t SELECT 1', 'DROP TABLE t']) is expected
    box.return_value.setText.assert_called_once_with('CONFIRM Warehouse (DW_Pro): 2, 3')
    box.return_value.setDefaultButton.assert_called_once_with(QMessageBox.StandardButton.No)


def testReadingThereOrChangingElsewhereIsNotAsked(confirmed):
    fake, box = confirmed
    assert execute_methods.confirmQueryReview(fake, ['SELECT 1']) is True
    fake.tabInfo['tab']['dsn'] = fake.dsn = 'DW_Test'
    assert execute_methods.confirmQueryReview(fake, ['DROP TABLE t']) is True
    box.assert_not_called()


def testTheFindingsAndTheConfirmationShareOneQuestion(confirmed):
    fake, box = confirmed
    fake.queryReviewRules, fake.queryReviewConfirm = list(defaultReviewRules), True
    execute_methods.confirmQueryReview(fake, ['DELETE FROM t'])
    [text] = box.return_value.setText.call_args.args
    assert text.startswith('CONFIRM') and 'execution.review.text' in text
    assert box.return_value.exec.call_count == 1
