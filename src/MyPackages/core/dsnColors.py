# SPDX-License-Identifier: GPL-3.0-or-later
"""
The color of a data source: a stable choice from the palette of the theme, the same for a
DSN in every session and on every computer. Without Qt.
"""
import re
import zlib

#Variables of a theme that hold the palette of the data sources: --dsn-color-1, -2, ...
paletteVariable = re.compile(r'--dsn-color-(\d+)$')


def dsnColorIndex(dsn: str, count: int) -> int:
    """
    Return the position of the color of `dsn` in a palette of `count` colors. It depends only
    on the name of the DSN (CRC-32 of its UTF-8 bytes), not on the order of the tabs nor on the
    other DSNs, so a DSN keeps its color; two DSNs may share one.

    Args:
        dsn (str): The name of the DSN.
        count (int): The number of colors of the palette (at least one).

    Returns:
        int: A position from 0 to `count` - 1.
    """
    if count < 1:
        raise ValueError('The palette of the data sources has no colors')
    return zlib.crc32(dsn.encode('utf-8')) % count


def themePalette(variables: dict) -> list:
    """
    Return the colors of the data sources declared by a theme (``--dsn-color-N``), in the
    order of N.

    Args:
        variables (dict): The CSS variables of the theme, by name.

    Returns:
        list[str]: The colors, as written in the theme.
    """
    numbered = []
    for name, value in variables.items():
        match = paletteVariable.match(name)
        if match and value:
            numbered.append((int(match.group(1)), value.strip()))
    return [value for _, value in sorted(numbered)]
