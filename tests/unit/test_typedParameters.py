# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests of MyPackages.core.typedParameters and of applyParams with typed parameters
(``{name:type}`` and ``{name:type=default}``), shared by the window and the silent mode.
No Qt and no ODBC driver."""
from datetime import date

import pytest

from MyPackages.core.sqlText import applyParams
from MyPackages.core.typedParameters import (ParameterSpec, ParameterValueError, escapesBackslash, hasDefault, needsQuoteRule,
                                             invalidParameters, parameterName, parameterSpec,
                                             renderValue)

day = date(2026, 12, 14)


# --- Syntax -------------------------------------------------------------------------------

@pytest.mark.parametrize('placeholder, spec', [
    ('{region:str}', ParameterSpec('region', 'str', None)),
    ('{ids:numlist}', ParameterSpec('ids', 'numlist', None)),
    ('{d:date=today-1}', ParameterSpec('d', 'date', 'today-1')),
    ('{ d : DATE = 2026-01-31 }', ParameterSpec('d', 'date', '2026-01-31')),
    ('{n:num=}', ParameterSpec('n', 'num', '')),
    ('{codes:list=a, b}', ParameterSpec('codes', 'list', 'a, b')),
])
def testATypedParameterGivesItsNameTypeAndDefault(placeholder, spec):
    assert parameterSpec(placeholder) == spec


@pytest.mark.parametrize('placeholder', ['{year}', '{12:30}', '{a:other}', '{"a":1}', '{a:str:x}',
                                         '{1a:str}', '{a b:str}', '{:str}', '{date}'])
def testOtherPlaceholdersAreOrdinaryParameters(placeholder):
    assert parameterSpec(placeholder) is None


@pytest.mark.parametrize('placeholder, value', [
    ('{12:30}', 'x'), ('{a:other}', "it's"), ('{"a":1}', '5'), ('{year}', 2026),
])
def testOrdinaryParametersAreWrittenAsTyped(placeholder, value):
    """Scripts written before typed parameters, with a colon between braces, are not changed."""
    assert renderValue(placeholder, value) == str(value)


def testTheNameOfAParameter():
    assert parameterName('{region:str=North}') == 'region'
    assert parameterName('{12:30}') == '12:30'
    assert hasDefault('{d:date=today}') and not hasDefault('{d:date}') and not hasDefault('{d}')


# --- Values -------------------------------------------------------------------------------

@pytest.mark.parametrize('placeholder, value, expected', [
    ('{r:str}', 'North', "'North'"),
    ('{r:str}', "O'Brien", "'O''Brien'"),
    ('{r:str}', "  keeps spaces ", "'  keeps spaces '"),
    ('{n:num}', ' 42 ', '42'),
    ('{n:num}', '-3.5e2', '-3.5e2'),
    ('{c:list}', "a, b ,c'd", "'a', 'b', 'c''d'"),
    ('{c:list}', 'a\nb\n\n', "'a', 'b'"),
    ('{i:numlist}', '1,2, 3', '1, 2, 3'),
    ('{d:date}', '2026-02-28', "'2026-02-28'"),
    ('{d:date}', 'today', "'2026-12-14'"),
    ('{d:date}', 'today-14', "'2026-11-30'"),
    ('{d:date}', 'TODAY + 18', "'2027-01-01'"),
])
def testTheValueIsWrittenAsItsTypeSays(placeholder, value, expected):
    assert renderValue(placeholder, value, day) == expected


@pytest.mark.parametrize('placeholder, value, expected', [
    ('{d:date=today-1}', '', "'2026-12-13'"),
    ('{d:date=today-1}', '2026-01-01', "'2026-01-01'"),
    ('{r:str=North}', '  ', "'North'"),
    ('{n:num=10}', None, '10'),
    ('{r:str=}', '', "''"),
])
def testAnEmptyValueTakesTheDefault(placeholder, value, expected):
    assert renderValue(placeholder, value, day) == expected


@pytest.mark.parametrize('placeholder, value', [
    ('{r:str}', ''), ('{n:num}', 'ten'), ('{n:num}', '1 000'), ('{i:numlist}', '1, two'),
    ('{c:list}', ' , \n'), ('{d:date}', '2026-02-30'), ('{d:date}', '14/12/2026'),
    ('{d:date}', 'yesterday'), ('{d:date=tomorrow}', ''),
])
def testAValueThatDoesNotFitItsTypeIsAnError(placeholder, value):
    with pytest.raises(ParameterValueError, match='^' + placeholder.replace('{', r'\{').replace('}', r'\}')):
        renderValue(placeholder, value, day)


def testInvalidParametersListsTheirMessages():
    problems = invalidParameters({'{n:num}': 'x', '{r:str}': 'ok', '{y}': '', '{d:date}': 'today'})

    assert problems == ["{n:num}: 'x' is not a number"]


# --- applyParams --------------------------------------------------------------------------

def testApplyParamsWritesTypedAndOrdinaryParameters():
    query = ('SELECT * FROM {table} WHERE region = {r:str} AND id IN ({ids:numlist}) '
             'AND day >= {d:date=today-7} AND hour = {12:30}')
    params = {'{table}': 'sales', '{r:str}': "O'Brien", '{ids:numlist}': '1,2',
              '{d:date=today-7}': '', '{12:30}': 'h'}

    assert applyParams(query, params, today=day) == (
        "SELECT * FROM sales WHERE region = 'O''Brien' AND id IN (1, 2) "
        "AND day >= '2026-12-07' AND hour = h")


def testApplyParamsReportsAnInvalidTypedValue():
    with pytest.raises(ParameterValueError):
        applyParams('SELECT {n:num}', {'{n:num}': 'x'})


@pytest.mark.parametrize('value', ['today-999999', 'today+99999999999', 'today+' + '9' * 5000])
def testADateOutOfRangeIsReportedAsAnInvalidValue(value):
    [message] = invalidParameters({'{d:date}': value}, day)

    assert message.startswith('{d:date}: ') and 'out of range' in message


# --- Backslashes ---------------------------------------------------------------------------

@pytest.mark.parametrize('name, rule', [
    ('Impala', True), ('Apache Hive', True), ('Spark SQL', True), ('MySQL', True), ('MariaDB', True),
    ('PostgreSQL', False), ('Microsoft SQL Server', False), ('Oracle', False), ('SQLite', False),
    ('DB2/NT', False), ('ACCESS', False), ('EXCEL', False), ('Another engine', None), ('', None),
])
def testHowEachEngineReadsABackslash(name, rule):
    assert escapesBackslash(name) is rule


@pytest.mark.parametrize('rule, written', [(True, "'x\\\\\\' OR 1=1 --'"), (False, "'x\\'' OR 1=1 --'")])
def testAValueCannotCloseItsQuotes(rule, written):
    """In Impala, \\' is an escaped quote: the rest of the value was read as SQL."""
    assert renderValue('{s:str}', "x\\' OR 1=1 --", backslash=rule) == written


