# SPDX-License-Identifier: GPL-3.0-or-later
"""
The profile of a result, without Qt: per column, its type, the null values, the distinct
values, the range, the most frequent values and a histogram of the numbers.

The profile describes the rows it is given: when the result is partial (more rows than
the fetch limit), it describes the fetched rows only, and the window says so.
"""
import math

import polars as pl

#Columns of the profile, one row per column of the result
profileColumns = ('column', 'type', 'rows', 'nulls', 'null-percent', 'distinct', 'min', 'max',
                  'top-values', 'histogram')
#Most frequent values shown, and bars of the histogram
topValueCount = 5
histogramBins = 8
histogramBars = '▁▂▃▄▅▆▇█'


def hasOrder(dtype) -> bool:
    """Return True when the values of `dtype` have a minimum and a maximum."""
    return dtype.is_numeric() or dtype.is_temporal() or dtype in (pl.String, pl.Boolean, pl.Categorical)


def isCountable(dtype) -> bool:
    """Return True when the values of `dtype` can be counted by value (not nested, not objects)."""
    return not dtype.is_nested() and dtype not in (pl.Object, pl.Null)


def formatValue(value) -> str:
    """Return `value` as the profile shows it: '' for None, floats without trailing noise."""
    if value is None:
        return ''
    if isinstance(value, float):
        return f'{value:.6g}'
    return str(value)


def comparableValues(series: pl.Series) -> pl.Series:
    """Return the values of `series` without nulls, and without NaN for floats."""
    values = series.drop_nulls()
    if series.dtype.is_float():
        values = values.drop_nans()
    return values


def topValues(series: pl.Series, count: int = topValueCount) -> str:
    """
    Return the most frequent values of `series` with their counts, as 'value (n), ...'.

    Nulls are left out; values with the same count are in their own order (numbers by
    value, texts alphabetically), or by their text when they have none.

    Args:
        series (pl.Series): A column of the result.
        count (int): How many values are shown.

    Returns:
        str: The values, '' when there are none.
    """
    #Fixed names, so that no column name of the user collides with the counts
    counts = series.drop_nulls().rename('value').value_counts(name='count')
    if counts.is_empty():
        return ''
    if hasOrder(series.dtype):
        rows = counts.sort(['count', 'value'], descending=[True, False], nulls_last=True).rows()
    else:
        rows = sorted(counts.rows(), key=lambda row: (-row[1], formatValue(row[0])))
    return ', '.join(f'{formatValue(value)} ({n})' for value, n in rows[:count])


def histogram(series: pl.Series, bins: int = histogramBins) -> str:
    """
    Return a histogram of the finite numbers of `series`, one bar per range of equal width.

    Args:
        series (pl.Series): A numeric column of the result.
        bins (int): Number of ranges.

    Returns:
        str: One bar character per range, higher for more values; '' without numbers.
    """
    if not series.dtype.is_numeric():
        return ''
    values = [value for value in comparableValues(series).cast(pl.Float64).to_list() if math.isfinite(value)]
    if not values:
        return ''
    low, high = min(values), max(values)
    if low == high:
        return histogramBars[-1]
    counts = [0] * bins
    width = (high - low) / bins
    for value in values:
        counts[min(int((value - low) / width), bins - 1)] += 1
    top = max(counts)
    return ''.join(histogramBars[0] if n == 0 else histogramBars[max(1, math.ceil(n / top * (len(histogramBars) - 1)))]
                   for n in counts)


def profileColumn(series: pl.Series) -> dict:
    """
    Return the profile of one column of a result.

    Args:
        series (pl.Series): The column.

    Returns:
        dict: The values of profileColumns, as text.
    """
    rows = series.len()
    nulls = series.null_count()
    dtype = series.dtype
    profile = dict.fromkeys(profileColumns, '')
    profile.update({'column': series.name, 'type': str(dtype), 'rows': str(rows), 'nulls': str(nulls),
                    'null-percent': f'{nulls / rows * 100:.1f}' if rows else ''})
    if isCountable(dtype):
        profile['distinct'] = str(series.drop_nulls().n_unique())
        profile['top-values'] = topValues(series)
    if hasOrder(dtype):
        values = comparableValues(series)
        if not values.is_empty():
            profile['min'] = formatValue(values.min())
            profile['max'] = formatValue(values.max())
    profile['histogram'] = histogram(series)
    return profile


def profileFrame(frame: pl.DataFrame) -> pl.DataFrame:
    """
    Return the profile of a result: one row per column, with profileColumns as text.

    Args:
        frame (pl.DataFrame): The result, as it is shown.

    Returns:
        pl.DataFrame: The profile; without columns in the result, an empty profile.
    """
    rows = [profileColumn(frame.get_column(name)) for name in frame.columns]
    return pl.DataFrame(rows, schema={column: pl.String for column in profileColumns}) \
        if rows else pl.DataFrame(schema={column: pl.String for column in profileColumns})
