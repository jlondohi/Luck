"""Tests for window_methods.buildTabTooltip and its update by reportData (LUCK-144).

The tooltip of a tab says whether its result is partial (cut at the fetch limit) or
full. The window is a fake whose translations return the requested key.
"""
from unittest.mock import MagicMock

import polars as pl

from MyPackages.utils import execute_methods, window_methods
from helpers.fakes import makeFakeMain


def tabData(rType, fetched, origin='C:/scripts/sales.sql'):
    return {'origin': origin, 'saved': True, 'rType': rType, 'fetched': fetched}


def tooltipLines(data):
    return window_methods.buildTabTooltip(makeFakeMain(), data).split('\n')


def testAPartialResultIsShown():
    assert tooltipLines(tabData('result', True))[-1] == 'tab-tooltips.fetched'


def testAFullResultIsShown():
    assert tooltipLines(tabData('result', False))[-1] == 'tab-tooltips.no-fetched'


def testTheResultLineHasNoUntranslatedLabel():
    assert not any('Resultado' in line for line in tooltipLines(tabData('result', True)))


def testAStatusTableOrAnEmptyTabHasNoResultLine():
    for rType in ('status', 'base'):
        lines = tooltipLines(tabData(rType, False))
        assert not any('fetched' in line for line in lines)
        assert lines[0] == 'tab-tooltips.name: sales.sql'


def testATabWithoutFileOnlyShowsItsResult():
    assert tooltipLines(tabData('result', False, origin='')) == ['tab-tooltips.no-fetched']


def testTheTooltipsAreUpdatedWhenAResultArrives():
    #Before, they were only rebuilt on new tabs, saves and edits: a query never
    ##showed its result line
    tab = tabData('base', True)
    tab['result'] = MagicMock(name='result')
    window = makeFakeMain(tabInfo={'Script 1': tab},
                          updateTabTooltips=MagicMock(name='updateTabTooltips'),
                          sender=lambda: None)

    execute_methods.reportData(window, pl.DataFrame({'n': [1]}), 'Script 1', 'result')

    assert tab['rType'] == 'result'
    window.updateTabTooltips.assert_called_once()
