# SPDX-License-Identifier: GPL-3.0-or-later
"""
The icons of the interface in the look chosen by the user: the original ones, or those of the
high contrast, which has its own drawing of the icons that are hard to see
(``resources/icons/high-contrast``).
"""
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import QAbstractButton, QLabel, QWidget

#Theme of the high contrast (``global_theme`` of the session settings), and folder of its icons
highContrastTheme = 'high-contrast'
#Property of a button or a label with the name of its icon, to load it again
iconNameProperty = 'iconName'


def isHighContrast(context) -> bool:
    """Return whether the user chose the high contrast. `context` is the window or its AppContext."""
    settings = getattr(getattr(context, 'cfg_session', None), 'index', None)
    return isinstance(settings, dict) and settings.get('global_theme') == highContrastTheme


def iconPath(context, name: str) -> str:
    """Return the file of the icon `name` (without extension) in the look chosen by the user."""
    folder = context.paths.iconsDir
    own = folder / highContrastTheme / f'{name}.png'
    return str(own if isHighContrast(context) and own.is_file() else folder / f'{name}.png')


def setNamedIcon(widget, context, name: str):
    """Gives a button (or a label) the icon `name` and keeps the name, for ``refreshIcons``."""
    widget.setProperty(iconNameProperty, name)
    if isinstance(widget, QLabel):
        widget.setPixmap(QPixmap(iconPath(context, name)))
    else:
        widget.setIcon(QIcon(iconPath(context, name)))


def refreshIcons(root: QWidget, context):
    """Loads again the named icons of `root` and of the widgets inside it."""
    for kind in (QAbstractButton, QLabel):
        for widget in root.findChildren(kind):
            name = widget.property(iconNameProperty)
            if name:
                setNamedIcon(widget, context, name)
