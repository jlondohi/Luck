# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for the exact numeric filter helpers of MyPackages.MyResultTable."""
from decimal import Decimal

import polars as pl
import pytest

from MyPackages.MyResultTable import numericFilterMask, parseFilterNumber


def matches(values, dtype, filterType, text):
    """Values of a series that pass a numeric filter."""
    series = pl.Series('column', values, dtype=dtype)
    return series.filter(numericFilterMask(series, filterType, parseFilterNumber(text))).to_list()


# --- parseFilterNumber ---------------------------------------------------------------------

@pytest.mark.parametrize(('text', 'expected'), [
    ('1234', Decimal('1234')),
    (' 12.5 ', Decimal('12.5')),
    ('-0.001', Decimal('-0.001')),
    ('1e5', Decimal('1E+5')),
    ('123456789012345678901234567890.25', Decimal('123456789012345678901234567890.25')),
])
def testParseValidNumbers(text, expected):
    assert parseFilterNumber(text) == expected


@pytest.mark.parametrize('text', ['', 'abc', '1,5', '12.5.1', 'NaN', 'inf', '-Infinity', None])
def testParseRejectsInvalidNumbers(text):
    with pytest.raises(ValueError):
        parseFilterNumber(text)


# --- Integers: exact beyond 7 digits (the former Float32 cast was not) ----------------------

bigIds = [123456789, 123456790, 123456791, None]


@pytest.mark.parametrize(('filterType', 'text', 'expected'), [
    ('num_equal', '123456789', [123456789]),
    ('num_not_equal', '123456789', [123456790, 123456791]),
    ('greater', '123456789', [123456790, 123456791]),
    ('greater_equal', '123456790', [123456790, 123456791]),
    ('lesser', '123456790', [123456789]),
    ('lesser_equal', '123456790', [123456789, 123456790]),
])
def testIntegerFiltersAreExact(filterType, text, expected):
    assert matches(bigIds, pl.Int64, filterType, text) == expected


def testLargestInt64ValuesAreExact():
    values = [2**63 - 2, 2**63 - 1]

    assert matches(values, pl.Int64, 'num_equal', str(2**63 - 1)) == [2**63 - 1]
    assert matches(values, pl.Int64, 'lesser', str(2**63 - 1)) == [2**63 - 2]


@pytest.mark.parametrize(('filterType', 'text', 'expected'), [
    ('greater', '123456789.5', [123456790, 123456791]),
    ('greater_equal', '123456789.5', [123456790, 123456791]),
    ('lesser', '123456790.5', [123456789, 123456790]),
    ('lesser_equal', '123456790.5', [123456789, 123456790]),
    ('num_equal', '123456789.5', []),
    ('num_not_equal', '123456789.5', [123456789, 123456790, 123456791]),
])
def testIntegerColumnsWithDecimalValues(filterType, text, expected):
    assert matches(bigIds, pl.Int64, filterType, text) == expected


@pytest.mark.parametrize(('dtype', 'values', 'filterType', 'text', 'expected'), [
    (pl.Int8, [-128, 0, 127], 'greater', '1000', []),
    (pl.Int8, [-128, 0, 127], 'lesser', '1000', [-128, 0, 127]),
    (pl.Int8, [-128, 0, 127], 'greater_equal', '-1e30', [-128, 0, 127]),
    (pl.UInt8, [0, 255], 'greater', '-5', [0, 255]),
    (pl.UInt8, [0, 255], 'num_equal', '300', []),
    (pl.Int64, [1, 2], 'num_not_equal', str(2**63), [1, 2]),
    (pl.Int64, [1, 2], 'lesser_equal', '1e999999999', [1, 2]),
])
def testValuesOutsideTheTypeRange(dtype, values, filterType, text, expected):
    assert matches(values, dtype, filterType, text) == expected


# --- Floats: compared in the column's own type ------------------------------------------------

def testFloat64Filters():
    values = [0.1, 0.25, 1e300, None]

    assert matches(values, pl.Float64, 'num_equal', '0.25') == [0.25]
    assert matches(values, pl.Float64, 'greater', '0.1') == [0.25, 1e300]


def testFloat32EqualityUsesTheColumnType():
    assert matches([1.5, 2.5, 0.1], pl.Float32, 'num_equal', '0.1') == pytest.approx([0.1])


# --- Decimal columns (DECIMAL/NUMERIC from pyodbc) -------------------------------------------

decimalType = pl.Decimal(38, 2)
decimalValues = [Decimal('1.10'), Decimal('12345678901234567.25'),
                 Decimal('999999999999999999999999999999999999.99'), None]


@pytest.mark.parametrize(('filterType', 'text', 'expected'), [
    ('num_equal', '12345678901234567.25', [Decimal('12345678901234567.25')]),
    ('num_equal', '999999999999999999999999999999999999.99',
     [Decimal('999999999999999999999999999999999999.99')]),
    ('num_equal', '1.1', [Decimal('1.10')]),
    ('num_equal', '1.105', []),
    ('greater', '1.105', [Decimal('12345678901234567.25'), Decimal('999999999999999999999999999999999999.99')]),
    ('lesser', '1.1', []),
    ('lesser_equal', '1.1', [Decimal('1.10')]),
    ('greater', '1e40', []),
    ('lesser', '1e40', decimalValues[:3]),
    ('greater', '1e-39', decimalValues[:3]),
])
def testDecimalFiltersAreExact(filterType, text, expected):
    assert matches(decimalValues, decimalType, filterType, text) == expected


# --- Null cells never match (as before) -------------------------------------------------------

@pytest.mark.parametrize('filterType', ['num_equal', 'num_not_equal', 'greater', 'lesser'])
def testNullCellsNeverMatch(filterType):
    assert None not in matches([None, 5, None], pl.Int64, filterType, '1')
