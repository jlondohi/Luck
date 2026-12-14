"""
The rows of a result as a DataFrame, without Qt: shared by the window (``AsyncExecute``) and
the silent mode, so both give the same frame for the same rows.
"""
import polars as pl

def uniqueColumnNames(names) -> list:
    """
    Return `names` with each repeated name numbered from its second time on ('id', 'id_2'),
    since a DataFrame cannot hold two columns with the same name.

    Args:
        names: The column names, as the cursor gives them.

    Returns:
        list: The names, all different, in the same order.
    """
    seen = set()
    unique = []
    for name in names:
        name = str(name)
        candidate, number = name, 1
        while candidate in seen:
            number += 1
            candidate = f'{name}_{number}'
        seen.add(candidate)
        unique.append(candidate)
    return unique

def rowsToFrame(description, rows) -> pl.DataFrame:
    """
    Return the rows fetched from a cursor as a DataFrame, respecting the type of each column.

    Repeated column names (``SELECT a.id, b.id``) are numbered (``uniqueColumnNames``); before,
    the later column replaced the earlier one. A column whose values have several types (some
    drivers give an int and then a float) takes their common type, a float or a text, instead
    of failing.

    Args:
        description: The ``cursor.description`` of the query.
        rows (list): The rows fetched.

    Returns:
        pl.DataFrame: The result.
    """
    columnNames = uniqueColumnNames(desc[0] for desc in description)
    columns = list(zip(*rows)) if rows else [()] * len(columnNames)
    series = []
    for name, values in zip(columnNames, columns):
        try:
            series.append(pl.Series(name, values))
        except (TypeError, OverflowError):
            series.append(pl.Series(name, values, strict=False))
    return pl.DataFrame(series)
