# SPDX-License-Identifier: GPL-3.0-or-later
"""
Shortening of numbers for a narrow cell, without Qt.

Cutting a number at its right end, as Qt does with any text, can make it unreadable:
``0.0234242`` becomes ``0…`` and a long integer part loses its size. ``elideNumber`` keeps
the sign, the decimal point and the exponent, the first and last digits of the integer part
and the first decimals: ``5321662823697237632.9237`` becomes ``532…632.923…``.
"""
import re
from decimal import Decimal
from typing import Callable

#The mark of the digits left out, the same character Qt uses when it cuts a text
ellipsis = '…'

#Largest scale of a decimal column shown with every zero of its scale: a larger one, such as
##that of DECIMAL(38, 15), shows each value without the zeros after its last decimal
fullScaleLimit = 4


def compactDecimalText(value) -> str:
    """
    Text of a decimal without the zeros after its last significant decimal, never in
    scientific notation: ``1.500000000000000`` is ``1.5``, ``1200.000`` is ``1200`` and
    ``0E-15`` is ``0``. The value itself does not change.

    Args:
        value (Decimal | object): The decimal (a cell of a decimal column); another value is
            written as ``str`` does.

    Returns:
        str: The text.
    """
    if not isinstance(value, Decimal) or not value.is_finite():
        return str(value)
    if value.is_zero():
        return '0'
    return format(value.normalize(), 'f')


def dataTypeName(dataType) -> str:
    """
    Short name of the type of a column of results, as its header shows it: ``Decimal(38, 15)``,
    ``Datetime(us, UTC)``, ``Int64``.

    Args:
        dataType (polars.DataType): The type.

    Returns:
        str: The name.
    """
    name = getattr(dataType, '__name__', None) or type(dataType).__name__
    if name == 'Decimal' and getattr(dataType, 'scale', None) is not None:
        precision = getattr(dataType, 'precision', None)
        return f'Decimal({precision}, {dataType.scale})' if precision is not None else f'Decimal(scale {dataType.scale})'
    if name == 'Datetime' and getattr(dataType, 'time_unit', None):
        zone = getattr(dataType, 'time_zone', None)
        return f"Datetime({dataType.time_unit}{', ' + zone if zone else ''})"
    return str(dataType)

#A number as Python and polars write it: sign, integer part, decimals, exponent
numberPattern = re.compile(r'([+-]?)(\d+)(?:\.(\d*))?([eE][+-]?\d+)?')


def largestFitting(low: int, high: int, build: Callable[[int], str],
                   fits: Callable[[str], bool]) -> str | None:
    """
    Return the longest text ``build(n)``, for ``n`` from `low` to `high`, that fits.

    The texts grow with ``n``, so a binary search measures only a few of them: a cell that
    does not fit its number is painted with about ten measurements instead of one per digit.

    Args:
        low (int): The smallest ``n``.
        high (int): The largest ``n``.
        build (Callable[[int], str]): The text for each ``n``.
        fits (Callable[[str], bool]): Whether a text fits the cell.

    Returns:
        str | None: The text, or None when not even ``build(low)`` fits.
    """
    found = None
    while low <= high:
        middle = (low + high) // 2
        candidate = build(middle)
        if fits(candidate):
            found, low = candidate, middle + 1
        else:
            high = middle - 1
    return found


def elideNumber(text: str, fits: Callable[[str], bool]) -> str | None:
    """
    Return `text`, a number, shortened so that it fits, without losing its scale.

    In order of preference:

    1. The whole number, when it fits.
    2. The whole integer part and the first decimals that fit: ``0.0234242…``.
    3. The first and last digits of the integer part, with ``…`` between them, and as many
       decimals as digits kept on each side: ``532…632.923…``; an integer: ``532…632``.

    The sign, the decimal point and the exponent (``5.3216…e+18``) are always kept. When
    nothing fits, the shortest of these forms is returned, and the cell clips it.

    Args:
        text (str): The text of the cell.
        fits (Callable[[str], bool]): Whether a text fits the cell.

    Returns:
        str | None: The text to paint, or None when `text` is not a number (``None``,
        ``nan``, ``inf``, a text), which is then painted as any other text.
    """
    match = numberPattern.fullmatch(text)
    if not match:
        return None
    if fits(text):
        return text
    sign, whole, decimals, exponent = match.groups()
    exponent = exponent or ''
    point = '.' if decimals is not None else ''
    decimals = decimals or ''
    shortest = text

    #2. The whole integer part, with fewer decimals
    if len(decimals) > 1:
        def withDecimals(count):
            """The number with its whole integer part and `count` decimals."""
            return f'{sign}{whole}.{decimals[:count]}{ellipsis}{exponent}'
        found = largestFitting(1, len(decimals) - 1, withDecimals, fits)
        if found:
            return found
        shortest = withDecimals(1)

    #3. The integer part cut in its middle: at least one digit is left out
    if len(whole) > 2:
        def withCutWhole(count):
            """The number with `count` digits kept on each side of the cut and `count` decimals."""
            kept = decimals[:count]
            cut = ellipsis if len(decimals) > count else ''
            return f'{sign}{whole[:count]}{ellipsis}{whole[-count:]}{point}{kept}{cut}{exponent}'
        found = largestFitting(1, (len(whole) - 1) // 2, withCutWhole, fits)
        if found:
            return found
        shortest = withCutWhole(1)

    return shortest
