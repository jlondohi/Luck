# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of AsyncExecute.applyParams: the text substitution of the parameters of a query.

The values are inserted as plain text, with no quoting or escaping: these tests pin that
behavior, which the wiki describes to the user.
"""
import pytest

from MyPackages.AsyncExecute import applyParams


def testEveryOccurrenceOfAParameterIsReplaced():
    assert applyParams('SELECT {n} + {n}', {'{n}': 5}) == 'SELECT 5 + 5'


def testParametersWithoutAValueAreLeftAsTheyAre():
    assert applyParams('SELECT {a}, {b}', {'{a}': '1'}) == 'SELECT 1, {b}'


@pytest.mark.parametrize('params', [{}, None])
def testNoParametersLeaveTheQueryUnchanged(params):
    assert applyParams('SELECT {a}', params) == 'SELECT {a}'


@pytest.mark.parametrize('value', ["x'; DROP TABLE t; --", '1; SELECT 2', 'a -- b', "it's", '"q"'])
def testValuesAreInsertedAsPlainTextWithoutQuoting(value):
    """A value with a separator, a comment or a quote reaches the driver as it is."""
    assert applyParams('SELECT {v} FROM t', {'{v}': value}) == f'SELECT {value} FROM t'


def testAValueThatLooksLikeAParameterIsNotReplacedAgain():
    """The substitution is a single pass over the query."""
    assert applyParams('SELECT {a}, {b}', {'{a}': '{b}', '{b}': '2'}) == 'SELECT {b}, 2'


def testValuesWithBracesAndBackslashesAreKept():
    value = 'C:\\data\\{x}'
    assert applyParams("SELECT '{path}'", {'{path}': value}) == f"SELECT '{value}'"


def testAParameterThatContainsAnotherOneIsReplacedWhole():
    assert applyParams('SELECT {ab}, {a}', {'{a}': '1', '{ab}': '2'}) == 'SELECT 2, 1'


def testNonTextValuesAreConvertedWithStr():
    assert applyParams('SELECT {n}, {f}', {'{n}': 7, '{f}': 1.5}) == 'SELECT 7, 1.5'
