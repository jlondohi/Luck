# SPDX-License-Identifier: GPL-3.0-or-later
"""The separator of the CSV files saved without asking (``defaultCsvSeparator``)."""
import locale

import pytest

from MyPackages.core.sqlText import defaultCsvSeparator


@pytest.mark.parametrize('point, separator', [('.', ','), (',', ';')])
def testTheSeparatorFollowsTheDecimalPoint(monkeypatch, point, separator):
    monkeypatch.setattr(locale, 'setlocale', lambda *args: '')
    monkeypatch.setattr(locale, 'localeconv', lambda: {'decimal_point': point})

    assert defaultCsvSeparator() == separator


def testALanguageThatIsNotInstalledGivesAComma(monkeypatch, caplog):
    def fail(*args):
        raise locale.Error('unsupported locale setting')

    monkeypatch.setattr(locale, 'setlocale', fail)

    assert defaultCsvSeparator() == ','
    assert 'unsupported locale setting' in caplog.text
