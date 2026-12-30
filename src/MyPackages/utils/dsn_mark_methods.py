# SPDX-License-Identifier: GPL-3.0-or-later
"""
The mark of the data source of each tab: a square of the color of its DSN (``core.dsnColors``, from
the palette of the theme) on each script tab, and an element of the status bar (``bt_dsn``) with
the square and the name of the DSN of the tab shown; a click on it opens **Select DSN**. The node of
each DSN in the Ecosystem tree shows the same square, which keeps the square look of LUCK. When
every script tab uses the same DSN, the tabs show no square, so as not to crowd the tab bar. Its functions are bound to ``MainWindow`` as
methods, so they take the window as ``self``.
"""
#Importing PyQt6 packages
from PyQt6.QtCore import QPoint, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QApplication, QLabel, QPushButton, QTabBar
#Importing custom methods
from MyPackages.core.dsnColors import dsnColorIndex, themePalette
from MyPackages.core.settingPacks import dataSource, hasRepeatedName, inheritedSettings
from MyPackages.utils.execute_methods import activeDsn

#Size of the square, in logical pixels
dotSize = 10
#Space between the square and the name of the DSN in the status bar, in logical pixels
textGap = 6
#Most width of the name of the data source in the status bar, in logical pixels
nameWidth = 200


#Function to tell the color of a DSN
def dsnColor(self, dsn, *args) -> str | None:
    """
    Return the color of `dsn`: the one of the pack of the organization, or one from the palette of the theme of the window; None when the theme
    declares none (then no square is drawn, and the name of the DSN is still shown).

    Args:
        dsn (str): The name of the DSN.
    """
    color = dataSource(inheritedSettings(self), dsn).get('color')
    if color:
        return color
    palette = themePalette(themeVariables(self))
    if not palette:
        return None
    return palette[dsnColorIndex(dsn, len(palette))]


#Function to read the variables of the theme
def themeVariables(self, *args) -> dict:
    """Return the CSS variables of the theme of the window."""
    return self.dict_themeSheets[self.globalTheme].variables


#Function to draw the square of a DSN
def dsnIcon(self, dsn, gap=0, *args) -> QIcon:
    """
    Return the square of the color of `dsn` as an icon (kept per DSN and gap), with the edge of
    the theme (``--dsn-dot-edge``), which makes it read on any background; an empty icon without
    a DSN or without a palette in the theme.

    Args:
        dsn (str | None): The name of the DSN.
        gap (int): Transparent space on the right of the square, in logical pixels, which
            separates it from a text next to it.
    """
    color = dsnColor(self, dsn) if dsn else None
    if color is None:
        return QIcon()
    icons = self.__dict__.setdefault('dsnIcons', {})
    if (dsn, gap) not in icons:
        ratio = QApplication.instance().devicePixelRatio() if QApplication.instance() else 1.0
        pixmap = QPixmap(round((dotSize + gap) * ratio), round(dotSize * ratio))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        edge = themeVariables(self).get('--dsn-dot-edge')
        painter.setPen(QPen(QColor(edge), 1) if edge else Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color))
        painter.drawRect(QRectF(0.5, 0.5, dotSize - 1, dotSize - 1))
        painter.end()
        icons[(dsn, gap)] = QIcon(pixmap)
    return icons[(dsn, gap)]


#Function to create the element of the status bar
def createDsnButton(self, *args):
    """
    Adds the element of the data source to the status bar (``bt_dsn``), before the status
    message; a click on it opens **Select DSN** above it.
    """
    button = QPushButton(self.lbl_status.parentWidget())
    button.setObjectName('bt_dsn')
    button.setToolTip(self.i18nNes('tooltips', 'sb14'))
    button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    button.setIconSize(QSize(dotSize + textGap, dotSize))
    button.clicked.connect(self.openDsnMenu)
    layout = self.lbl_status.parentWidget().layout()
    layout.insertWidget(layout.indexOf(self.lbl_status), button)
    button.hide()
    self.bt_dsn = button


