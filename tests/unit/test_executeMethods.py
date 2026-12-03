"""Unit tests for the SQL preparation functions of MyPackages.utils.execute_methods.

These functions are bound to MainWindow at runtime and receive it as ``self``;
here they are called with a fake object instead.
"""
from unittest.mock import MagicMock

import pytest

from MyPackages.utils import execute_methods
from helpers.fakes import makeFakeMain

reParameters = r'\{([^\n{}]*)\}'  # Same pattern as MainWindow.re_parameters


def cleanQ(sql: str) -> str:
    return execute_methods.cleanQ(makeFakeMain(), sql)


# --- cleanQ: current behavior that must be preserved ----------------------------------

def testCleanQRemovesLineComments():
    assert cleanQ('SELECT a -- comment\nFROM t') == 'SELECT a FROM t'


def testCleanQRemovesBlockComments():
    assert cleanQ('SELECT /* multi\nline */ a FROM t') == 'SELECT a FROM t'


def testCleanQCollapsesWhitespace():
    assert cleanQ('SELECT  a,\n\tb\n  FROM t') == 'SELECT a, b FROM t'


# --- cleanQ: known defects (LUCK-028) ---------------------------------------------------

@pytest.mark.xfail(reason='LUCK-028: whitespace inside quoted strings is collapsed.')
def testCleanQPreservesWhitespaceInsideQuotes():
    assert cleanQ("SELECT 'a  b' AS x") == "SELECT 'a  b' AS x"


@pytest.mark.xfail(reason="LUCK-028: '--' inside quoted strings is treated as a comment.")
def testCleanQPreservesDoubleDashInsideQuotes():
    assert cleanQ("SELECT '--not a comment' AS x") == "SELECT '--not a comment' AS x"


# --- verifyFilterParams -----------------------------------------------------------------

def makeParamsSelf(params: dict):
    return makeFakeMain(tabWidget=object(), current_paramsEtl=params, re_parameters=reParameters)


def testVerifyFilterParamsKeepsOnlyParametersUsedByTheQuery():
    fake = makeParamsSelf({'{year}': '2026', '{month}': '12', '{unused}': 'x'})

    state, params = execute_methods.verifyFilterParams(fake, 'SELECT * FROM t WHERE y={year} AND m={month}')

    assert state is True
    assert params == {'{year}': '2026', '{month}': '12'}


def testVerifyFilterParamsReportsEmptyParameters(monkeypatch):
    messageBox = MagicMock(name='QMessageBox')
    monkeypatch.setattr(execute_methods, 'QMessageBox', messageBox)
    fake = makeParamsSelf({'{year}': ''})

    state, missing = execute_methods.verifyFilterParams(fake, 'SELECT {year}')

    assert state is False
    assert missing == ['{year}']
    messageBox.return_value.exec.assert_called_once()


def testVerifyFilterParamsWithoutTabsReturnsNone():
    fake = makeFakeMain(tabWidget=None)

    assert execute_methods.verifyFilterParams(fake, 'SELECT 1') is None
