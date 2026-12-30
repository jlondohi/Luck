# SPDX-License-Identifier: GPL-3.0-or-later
"""
The contrast between two colors, and the colors of a style profile for the high contrast,
without Qt.

The contrast is the one of WCAG 2: 1 for two equal colors and 21 for black on white. A text
needs 4.5, and an icon or a border that says something needs 3.
"""
import colorsys
import copy
import re

textContrast = 4.5
shapeContrast = 3
#Between a color that is read better with white (below) and with black
middleLuminance = 0.179
#Luminance of the lightest alternate row of dark results: over a lighter one the colors would lose
##their tone
darkAlternateLuminance = 0.077
#Change of the lightness in each step of the search of a color
lightnessStep = 0.005
#The color of the matches of a search is a background, not a text
backgroundColors = ('searching',)


def colorParts(color: str) -> list[float]:
    """Return the red, green and blue of '#RRGGBB' (or '#AARRGGBB'), from 0 to 1."""
    digits = color.lstrip('#')[-6:]
    return [int(digits[start:start + 2], 16) / 255 for start in (0, 2, 4)]


def isHexColor(value) -> bool:
    """Return whether `value` is a color written as '#RRGGBB' or '#AARRGGBB'."""
    return isinstance(value, str) and re.fullmatch(r'#(?:[0-9A-Fa-f]{2}){3,4}', value) is not None


def luminance(color: str) -> float:
    """Return the relative luminance of `color`: 0 for black and 1 for white."""
    red, green, blue = (part / 12.92 if part <= 0.03928 else ((part + 0.055) / 1.055) ** 2.4
                        for part in colorParts(color))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    """Return the contrast between two colors, from 1 to 21."""
    dark, light = sorted((luminance(first), luminance(second)))
    return (light + 0.05) / (dark + 0.05)


def isDark(color: str) -> bool:
    """Return whether white is read better than black over `color`."""
    return luminance(color) < middleLuminance


def withLightness(color: str, lightness: float) -> str:
    """Return `color` with another lightness (0 to 1), keeping its tone."""
    hue, _, saturation = colorsys.rgb_to_hls(*colorParts(color))
    parts = colorsys.hls_to_rgb(hue, min(max(lightness, 0), 1), saturation)
    return '#' + ''.join(f'{round(part * 255):02x}' for part in parts)


def isRead(color: str, backgrounds: list[str]) -> bool:
    """Return whether a text of `color` is read over every one of `backgrounds`."""
    return min(contrast(color, background) for background in backgrounds) >= textContrast


def readableColor(color: str, backgrounds: list[str]) -> str:
    """
    Return `color`, or the nearest one of its tone that is read over every one of `backgrounds`:
    lighter over dark ones, and darker over light ones. A color that is not written with its
    digits (a name such as 'red') is left as it is.
    """
    if not all(isHexColor(value) for value in (color, *backgrounds)):
        return color

    if isRead(color, backgrounds):
        return color
    _, lightness, _ = colorsys.rgb_to_hls(*colorParts(color))
    step = lightnessStep if all(isDark(background) for background in backgrounds) else -lightnessStep
    candidate = color
    while 0 <= lightness <= 1 and not isRead(candidate, backgrounds):
        lightness += step
        candidate = withLightness(color, lightness)
    return candidate


def readableProfile(profile: dict) -> dict:
    """
    Return a copy of a style profile whose colors are read on a screen with little contrast.
    Only the colors that need it change. It also serves a profile written by the user.

    Args:
        profile (dict): A valid style profile, which is not changed.
    """
    result = copy.deepcopy(profile)
    background, alternate = result['result-background-color'], result['result-alternate-background-color']
    if isHexColor(background) and isHexColor(alternate) and luminance(background) <= darkAlternateLuminance:
        _, lightness, _ = colorsys.rgb_to_hls(*colorParts(alternate))
        while luminance(alternate) > darkAlternateLuminance:
            lightness -= lightnessStep
            alternate = withLightness(alternate, lightness)
        result['result-alternate-background-color'] = alternate
    editor = [result['editor-background-color'], result['editor-line-highlight']]
    result['editor-color_text'] = readableColor(result['editor-color_text'], editor)
    for name, value in result['other_colors'].items():
        if name not in backgroundColors and isinstance(value, list) and value and isinstance(value[0], str):
            value[0] = readableColor(value[0], editor)
    for name, value in result.items():
        if name.startswith('result-color') and isinstance(value, str):
            result[name] = readableColor(value, [background, alternate])
    return result