#Function to write the name of the data source in the status bar
def showDsnName(self, dsn, *args):
    """
    Writes in the status bar (``bt_dsn``) the name that the packs give to `dsn`, or the DSN without
    one. A long name is cut in the middle, and one that another data source has too is followed by
    the DSN. The tooltip has the name and the DSN whole.

    Args:
        dsn (str | None): The name of the DSN; without one, the text is empty.
    """
    button = self.bt_dsn
    tooltip = [self.i18nNes('tooltips', 'sb14')]
    label = ''
    if dsn:
        inherited = inheritedSettings(self)
        name = dataSource(inherited, dsn).get('name')
        label = button.fontMetrics().elidedText(name or dsn, Qt.TextElideMode.ElideMiddle, nameWidth)
        if hasRepeatedName(inherited, dsn):
            label = f'{label} ({dsn})'
        if name:
            tooltip.append(self.i18nNes('tooltips', 'dsn-name').format(name))
        tooltip.append(self.i18nNes('tooltips', 'dsn').format(dsn))
    #A button takes one & as the mark of a shortcut
    button.setText(label.replace('&', '&&'))
    button.setToolTip('\n'.join(tooltip))


#Function to open the DSN menu from the status bar
def openDsnMenu(self, *args):
    """Opens **Select DSN** above the element of the data source of the status bar."""
    menu = getattr(self, 'menuSelectDSN', None)
    if menu is None:
        return
    button = self.bt_dsn
    menu.exec(button.mapToGlobal(QPoint(0, 0)) - QPoint(0, menu.sizeHint().height()))


#Function to put the square on a tab
def setTabSquare(tabBar, index: int, icon: QIcon):
    """
    Shows the square `icon` before the name of a tab, or removes it when `icon` is empty. It is a
    label and not the icon of the tab: Qt reserves 24 pixels for an icon and 16 more around it,
    which widen the tab and separate its name from the close button.

    Args:
        tabBar (QTabBar): The tab bar.
        index (int): The tab.
        icon (QIcon): The square (``dsnIcon``), or an empty icon.
    """
    side = QTabBar.ButtonPosition.LeftSide
    label = tabBar.tabButton(index, side)
    if icon.isNull():
        if label is not None:
            tabBar.setTabButton(index, side, None)
            label.deleteLater()
        return
    if label is None:
        label = QLabel(tabBar)
        label.setFixedSize(dotSize, dotSize)
        #The clicks, the drag and the tooltip are those of the tab
        label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        tabBar.setTabButton(index, side, label)
    if label.property('square') != icon.cacheKey():
        label.setPixmap(icon.pixmap(QSize(dotSize, dotSize)))
        label.setProperty('square', icon.cacheKey())


#Function to show the marks of the DSNs
def showDsnMarks(self, *args):
    """
    Shows the DSN of the tab shown in the status bar, with its square (hidden without a DSN),
    and the square of its DSN on each script tab only when the script tabs use more than one DSN.
    """
    dsn = activeDsn(self)
    button = getattr(self, 'bt_dsn', None)
    if button is not None:
        showDsnName(self, dsn)
        button.setIcon(dsnIcon(self, dsn, textGap))
        button.setVisible(bool(dsn))
    tabWidget = getattr(self, 'tabWidget', None)
    if tabWidget is None:
        return
    names = [tabWidget.widget(index).objectName() for index in range(tabWidget.count())]
    tabDsns = {name: (self.tabInfo.get(name) or {}).get('dsn') for name in names if name in self.tabInfo}
    inUse = {value for value in tabDsns.values() if value}
    marked = len(inUse) > 1
    tabBar = tabWidget.tabBar()
    for index, name in enumerate(names):
        tabDsn = tabDsns.get(name)
        setTabSquare(tabBar, index, dsnIcon(self, tabDsn) if marked and tabDsn else QIcon())