@pytest.mark.parametrize('params, needed', [
    ({'{s:str}': "O'Brien"}, True), ({'{s:list}': 'a\\b'}, True), ({"{s:str=it's}": ''}, True),
    ({'{s:str}': 'plain'}, False), ({'{s}': "'a'"}, False), ({'{n:num}': '1'}, False), ({}, False),
])
def testTheConnectionIsAskedOnlyForTypedTextsThatNeedIt(params, needed):
    assert needsQuoteRule(params) is needed


def testTheItemsOfAListFollowTheSameRule():
    assert renderValue('{s:list}', 'a\\, b', backslash=True) == "'a\\\\', 'b'"


@pytest.mark.parametrize('kind', ['str', 'list'])
def testABackslashIsRefusedWhenTheEngineIsNotKnown(kind):
    with pytest.raises(ParameterValueError, match='has a backslash'):
        renderValue(f'{{s:{kind}}}', 'C:\\temp\\', backslash=None)
    assert renderValue(f'{{s:{kind}}}', 'plain', backslash=None) == "'plain'"
    #Before the connection only the type is checked
    assert invalidParameters({f'{{s:{kind}}}': 'C:\\temp\\'}) == []


def testAnOrdinaryParameterKeepsItsBackslashes():
    assert renderValue('{s}', "'C:\\temp'", backslash=None) == "'C:\\temp'"
