# SPDX-License-Identifier: GPL-3.0-or-later
"""Numbers shortened for a narrow cell: they keep their sign, decimal point and exponent."""
import re

import pytest

from decimal import Decimal

import polars as pl

from MyPackages.core.numberText import compactDecimalText, dataTypeName, elideNumber, ellipsis, largestFitting

#The two numbers of the report: one read as zero, one that lost its size and decimals
smallNumber = '0.023424234878801023402374238923'
largeNumber = '5321662823697237632.92372387823687236788234823'


def fitsIn(characters):
    """A cell where every character has the same width."""
    return lambda text: len(text) <= characters


@pytest.mark.parametrize('text, characters, expected', [
    (smallNumber, 10, f'0.0234242{ellipsis}'),
    (smallNumber, 4, f'0.0{ellipsis}'),
    (largeNumber, 13, f'532{ellipsis}632.923{ellipsis}'),
    (largeNumber, 24, f'5321662823697237632.923{ellipsis}'),
    ('-12345678901234567', 8, f'-123{ellipsis}567'),
    ('5.321662823697238e+18', 11, f'5.3216{ellipsis}e+18'),
    ('-0.000123456789', 9, f'-0.00012{ellipsis}'),
])
def testANumberIsShortenedKeepingItsScale(text, characters, expected):
    assert elideNumber(text, fitsIn(characters)) == expected


def testANumberThatFitsIsNotChanged():
    assert elideNumber('12.5', fitsIn(10)) == '12.5'


@pytest.mark.parametrize('text', ['None', 'nan', 'inf', '-inf', 'a text', '', '1.2.3', '12 345'])
def testATextThatIsNotANumberIsLeftToTheUsualCut(text):
    assert elideNumber(text, fitsIn(2)) is None


@pytest.mark.parametrize('text', [smallNumber, largeNumber, '-12345678901234567', '5.321662823697238e+18',
                                  '-0.000123456789', '123456789', '1E+30', '99.5'])
@pytest.mark.parametrize('characters', range(3, 30))
def testTheShortFormKeepsSignPointExponentAndRealDigits(text, characters):
    shortened = elideNumber(text, fitsIn(characters))
    sign, whole, decimals, exponent = re.fullmatch(r'([+-]?)(\d+)(?:\.(\d*))?([eE][+-]?\d+)?', text).groups()

    assert shortened.startswith(sign)
    assert ('.' in shortened) == (decimals is not None)
    assert shortened.endswith(exponent or '')
    #Each run of digits is the start or the end of the integer part, or the start of the decimals
    body = shortened[len(sign):len(shortened) - len(exponent or '')]
    wholeShown, _, decimalsShown = body.partition('.')
    head, _, tail = wholeShown.partition(ellipsis)
    assert whole.startswith(head) and whole.endswith(tail)
    assert (decimals or '').startswith(decimalsShown.rstrip(ellipsis))
    if shortened != text:
        assert ellipsis in shortened


@pytest.mark.parametrize('text', [smallNumber, largeNumber, '-12345678901234567', '5.321662823697238e+18'])
def testTheShortFormFitsWhenAnyFormCan(text):
    for characters in range(9, len(text)):
        assert len(elideNumber(text, fitsIn(characters))) <= characters


def testWhenNothingFitsTheShortestFormIsGiven():
    assert elideNumber(largeNumber, fitsIn(1)) == f'5{ellipsis}2.9{ellipsis}'


def testTheSearchMeasuresFewTexts():
    measured = []

    def fits(text):
        measured.append(text)
        return len(text) <= 13

    elideNumber(largeNumber, fits)

    assert len(measured) <= 12


def testLargestFittingGivesTheLongestTextThatFits():
    assert largestFitting(1, 10, lambda n: 'x' * n, fitsIn(4)) == 'xxxx'
    assert largestFitting(1, 10, lambda n: 'x' * n, fitsIn(0)) is None


@pytest.mark.parametrize('value, text', [
    (Decimal('1.500000000000000'), '1.5'), (Decimal('1234567.250000000000000'), '1234567.25'),
    (Decimal('1200.000000000000000'), '1200'), (Decimal('0E-15'), '0'), (Decimal('-0.000000'), '0'),
    (Decimal('-12.340000'), '-12.34'), (Decimal('0.000000000000001'), '0.000000000000001'),
    (Decimal('99999999999999999999999.000000000000000'), '99999999999999999999999'),
    (Decimal('NaN'), 'NaN'), ('2.50', '2.50'), (None, 'None'),
])
def testADecimalIsWrittenWithoutItsLastZeros(value, text):
    assert compactDecimalText(value) == text


def testTheValueOfACompactDecimalDoesNotChange():
    for value in (Decimal('1.500000000000000'), Decimal('1200.000'), Decimal('-0.000000000000001')):
        assert Decimal(compactDecimalText(value)) == value


@pytest.mark.parametrize('dataType, name', [
    (pl.Decimal(38, 15), 'Decimal(38, 15)'), (pl.Decimal(10, 2), 'Decimal(10, 2)'),
    (pl.Datetime('us', 'UTC'), 'Datetime(us, UTC)'), (pl.Datetime('ms'), 'Datetime(ms)'),
    (pl.Int64, 'Int64'), (pl.Float64, 'Float64'), (pl.String, 'String'), (pl.Date, 'Date'),
    (pl.List(pl.Int8), 'List(Int8)'),
])
def testTheTypeOfAColumnHasAShortName(dataType, name):
    assert dataTypeName(dataType) == name
