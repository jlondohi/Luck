# SPDX-License-Identifier: GPL-3.0-or-later
"""The color of a data source: stable, from the palette of the theme, without Qt."""
import pytest

from MyPackages.core.dsnColors import dsnColorIndex, themePalette


def testTheColorOfADsnDependsOnlyOnItsName():
    first = dsnColorIndex('dsn_impala', 8)
    assert all(dsnColorIndex('dsn_impala', 8) == first for _ in range(3))
    assert 0 <= first < 8
    #A known value: the same in every session and on every computer (CRC-32)
    assert [dsnColorIndex(name, 8) for name in ('dsn_impala', 'dsn_postgres', 'DSN_A')] == [3, 2, 7]


def testThePaletteMustHaveAColor():
    with pytest.raises(ValueError):
        dsnColorIndex('dsn_impala', 0)


def testThePaletteIsReadFromTheVariablesOfTheTheme():
    variables = {'--dsn-color-10': '#000010', '--1st-bg-color': '#252526', '--dsn-color-2': ' #000002 ',
                 '--dsn-color-1': '#000001', '--dsn-color-x': '#ffffff', '--dsn-color-3': ''}
    assert themePalette(variables) == ['#000001', '#000002', '#000010']
    assert themePalette({}) == []
