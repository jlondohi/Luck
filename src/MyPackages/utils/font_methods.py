"""
The fonts of LUCK: registers the fonts distributed with LUCK with Qt and chooses the
fonts of the font menus.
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
    fonts (LUCK-047).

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


def fontMenuFamilies(listFonts, bundledFamilies):
    """
    Choose the fonts of the font menus: the bundled ones first, then the fonts of the
    settings list that are installed (LUCK-047).

    A font of the list that is not installed is hidden, so it cannot be chosen and replaced
    by another one (on Linux, a monospaced font could be replaced by a proportional one).
    The settings list itself is not changed.

    Args:
        listFonts (list[str] | None): Fonts of ``list_fonts`` in the application settings.
        bundledFamilies (list[str]): Families registered by ``loadBundledFonts``.

    Returns:
        tuple[list[str], list[str]]: The bundled families, and the other installed fonts
        of the list, each one sorted and without repeated names.
    """
    installed = {family.casefold() for family in QFontDatabase.families()}
    bundled = sorted(set(bundledFamilies))
    bundledKeys = {family.casefold() for family in bundled}

    others = {}
    for font in listFonts or []:
        fontKey = str(font).casefold()
        if fontKey in bundledKeys or fontKey in others:
            continue
        if fontKey in installed:
            others[fontKey] = str(font)
        else:
            logging.debug(f"Font '{font}' is not installed; it is not shown in the font menus")

    return bundled, sorted(others.values(), key=str.casefold)
