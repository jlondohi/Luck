# SPDX-License-Identifier: GPL-3.0-or-later
"""
The creation, the font, the status bar and the fetch limit of the results tables; the
table itself is ``MyPackages.MyResultTable``. Its functions are bound to ``MainWindow`` as methods, so
they take the window as ``self``.
"""
#Importing native packages
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QInputDialog, QLineEdit
from MyPackages.core.selectionTotals import totalText
from MyPackages.MyResultTable import MyResultTable
from MyPackages.utils.plain_text_edit_methods import warnInvalidNumber
#==================================================================
#Creating Functions related to results tabs
#==================================================================    
#Function to change the size of the results font
def changeFontSizeResult(self, delta, *args):
    """
    Changes the font size of the results table of the current tab by `delta` points.

    Args:
        delta (int | float): Points to add; negative to make the font smaller.
    """
    #Terminating process if there is no active tab
    if not self.tabWidget:
        return None
    self.current_result.changeFontSize(delta)

#Function to apply formatting according to source
def applyFontResult(self, action, *args):
    """
    Applies the font chosen in the font menu (the text of `action`) to
    every results table, and records it in the session settings.

    Args:
        action (QAction): The action of the menu.
    """
    font = self.cfg_session.index.get('prede_font')
    font['result-font'] = action.text()
    #Applying changes to each result widget
    for result in self.resultTables():
        result.setFont( QFont(font['result-font'], font['result-size']) )

#Function to change the fetch of the system
def changeFetch(self, *args):
    """
    Asks for the fetch limit (the maximum number of rows a query brings) and saves it in the
    session settings. A value that is not a whole number is reported to the user.
    """
    current_fetch = self.cfg_session.index.get('fetch-limit')
    #Getting text of msg
    _input_title = self.i18nNes('status-bar', 'fetch-title')
    _input_msg   = self.i18nNes('status-bar', 'fetch-msg')
    #Showing the message
    value, ok = QInputDialog.getText(self, _input_title, _input_msg, QLineEdit.EchoMode.Normal, str(current_fetch))
    if not ok:
        return
    try:    
        value = int(value)
    except ValueError:
        #Not a whole number: the user is told instead of nothing happening
        warnInvalidNumber(self, _input_title, self.i18nNes('status-bar', 'invalid-integer'), value)
        return
    #Making changes
    if ok and isinstance(value, int):
        #Changing system value
        self.cfg_session.index['fetch-limit'] = value
        self.cfg_session.save()
        self.fetch = value
        


#Function that creates a results table connected to this window
def createResultTable(self, *args):
    """
    Return a new results table built from the context of the window, with its signals
    connected: the rows and columns go to the status bar, a status table asks for its menu
    and for the actions of its menu given by their keys,
    and the Profile and Compare actions open their windows. The window of a cell is shown
    over the tabs.

    Returns:
        MyResultTable: The new table.
    """
    table = MyResultTable(self.appContext)
    table.tooltipHost = self.tabWidget
    table.selectionCounted.connect(self.showRowsCols)
    table.statusMenuRequested.connect(self.showStatusMenu)
    table.statusActionRequested.connect(self.runStatusAction)
    table.profileRequested.connect(self.profileResults)
    table.compareRequested.connect(self.compareResults)
    return table

#Function to show the rows and columns of a table in the status bar
def showRowsCols(self, rows, cols, cells=0, totals=None, *args):
    """
    Shows in the status bar, and in the window of the unlinked results, the size of a table
    (the rows with a leading ``>`` when not every row of the current tab has been fetched)
    or, with more than one cell selected, the number of selected cells and the sum and the
    average of their numbers.

    Args:
        rows (int): The rows of the table.
        cols (int): The columns of the table.
        cells (int): The selected cells.
        totals (SelectionTotals | None): The sum and the average of the selected numbers.
    """
    if cells <= 1:
        _rows, _cols = self.i18nNes('status-bar', 'rows-cols')
        rows = f'>{rows:,}' if self.current_fetched else f'{rows:,}'
        rowsCols = f'{_rows}: {rows}, {_cols}: {cols:,}'
    else:
        _cells = self.i18nNes('status-bar', 'cells')
        rowsCols = f'{_cells}: {cells:,}'
        if totals is not None:
            rowsCols += (f"   {self.i18nNes('status-bar', 'sum')}: {totalText(totals.total)}"
                         f"   {self.i18nNes('status-bar', 'average')}: {totalText(totals.average)}")
    self.bt_rowsCols.setText(rowsCols)
    #Also shown in the window of the unlinked results
    self.rowsColsChanged.emit(rowsCols)

#Function to show the menu of a status table
def showStatusMenu(self, table, row, globalPos, *args):
    """
    Shows the menu of the status table `table` for its row `row` at `globalPos`; a table
    that is not the status table of a tab (a copy of results) has none.

    Args:
        table (MyResultTable): The status table.
        row (int): The row clicked (-1 when the click is not on a row).
        globalPos (QPoint): The global position of the click.
    """
    statusMenu = self.statusMenu(table, row)
    if statusMenu is not None:
        statusMenu.exec(globalPos)
        statusMenu.deleteLater()

#Function to run an action of the status table menu given by its key
def runStatusAction(self, table, row, key, *args):
    """
    Runs the action `key` of the menu of the status table `table` for its row `row` (the
    row of the current cell), as choosing it in the menu does; nothing when the menu has
    it disabled or the table is not the status table of a tab.

    Args:
        table (MyResultTable): The status table.
        row (int): The row of the current cell (-1 when there is none).
        key (str): The name of the action in the menu.
    """
    statusMenu = self.statusMenu(table, row)
    if statusMenu is None:
        return
    for action in statusMenu.actions():
        if action.objectName() == key and action.isEnabled():
            action.trigger()
            break
    statusMenu.deleteLater()
