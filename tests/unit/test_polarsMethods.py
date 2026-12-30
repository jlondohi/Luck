# SPDX-License-Identifier: GPL-3.0-or-later
"""Unit tests for MyPackages.utils.polars_methods."""
import polars as pl

from MyPackages.utils.polars_methods import replace_row


def sampleFrame() -> pl.DataFrame:
    return pl.DataFrame({'status': ['waiting', 'waiting'], 'error': ['', '']})


def testReplacesOnlyTheGivenColumnsOfAnExistingRow():
    result = replace_row(sampleFrame(), 1, {'status': 'failed'})

    assert result.to_dicts() == [
        {'status': 'waiting', 'error': ''},
        {'status': 'failed', 'error': ''},
    ]


def testIndexOutOfRangeAppendsARow():
    result = replace_row(sampleFrame(), 5, {'status': 'running'})

    assert result.height == 3
    assert result.row(2, named=True) == {'status': 'running', 'error': None}


def testOriginalFrameIsNotModified():
    frame = sampleFrame()

    replace_row(frame, 0, {'status': 'executed'})

    assert frame['status'].to_list() == ['waiting', 'waiting']
