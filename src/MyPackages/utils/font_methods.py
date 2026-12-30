# SPDX-License-Identifier: GPL-3.0-or-later
"""
The fonts of LUCK: registers the fonts distributed with LUCK with Qt, the only fonts of
the font menus, and keeps the fonts of the session among them.
"""
import logging
from pathlib import Path

from PyQt6.QtGui import QFontDatabase


#Families already registered, by fonts folder: Qt keeps the fonts for the whole
##application, so each folder is loaded only once even if several windows are created
loadedFontFamilies = {}


def loadBundledFonts(fontsDir):
    """
    Register with Qt the fonts distributed with LUCK, so every system shows the same
    fonts.

    Each family has its own folder under ``fontsDir`` with its ``.ttf`` files and its
    license. A file that cannot be loaded is logged and skipped: LUCK keeps working with
    the fonts of the system.

    Args:
        fontsDir (str | Path): Folder of the bundled fonts.

    Returns:
        list[str]: Sorted names of the families that were registered.
    """
    key = str(Path(fontsDir).resolve())
    if key in loadedFontFamilies:
        return list(loadedFontFamilies[key])

    fontFiles = sorted(Path(fontsDir).glob('*/*.ttf'))
    if not fontFiles:
        logging.warning(f"No bundled fonts were found in {fontsDir}; the fonts of the system are used")

    families = set()
    for fontFile in fontFiles:
        fontId = QFontDatabase.addApplicationFont(str(fontFile))
        if fontId == -1:
            logging.warning(f"The bundled font {fontFile.name} could not be loaded; the fonts of the system are used")
            continue
        families.update(QFontDatabase.applicationFontFamilies(fontId))

    loadedFontFamilies[key] = sorted(families)
    logging.info(f"Bundled fonts loaded: {', '.join(loadedFontFamilies[key]) or 'none'}")
    return list(loadedFontFamilies[key])


#The fonts of a session whose font is not offered: the defaults of config_session.yaml
defaultFonts = {'editor-font': 'Cascadia Mono', 'result-font': 'Noto Sans'}


def keepOfferedFonts(fonts, bundledFamilies):
    """
    Replace a font of the session that the font menus do not offer with its default font.

    The menus offer only the bundled fonts, so a font chosen with an earlier version (one
    of the fonts of the computer) could no longer be seen or chosen again. When no font
    could be bundled, the fonts of the session are kept: LUCK uses the fonts of the system.

    Args:
        fonts (dict): ``prede_font`` of the session settings, changed in place.
        bundledFamilies (list[str]): Families registered by ``loadBundledFonts``.

    Returns:
        list[str]: The keys of ``fonts`` that were replaced.
    """
    if not bundledFamilies:
        return []
    offered = {family.casefold(): family for family in bundledFamilies}
    replaced = []
    for key, default in defaultFonts.items():
        saved = fonts.get(key)
        family = offered.get(str(saved).casefold()) if isinstance(saved, str) else None
        if family is None:
            logging.info(f"The font '{saved}' of {key} is not offered; '{default}' is used")
            family = default
        if family != saved:
            fonts[key] = family
            replaced.append(key)
    return replaced
